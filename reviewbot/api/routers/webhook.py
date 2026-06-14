from __future__ import annotations

import logging

from fastapi import APIRouter, BackgroundTasks, Header, HTTPException, Request

from reviewbot.config import settings
from reviewbot.github.webhook_handler import parse_pr_event, verify_signature

logger = logging.getLogger(__name__)
router = APIRouter(tags=["webhook"])


@router.post("/github")
async def github_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    x_hub_signature_256: str = Header(default=""),
    x_github_event: str = Header(default=""),
) -> dict:
    body = await request.body()

    if settings.github_webhook_secret:
        if not verify_signature(body, x_hub_signature_256, settings.github_webhook_secret):
            raise HTTPException(status_code=401, detail="Invalid webhook signature")

    if x_github_event != "pull_request":
        return {"status": "ignored", "event": x_github_event}

    payload = await request.json()
    pr_info = parse_pr_event(payload)
    if not pr_info:
        return {"status": "ignored", "reason": "unsupported action"}

    logger.info(
        "Received PR event: %s for %s#%d",
        pr_info["action"],
        pr_info["repo_full_name"],
        pr_info["pr_number"],
    )

    background_tasks.add_task(_handle_pr_review, pr_info)
    return {"status": "queued", "pr_number": pr_info["pr_number"]}


async def _handle_pr_review(pr_info: dict) -> None:
    try:
        from reviewbot.github.review_poster import GitHubReviewPoster
        from reviewbot.review.pipeline import build_pipeline

        poster = GitHubReviewPoster(token=settings.github_token)
        diff = await poster.fetch_pr_diff(
            *pr_info["repo_full_name"].split("/"), pr_info["pr_number"]
        )

        pipeline = build_pipeline()
        initial_state = {
            "repo_path": pr_info["repo_full_name"],
            "pr_diff": diff,
            "codebase_index": None,
            "review_id": "",
            "architect_findings": [],
            "quality_findings": [],
            "performance_findings": [],
            "test_findings": [],
            "merged_findings": [],
            "enriched_findings": [],
            "review_summary": None,
            "final_review_markdown": "",
            "stage": "init",
            "errors": [],
        }

        result = await pipeline.ainvoke(initial_state)
        summary = result.get("review_summary")
        findings = result.get("enriched_findings") or result.get("merged_findings", [])
        markdown = result.get("final_review_markdown", "")

        if summary:
            owner, repo = pr_info["repo_full_name"].split("/")
            await poster.post_review(
                owner=owner,
                repo=repo,
                pr_number=pr_info["pr_number"],
                body=markdown[:65536],
                recommendation=summary.recommendation,
                findings=findings,
            )
    except Exception as e:
        logger.error("Background PR review failed: %s", e)

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from reviewbot.indexer.codebase_indexer import CodebaseIndexer
from reviewbot.persistence import repository
from reviewbot.review.pipeline import build_pipeline

logger = logging.getLogger(__name__)
router = APIRouter(tags=["reviews"])


class ReviewRequest(BaseModel):
    repo_path: str
    pr_diff: str = ""
    skip_educator: bool = False


class ReviewResponse(BaseModel):
    review_id: str
    recommendation: str
    total_findings: int
    executive_summary: str
    markdown_report: str


@router.post("/reviews", response_model=ReviewResponse)
async def create_review(req: ReviewRequest) -> ReviewResponse:
    indexer = CodebaseIndexer()
    try:
        index = indexer.index(req.repo_path)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to index path: {e}") from e

    pipeline = build_pipeline(skip_educator=req.skip_educator)
    initial_state = {
        "repo_path": req.repo_path,
        "pr_diff": req.pr_diff,
        "codebase_index": index,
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

    try:
        result = await pipeline.ainvoke(initial_state)
    except Exception as e:
        logger.error("Pipeline error: %s", e)
        raise HTTPException(status_code=500, detail=f"Review pipeline failed: {e}") from e

    summary = result.get("review_summary")
    if not summary:
        raise HTTPException(status_code=500, detail="Pipeline produced no summary")

    findings = result.get("enriched_findings") or result.get("merged_findings", [])
    markdown = result.get("final_review_markdown", "")

    try:
        await repository.save_review(summary, findings, markdown)
    except Exception as e:
        logger.warning("Failed to persist review: %s", e)

    return ReviewResponse(
        review_id=summary.review_id,
        recommendation=summary.recommendation,
        total_findings=summary.total_findings,
        executive_summary=summary.executive_summary,
        markdown_report=markdown,
    )


@router.get("/reviews/{review_id}")
async def get_review(review_id: str) -> dict:
    record = await repository.get_review(review_id)
    if not record:
        raise HTTPException(status_code=404, detail="Review not found")
    return {
        "id": record.id,
        "repo_path": record.repo_path,
        "recommendation": record.recommendation,
        "total_findings": record.total_findings,
        "executive_summary": record.executive_summary,
        "created_at": record.created_at.isoformat(),
    }


@router.get("/reviews")
async def list_reviews(limit: int = 20, offset: int = 0) -> list[dict]:
    records = await repository.list_reviews(limit=limit, offset=offset)
    return [
        {
            "id": r.id,
            "repo_path": r.repo_path,
            "recommendation": r.recommendation,
            "total_findings": r.total_findings,
            "created_at": r.created_at.isoformat(),
        }
        for r in records
    ]

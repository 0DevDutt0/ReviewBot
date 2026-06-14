from __future__ import annotations

import logging

import httpx

from reviewbot.models.review_models import Finding

logger = logging.getLogger(__name__)

_GITHUB_API = "https://api.github.com"
_EVENT_MAP = {
    "APPROVE": "APPROVE",
    "COMMENT": "COMMENT",
    "REQUEST_CHANGES": "REQUEST_CHANGES",
}


class GitHubReviewPoster:
    def __init__(self, token: str) -> None:
        self.token = token
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }

    async def post_review(
        self,
        owner: str,
        repo: str,
        pr_number: int,
        body: str,
        recommendation: str,
        findings: list[Finding],
    ) -> dict:
        event = _EVENT_MAP.get(recommendation, "COMMENT")
        comments = [
            {
                "path": f.file_path,
                "line": f.line_start,
                "body": f"**{f.severity.upper()}** [{f.category}] {f.title}\n\n{f.description}\n\n**Fix:** {f.fix_description}",
            }
            for f in findings
            if f.file_path
        ]

        payload: dict = {"body": body, "event": event}
        if comments:
            payload["comments"] = comments[:30]

        url = f"{_GITHUB_API}/repos/{owner}/{repo}/pulls/{pr_number}/reviews"
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, json=payload, headers=self.headers)
            response.raise_for_status()
            data = response.json()
            logger.info("Posted GitHub review %s for PR #%d", data.get("id"), pr_number)
            return data

    async def fetch_pr_diff(self, owner: str, repo: str, pr_number: int) -> str:
        url = f"{_GITHUB_API}/repos/{owner}/{repo}/pulls/{pr_number}"
        headers = {**self.headers, "Accept": "application/vnd.github.diff"}
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url, headers=headers)
            response.raise_for_status()
            return response.text

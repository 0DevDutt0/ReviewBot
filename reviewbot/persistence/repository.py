from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, select

from reviewbot.models.review_models import Finding, ReviewSummary
from reviewbot.persistence.database import AsyncSessionFactory
from reviewbot.persistence.models import FindingRecord, ReviewRecord


async def save_review(summary: ReviewSummary, findings: list[Finding], markdown: str) -> None:
    async with AsyncSessionFactory() as session:
        async with session.begin():
            record = ReviewRecord(
                id=summary.review_id,
                repo_path=summary.repo_path,
                recommendation=summary.recommendation,
                total_findings=summary.total_findings,
                markdown_report=markdown,
                executive_summary=summary.executive_summary,
                created_at=datetime.fromisoformat(summary.created_at),
            )
            session.add(record)
            for f in findings:
                session.add(
                    FindingRecord(
                        id=f.id,
                        review_id=summary.review_id,
                        severity=f.severity,
                        category=f.category,
                        title=f.title,
                        file_path=f.file_path,
                        line_start=f.line_start,
                        line_end=f.line_end,
                        agent=f.agent,
                        confidence=str(f.confidence),
                    )
                )


async def get_review(review_id: str) -> ReviewRecord | None:
    async with AsyncSessionFactory() as session:
        result = await session.get(ReviewRecord, review_id)
        return result


async def list_reviews(limit: int = 20, offset: int = 0) -> list[ReviewRecord]:
    async with AsyncSessionFactory() as session:
        stmt = (
            select(ReviewRecord)
            .order_by(ReviewRecord.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await session.execute(stmt)
        return list(result.scalars().all())


async def get_stats() -> dict:
    async with AsyncSessionFactory() as session:
        total_reviews = await session.scalar(select(func.count()).select_from(ReviewRecord))
        total_findings = await session.scalar(select(func.count()).select_from(FindingRecord))
        return {
            "total_reviews": total_reviews or 0,
            "total_findings": total_findings or 0,
        }

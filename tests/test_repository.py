from __future__ import annotations

import uuid
from datetime import UTC, datetime
from unittest.mock import patch

import pytest

from reviewbot.models.review_models import ReviewSummary
from tests.conftest import make_finding


def _make_summary(review_id: str = None) -> ReviewSummary:
    return ReviewSummary(
        review_id=review_id or str(uuid.uuid4()),
        repo_path="/tmp/test",
        total_findings=2,
        by_severity={"critical": 0, "high": 1, "medium": 1, "low": 0, "info": 0},
        by_category={"code_quality": 2, "architecture": 0, "performance": 0, "testing": 0, "security": 0, "documentation": 0},
        recommendation="COMMENT",
        executive_summary="Test review",
        created_at=datetime.now(UTC).isoformat(),
    )


@pytest.mark.asyncio
async def test_save_and_get_review():
    from reviewbot.persistence import repository

    with patch("reviewbot.persistence.database.settings") as mock_settings:
        mock_settings.database_url = "sqlite+aiosqlite:///:memory:"
        from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

        from reviewbot.persistence.database import Base

        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        factory = async_sessionmaker(engine, expire_on_commit=False)

        with patch("reviewbot.persistence.repository.AsyncSessionFactory", factory):
            summary = _make_summary()
            findings = [make_finding()]
            await repository.save_review(summary, findings, "# Report")
            record = await repository.get_review(summary.review_id)
            assert record is not None
            assert record.recommendation == "COMMENT"
            assert record.total_findings == 2


@pytest.mark.asyncio
async def test_get_review_returns_none_for_missing():
    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

    from reviewbot.persistence import repository
    from reviewbot.persistence.database import Base

    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = async_sessionmaker(engine, expire_on_commit=False)
    with patch("reviewbot.persistence.repository.AsyncSessionFactory", factory):
        result = await repository.get_review("nonexistent-id")
        assert result is None


@pytest.mark.asyncio
async def test_list_reviews():
    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

    from reviewbot.persistence import models as _
    from reviewbot.persistence import repository
    from reviewbot.persistence.database import Base

    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = async_sessionmaker(engine, expire_on_commit=False)
    with patch("reviewbot.persistence.repository.AsyncSessionFactory", factory):
        for _ in range(3):
            summary = _make_summary()
            await repository.save_review(summary, [], "# Report")

        records = await repository.list_reviews(limit=10)
        assert len(records) == 3


@pytest.mark.asyncio
async def test_get_stats():
    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

    from reviewbot.persistence import repository
    from reviewbot.persistence.database import Base

    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = async_sessionmaker(engine, expire_on_commit=False)
    with patch("reviewbot.persistence.repository.AsyncSessionFactory", factory):
        summary = _make_summary()
        findings = [make_finding(), make_finding()]
        await repository.save_review(summary, findings, "")
        stats = await repository.get_stats()
        assert stats["total_reviews"] == 1
        assert stats["total_findings"] == 2

from __future__ import annotations

import hashlib
import hmac
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from reviewbot.api.main import app

FIXTURE_PATH = str(Path(__file__).parent / "fixtures")


@pytest.fixture
async def client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


@pytest.mark.asyncio
async def test_health_endpoint(client):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_codebase_index_endpoint(client):
    with patch("reviewbot.api.routers.codebase.CodebaseIndexer") as mock_cls:
        mock_indexer = MagicMock()
        mock_indexer.index.return_value = MagicMock(
            root_path=FIXTURE_PATH,
            files=[],
            total_findings=0,
            circular_dependencies=[],
            core_modules=[],
            indexed_at="2024-01-01T00:00:00+00:00",
        )
        mock_cls.return_value = mock_indexer
        response = await client.post("/api/v1/codebase/index", json={"repo_path": FIXTURE_PATH})
    assert response.status_code == 200
    data = response.json()
    assert "files_indexed" in data
    assert "indexed_at" in data


@pytest.mark.asyncio
async def test_codebase_stats_endpoint(client):
    with patch("reviewbot.api.routers.codebase.repository.get_stats", new=AsyncMock(return_value={"total_reviews": 0, "total_findings": 0})):
        response = await client.get("/api/v1/codebase/stats")
    assert response.status_code == 200
    data = response.json()
    assert "total_reviews" in data


@pytest.mark.asyncio
async def test_webhook_invalid_signature(client):
    with patch("reviewbot.api.routers.webhook.settings") as mock_settings:
        mock_settings.github_webhook_secret = "secret123"
        response = await client.post(
            "/webhook/github",
            content=b'{"action": "opened"}',
            headers={
                "x-hub-signature-256": "sha256=invalidsig",
                "x-github-event": "pull_request",
            },
        )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_webhook_valid_signature(client):
    secret = "test_secret"
    body = b'{"action": "labeled"}'
    sig = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()

    with patch("reviewbot.api.routers.webhook.settings") as mock_settings:
        mock_settings.github_webhook_secret = secret
        response = await client.post(
            "/webhook/github",
            content=body,
            headers={
                "x-hub-signature-256": sig,
                "x-github-event": "push",
            },
        )
    assert response.status_code == 200
    assert response.json()["status"] == "ignored"


@pytest.mark.asyncio
async def test_webhook_no_secret_skips_verification(client):
    with patch("reviewbot.api.routers.webhook.settings") as mock_settings:
        mock_settings.github_webhook_secret = ""
        response = await client.post(
            "/webhook/github",
            content=b'{"action": "labeled"}',
            headers={
                "x-hub-signature-256": "",
                "x-github-event": "issues",
            },
        )
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_get_review_not_found(client):
    with patch("reviewbot.api.routers.reviews.repository.get_review", new=AsyncMock(return_value=None)):
        response = await client.get("/api/v1/reviews/nonexistent-id")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_list_reviews_empty(client):
    with patch("reviewbot.api.routers.reviews.repository.list_reviews", new=AsyncMock(return_value=[])):
        response = await client.get("/api/v1/reviews")
    assert response.status_code == 200
    assert response.json() == []

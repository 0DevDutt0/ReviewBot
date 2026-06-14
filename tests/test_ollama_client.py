from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from reviewbot.llm.ollama_client import OllamaClient


@pytest.fixture
def client():
    return OllamaClient(base_url="http://localhost:11434", model="qwen3-coder:30b")


def _make_mock_response(content: str) -> MagicMock:
    response = MagicMock(spec=httpx.Response)
    response.json.return_value = {"message": {"content": content}}
    response.raise_for_status = MagicMock()
    return response


@pytest.mark.asyncio
async def test_complete_returns_string(client):
    mock_response = _make_mock_response('{"findings": []}')
    with patch("httpx.AsyncClient") as mock_client_cls:
        mock_http = MagicMock()
        mock_http.__aenter__ = AsyncMock(return_value=mock_http)
        mock_http.__aexit__ = AsyncMock(return_value=False)
        mock_http.post = AsyncMock(return_value=mock_response)
        mock_client_cls.return_value = mock_http
        result = await client.complete("system", "user")
    assert result == '{"findings": []}'


@pytest.mark.asyncio
async def test_complete_posts_to_correct_url(client):
    mock_response = _make_mock_response("{}")
    with patch("httpx.AsyncClient") as mock_client_cls:
        mock_http = MagicMock()
        mock_http.__aenter__ = AsyncMock(return_value=mock_http)
        mock_http.__aexit__ = AsyncMock(return_value=False)
        mock_http.post = AsyncMock(return_value=mock_response)
        mock_client_cls.return_value = mock_http
        await client.complete("system", "user")
        call_args = mock_http.post.call_args
        assert "http://localhost:11434/api/chat" in str(call_args)


@pytest.mark.asyncio
async def test_complete_uses_timeout_120(client):
    mock_response = _make_mock_response("{}")
    with patch("httpx.AsyncClient") as mock_client_cls:
        mock_http = MagicMock()
        mock_http.__aenter__ = AsyncMock(return_value=mock_http)
        mock_http.__aexit__ = AsyncMock(return_value=False)
        mock_http.post = AsyncMock(return_value=mock_response)
        mock_client_cls.return_value = mock_http
        await client.complete("system", "user")
        mock_client_cls.assert_called_once_with(timeout=120.0)


@pytest.mark.asyncio
async def test_complete_json_parses(client):
    mock_response = _make_mock_response('{"findings": [{"title": "perf issue"}]}')
    with patch("httpx.AsyncClient") as mock_client_cls:
        mock_http = MagicMock()
        mock_http.__aenter__ = AsyncMock(return_value=mock_http)
        mock_http.__aexit__ = AsyncMock(return_value=False)
        mock_http.post = AsyncMock(return_value=mock_response)
        mock_client_cls.return_value = mock_http
        result = await client.complete_json("system", "user")
    assert result["findings"][0]["title"] == "perf issue"


@pytest.mark.asyncio
async def test_complete_json_format_in_payload(client):
    mock_response = _make_mock_response("{}")
    with patch("httpx.AsyncClient") as mock_client_cls:
        mock_http = MagicMock()
        mock_http.__aenter__ = AsyncMock(return_value=mock_http)
        mock_http.__aexit__ = AsyncMock(return_value=False)
        mock_http.post = AsyncMock(return_value=mock_response)
        mock_client_cls.return_value = mock_http
        await client.complete("system", "user", json_mode=True)
        call_kwargs = mock_http.post.call_args.kwargs
        assert call_kwargs["json"]["format"] == "json"

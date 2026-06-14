from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from reviewbot.llm.mistral_client import MistralClient


@pytest.fixture
def client():
    return MistralClient(api_key="test-key", model="codestral-latest")


def _make_mock_response(content: str) -> MagicMock:
    choice = MagicMock()
    choice.message.content = content
    response = MagicMock()
    response.choices = [choice]
    return response


@pytest.mark.asyncio
async def test_complete_returns_string(client):
    mock_response = _make_mock_response('{"findings": []}')
    with patch.object(client.client.chat, "complete_async", new=AsyncMock(return_value=mock_response)):
        result = await client.complete("system", "user")
    assert result == '{"findings": []}'


@pytest.mark.asyncio
async def test_complete_json_parses(client):
    mock_response = _make_mock_response('{"findings": [{"title": "x"}]}')
    with patch.object(client.client.chat, "complete_async", new=AsyncMock(return_value=mock_response)):
        result = await client.complete_json("system", "user")
    assert "findings" in result
    assert result["findings"][0]["title"] == "x"


@pytest.mark.asyncio
async def test_complete_json_handles_invalid(client):
    mock_response = _make_mock_response("not json at all")
    with patch.object(client.client.chat, "complete_async", new=AsyncMock(return_value=mock_response)):
        result = await client.complete_json("system", "user")
    assert result == {}


@pytest.mark.asyncio
async def test_uses_correct_model(client):
    mock_response = _make_mock_response("{}")
    with patch.object(
        client.client.chat, "complete_async", new=AsyncMock(return_value=mock_response)
    ) as mock_call:
        await client.complete("system", "user")
        call_kwargs = mock_call.call_args.kwargs
        assert call_kwargs["model"] == "codestral-latest"


@pytest.mark.asyncio
async def test_json_mode_sets_response_format(client):
    mock_response = _make_mock_response("{}")
    with patch.object(
        client.client.chat, "complete_async", new=AsyncMock(return_value=mock_response)
    ) as mock_call:
        await client.complete("system", "user", json_mode=True)
        call_kwargs = mock_call.call_args.kwargs
        assert call_kwargs.get("response_format") == {"type": "json_object"}

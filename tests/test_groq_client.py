from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from openai import RateLimitError

from reviewbot.llm.groq_client import GroqClient


@pytest.fixture
def client():
    return GroqClient(api_key="test-key", model="llama-3.3-70b-versatile")


def _make_mock_response(content: str) -> MagicMock:
    choice = MagicMock()
    choice.message.content = content
    response = MagicMock()
    response.choices = [choice]
    return response


@pytest.mark.asyncio
async def test_complete_returns_string(client):
    mock_response = _make_mock_response('{"findings": []}')
    with patch.object(client.client.chat.completions, "create", new=AsyncMock(return_value=mock_response)):
        result = await client.complete("system prompt", "user prompt")
    assert result == '{"findings": []}'


@pytest.mark.asyncio
async def test_complete_json_parses_response(client):
    mock_response = _make_mock_response('{"findings": [{"title": "test"}]}')
    with patch.object(client.client.chat.completions, "create", new=AsyncMock(return_value=mock_response)):
        result = await client.complete_json("system", "user")
    assert result == {"findings": [{"title": "test"}]}


@pytest.mark.asyncio
async def test_complete_json_handles_malformed_json(client):
    mock_response = _make_mock_response("this is not json")
    with patch.object(client.client.chat.completions, "create", new=AsyncMock(return_value=mock_response)):
        result = await client.complete_json("system", "user")
    assert result == {}


@pytest.mark.asyncio
async def test_complete_sends_correct_model(client):
    mock_response = _make_mock_response("{}")
    with patch.object(
        client.client.chat.completions, "create", new=AsyncMock(return_value=mock_response)
    ) as mock_create:
        await client.complete("system", "user")
        call_kwargs = mock_create.call_args.kwargs
        assert call_kwargs["model"] == "llama-3.3-70b-versatile"


@pytest.mark.asyncio
async def test_complete_uses_json_mode_by_default(client):
    mock_response = _make_mock_response("{}")
    with patch.object(
        client.client.chat.completions, "create", new=AsyncMock(return_value=mock_response)
    ) as mock_create:
        await client.complete("system", "user", json_mode=True)
        call_kwargs = mock_create.call_args.kwargs
        assert call_kwargs.get("response_format") == {"type": "json_object"}


@pytest.mark.asyncio
async def test_complete_retries_on_rate_limit(client):
    mock_response = _make_mock_response("{}")
    rate_limit_error = RateLimitError(
        message="Rate limited",
        response=MagicMock(status_code=429, headers={}),
        body={},
    )
    call_count = 0

    async def side_effect(**kwargs):
        nonlocal call_count
        call_count += 1
        if call_count < 3:
            raise rate_limit_error
        return mock_response

    with patch.object(client.client.chat.completions, "create", new=side_effect):
        result = await client.complete("system", "user")
    assert call_count == 3
    assert result == "{}"

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from reviewbot.review.agents.architect_agent import _parse_findings, run_architect_agent
from reviewbot.review.agents.educator_agent import run_educator_agent
from reviewbot.review.agents.performance_agent import run_performance_agent
from reviewbot.review.agents.quality_agent import run_quality_agent
from reviewbot.review.agents.test_agent import run_test_agent
from tests.conftest import make_finding


def _make_state(index=None):
    return {
        "repo_path": "/tmp/test",
        "pr_diff": "diff --git a/foo.py b/foo.py\n+x = 1",
        "codebase_index": index,
        "review_id": "test-id",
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


@pytest.fixture
def groq():
    c = MagicMock()
    c.complete_json = AsyncMock(return_value={"findings": []})
    return c


@pytest.fixture
def mistral():
    c = MagicMock()
    c.complete_json = AsyncMock(return_value={"findings": []})
    return c


@pytest.fixture
def ollama():
    c = MagicMock()
    c.complete_json = AsyncMock(return_value={"findings": []})
    return c


@pytest.mark.asyncio
async def test_architect_agent_returns_dict(groq):
    result = await run_architect_agent(_make_state(), groq)
    assert "architect_findings" in result
    assert isinstance(result["architect_findings"], list)


@pytest.mark.asyncio
async def test_architect_agent_parses_findings(groq):
    groq.complete_json = AsyncMock(return_value={
        "findings": [{
            "title": "Circular dep",
            "description": "A → B → A",
            "impact": "Runtime error",
            "fix_description": "Break cycle",
            "fix_code": "# remove import",
            "file_path": "a.py",
            "line_start": 1,
            "line_end": 5,
            "code_snippet": "from b import x",
            "severity": "high",
            "confidence": 0.9,
        }]
    })
    result = await run_architect_agent(_make_state(), groq)
    assert len(result["architect_findings"]) == 1
    assert result["architect_findings"][0].title == "Circular dep"


@pytest.mark.asyncio
async def test_architect_agent_handles_llm_error(groq):
    groq.complete_json = AsyncMock(side_effect=Exception("LLM timeout"))
    result = await run_architect_agent(_make_state(), groq)
    assert result["architect_findings"] == []


@pytest.mark.asyncio
async def test_quality_agent_returns_dict(mistral):
    result = await run_quality_agent(_make_state(), mistral)
    assert "quality_findings" in result


@pytest.mark.asyncio
async def test_quality_agent_handles_error(mistral):
    mistral.complete_json = AsyncMock(side_effect=Exception("Timeout"))
    result = await run_quality_agent(_make_state(), mistral)
    assert result["quality_findings"] == []


@pytest.mark.asyncio
async def test_performance_agent_returns_dict(ollama):
    result = await run_performance_agent(_make_state(), ollama)
    assert "performance_findings" in result


@pytest.mark.asyncio
async def test_performance_agent_handles_error(ollama):
    ollama.complete_json = AsyncMock(side_effect=Exception("Timeout"))
    result = await run_performance_agent(_make_state(), ollama)
    assert result["performance_findings"] == []


@pytest.mark.asyncio
async def test_test_agent_returns_dict(groq):
    result = await run_test_agent(_make_state(), groq)
    assert "test_findings" in result


@pytest.mark.asyncio
async def test_test_agent_handles_error(groq):
    groq.complete_json = AsyncMock(side_effect=Exception("Timeout"))
    result = await run_test_agent(_make_state(), groq)
    assert result["test_findings"] == []


@pytest.mark.asyncio
async def test_educator_agent_empty_findings(mistral):
    state = _make_state()
    state["merged_findings"] = []
    result = await run_educator_agent(state, mistral)
    assert result["enriched_findings"] == []


@pytest.mark.asyncio
async def test_educator_agent_enriches_findings(mistral):
    finding = make_finding()
    mistral.complete_json = AsyncMock(return_value={
        "enriched_findings": [{
            "id": finding.id,
            "why_it_matters": "This is important",
            "mental_model": "Think of it as X",
            "step_by_step_fix": ["Step 1", "Step 2"],
            "learn_more_url": "https://example.com",
        }]
    })
    state = _make_state()
    state["merged_findings"] = [finding]
    result = await run_educator_agent(state, mistral)
    assert len(result["enriched_findings"]) == 1
    enriched = result["enriched_findings"][0]
    assert enriched.why_it_matters == "This is important"
    assert enriched.mental_model == "Think of it as X"


@pytest.mark.asyncio
async def test_educator_agent_handles_error(mistral):
    finding = make_finding()
    mistral.complete_json = AsyncMock(side_effect=Exception("LLM error"))
    state = _make_state()
    state["merged_findings"] = [finding]
    result = await run_educator_agent(state, mistral)
    assert len(result["enriched_findings"]) == 1


def test_parse_findings_tolerates_bad_severity():
    raw = {"findings": [{"title": "ok", "severity": "Major", "confidence": "High", "line_start": "bad"}]}
    result = _parse_findings(raw, "test")
    assert len(result) == 1
    assert result[0].severity.value == "high"   # "Major" → HIGH via alias
    assert result[0].confidence == 0.8           # "High" → default 0.8
    assert result[0].line_start == 1             # "bad" → default 1

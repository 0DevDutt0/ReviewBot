from __future__ import annotations

import pytest

from reviewbot.review.pipeline import build_pipeline_with_clients


@pytest.fixture
def mock_clients(mock_groq_client, mock_mistral_client, mock_ollama_client):
    return mock_groq_client, mock_mistral_client, mock_ollama_client


@pytest.fixture
def pipeline(mock_clients):
    groq, mistral, ollama = mock_clients
    return build_pipeline_with_clients(groq, mistral, ollama, skip_educator=True)


@pytest.fixture
def initial_state(sample_index):
    return {
        "repo_path": "/tmp/test",
        "pr_diff": "diff --git a/test.py b/test.py\n+x = 1",
        "codebase_index": sample_index,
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


@pytest.mark.asyncio
async def test_pipeline_runs_to_completion(pipeline, initial_state):
    result = await pipeline.ainvoke(initial_state)
    assert result is not None


@pytest.mark.asyncio
async def test_pipeline_produces_markdown(pipeline, initial_state):
    result = await pipeline.ainvoke(initial_state)
    assert "final_review_markdown" in result
    assert isinstance(result["final_review_markdown"], str)
    assert len(result["final_review_markdown"]) > 0


@pytest.mark.asyncio
async def test_pipeline_produces_summary(pipeline, initial_state):
    result = await pipeline.ainvoke(initial_state)
    summary = result.get("review_summary")
    assert summary is not None
    assert summary.recommendation in ("APPROVE", "COMMENT", "REQUEST_CHANGES")


@pytest.mark.asyncio
async def test_pipeline_has_review_id(pipeline, initial_state):
    result = await pipeline.ainvoke(initial_state)
    assert result.get("review_id")


@pytest.mark.asyncio
async def test_pipeline_stage_complete(pipeline, initial_state):
    result = await pipeline.ainvoke(initial_state)
    assert result.get("stage") == "complete"


@pytest.mark.asyncio
async def test_pipeline_empty_diff(pipeline, initial_state, sample_index):
    initial_state["pr_diff"] = ""
    result = await pipeline.ainvoke(initial_state)
    assert result.get("final_review_markdown")


@pytest.mark.asyncio
async def test_pipeline_merged_findings_is_list(pipeline, initial_state):
    result = await pipeline.ainvoke(initial_state)
    assert isinstance(result.get("merged_findings", []), list)

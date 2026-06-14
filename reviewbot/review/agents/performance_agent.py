from __future__ import annotations

import logging
import uuid
from typing import Any

from reviewbot.models.review_models import Finding, ReviewCategory, parse_severity
from reviewbot.review.state import ReviewState

logger = logging.getLogger(__name__)

_SYSTEM = """You are a performance engineering expert reviewing Python code using Ollama qwen3-coder.
Review the provided code diff for performance issues:
- N+1 query patterns (loop containing DB queries)
- Blocking I/O calls in async context
- Unbounded memory growth (collecting data without limits)
- Inefficient algorithms (O(n²) or worse where O(n log n) exists)
- Missing caching for expensive repeated operations
- Large object serialisation in hot paths

Return JSON: {"findings": [{title, description, impact, fix_description, fix_code,
file_path, line_start, line_end, code_snippet, severity, confidence}]}
"""


def _safe_float(val, default: float = 0.8) -> float:
    try:
        return max(0.0, min(1.0, float(val)))
    except (TypeError, ValueError):
        return default


def _safe_int(val, default: int = 1) -> int:
    try:
        return int(val)
    except (TypeError, ValueError):
        return default


def _parse_findings(raw: dict, agent_name: str) -> list[Finding]:
    findings = []
    for item in raw.get("findings", []):
        try:
            findings.append(
                Finding(
                    id=str(uuid.uuid4()),
                    agent=agent_name,
                    category=ReviewCategory.PERFORMANCE,
                    severity=parse_severity(item.get("severity", "medium")),
                    title=item.get("title", "Performance issue"),
                    file_path=item.get("file_path", ""),
                    line_start=_safe_int(item.get("line_start", 1)),
                    line_end=_safe_int(item.get("line_end", 1)),
                    code_snippet=item.get("code_snippet", ""),
                    description=item.get("description", ""),
                    impact=item.get("impact", ""),
                    fix_description=item.get("fix_description", ""),
                    fix_code=item.get("fix_code", ""),
                    confidence=_safe_float(item.get("confidence", 0.8)),
                )
            )
        except (KeyError, ValueError) as e:
            logger.warning("Skipping malformed finding: %s", e)
    return findings


async def run_performance_agent(state: ReviewState, ollama_client: Any) -> dict:
    pr_diff = state.get("pr_diff", "")

    user_prompt = f"""
PR diff (first 3000 chars):
{pr_diff[:3000]}

Identify performance bottlenecks and anti-patterns. Return JSON with a "findings" list.
"""
    try:
        raw = await ollama_client.complete_json(_SYSTEM, user_prompt)
    except Exception as e:
        logger.error("Performance agent LLM error: %s", e)
        raw = {}

    findings = _parse_findings(raw, "performance")
    return {"performance_findings": findings}

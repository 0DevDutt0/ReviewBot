from __future__ import annotations

import json
import logging
import uuid
from typing import Any

from reviewbot.models.review_models import Finding, ReviewCategory, parse_severity
from reviewbot.review.state import ReviewState

logger = logging.getLogger(__name__)

_SYSTEM = """You are a senior software architect reviewing Python code for architectural issues.
Analyse the provided codebase index and PR diff for:
- Circular dependencies between modules
- Tight coupling and violation of SOLID principles
- Missing abstractions and wrong layer assignments
- Over-engineering or under-engineering
- Poor module cohesion

Return a JSON object with a single key "findings" containing a list of finding objects.
Each finding must have these keys:
  title, description, impact, fix_description, fix_code,
  file_path, line_start (int), line_end (int), code_snippet,
  severity (critical/high/medium/low/info), confidence (0.0-1.0)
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
                    category=ReviewCategory.ARCHITECTURE,
                    severity=parse_severity(item.get("severity", "medium")),
                    title=item.get("title", "Architectural issue"),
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


async def run_architect_agent(state: ReviewState, groq_client: Any) -> dict:
    index = state.get("codebase_index")
    pr_diff = state.get("pr_diff", "")

    circular = getattr(index, "circular_dependencies", []) if index else []
    core = getattr(index, "core_modules", []) if index else []
    total = getattr(index, "total_findings", 0) if index else 0

    user_prompt = f"""
Codebase summary:
- Total AST findings: {total}
- Circular dependencies: {json.dumps(circular[:5])}
- Core modules (PageRank): {json.dumps(core[:10])}

PR diff (first 3000 chars):
{pr_diff[:3000]}

Identify the top architectural issues. Return JSON with a "findings" list.
"""
    try:
        raw = await groq_client.complete_json(_SYSTEM, user_prompt)
    except Exception as e:
        logger.error("Architect agent LLM error: %s", e)
        raw = {}

    findings = _parse_findings(raw, "architect")
    return {"architect_findings": findings, "stage": "architect_done"}

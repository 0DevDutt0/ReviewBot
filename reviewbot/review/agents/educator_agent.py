from __future__ import annotations

import json
import logging
from typing import Any

from reviewbot.models.review_models import Finding
from reviewbot.review.state import ReviewState

logger = logging.getLogger(__name__)

_SYSTEM = """You are a senior engineering mentor. Given a list of code review findings,
enrich each one with educational content to help junior developers learn and grow.

For each finding, return enhanced JSON with these extra keys:
  why_it_matters: (2-3 sentences on WHY this matters beyond the immediate bug)
  mental_model: (a concise mental model or principle that explains this pattern)
  step_by_step_fix: (list of 3-5 concrete steps to fix this)
  learn_more_url: (a real URL to relevant documentation, RFC, or PEP)

Return JSON: {"enriched_findings": [{...original_fields, why_it_matters, mental_model, step_by_step_fix, learn_more_url}]}
"""


async def run_educator_agent(state: ReviewState, mistral_client: Any) -> dict:
    merged = state.get("merged_findings", [])
    if not merged:
        return {"enriched_findings": [], "stage": "educator_done"}

    findings_payload = [
        {
            "id": f.id,
            "title": f.title,
            "description": f.description,
            "severity": f.severity,
            "category": f.category,
            "fix_description": f.fix_description,
        }
        for f in merged[:20]  # cap to avoid token overflow
    ]

    user_prompt = f"""
Enrich these {len(findings_payload)} code review findings with educational content.

Findings:
{json.dumps(findings_payload, indent=2)}

Return JSON with "enriched_findings" list (same order, same IDs, add educational fields).
"""
    try:
        raw = await mistral_client.complete_json(_SYSTEM, user_prompt)
    except Exception as e:
        logger.error("Educator agent LLM error: %s", e)
        raw = {}

    enrichment_map: dict[str, dict] = {}
    for item in raw.get("enriched_findings", []):
        fid = item.get("id")
        if fid:
            enrichment_map[fid] = item

    enriched: list[Finding] = []
    for f in merged:
        extra = enrichment_map.get(f.id, {})
        enriched.append(
            Finding(
                id=f.id,
                agent=f.agent,
                category=f.category,
                severity=f.severity,
                title=f.title,
                file_path=f.file_path,
                line_start=f.line_start,
                line_end=f.line_end,
                code_snippet=f.code_snippet,
                description=f.description,
                impact=f.impact,
                fix_description=f.fix_description,
                fix_code=f.fix_code,
                confidence=f.confidence,
                why_it_matters=extra.get("why_it_matters", f.why_it_matters),
                mental_model=extra.get("mental_model", f.mental_model),
                step_by_step_fix=extra.get("step_by_step_fix", f.step_by_step_fix),
                learn_more_url=extra.get("learn_more_url", f.learn_more_url),
            )
        )

    return {"enriched_findings": enriched, "stage": "educator_done"}

from __future__ import annotations

import hashlib
import hmac


def verify_signature(payload: bytes, signature: str, secret: str) -> bool:
    if not signature.startswith("sha256="):
        return False
    expected = "sha256=" + hmac.new(
        secret.encode("utf-8"), payload, hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


def parse_pr_event(payload: dict) -> dict | None:
    action = payload.get("action", "")
    if action not in ("opened", "synchronize", "reopened"):
        return None
    pr = payload.get("pull_request", {})
    repo = payload.get("repository", {})
    return {
        "action": action,
        "pr_number": pr.get("number"),
        "pr_title": pr.get("title", ""),
        "base_ref": pr.get("base", {}).get("ref", "main"),
        "head_ref": pr.get("head", {}).get("ref", ""),
        "head_sha": pr.get("head", {}).get("sha", ""),
        "diff_url": pr.get("diff_url", ""),
        "repo_full_name": repo.get("full_name", ""),
        "clone_url": repo.get("clone_url", ""),
    }

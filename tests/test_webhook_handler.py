from __future__ import annotations

import hashlib
import hmac

from reviewbot.github.webhook_handler import parse_pr_event, verify_signature


def _sign(payload: bytes, secret: str) -> str:
    return "sha256=" + hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()


class TestVerifySignature:
    def test_valid_signature(self):
        secret = "mysecret"
        payload = b'{"action": "opened"}'
        sig = _sign(payload, secret)
        assert verify_signature(payload, sig, secret) is True

    def test_invalid_signature(self):
        payload = b'{"action": "opened"}'
        assert verify_signature(payload, "sha256=invalidsig", "mysecret") is False

    def test_missing_prefix(self):
        secret = "mysecret"
        payload = b'test'
        raw_hex = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
        assert verify_signature(payload, raw_hex, secret) is False

    def test_empty_signature(self):
        assert verify_signature(b"payload", "", "secret") is False

    def test_different_secret_fails(self):
        payload = b'{"action": "opened"}'
        sig = _sign(payload, "secret1")
        assert verify_signature(payload, sig, "secret2") is False

    def test_tampered_payload_fails(self):
        secret = "mysecret"
        original = b'{"action": "opened"}'
        sig = _sign(original, secret)
        tampered = b'{"action": "closed"}'
        assert verify_signature(tampered, sig, secret) is False


class TestParsePrEvent:
    def _make_payload(self, action: str = "opened") -> dict:
        return {
            "action": action,
            "pull_request": {
                "number": 42,
                "title": "Add feature",
                "base": {"ref": "main"},
                "head": {"ref": "feature/new", "sha": "abc123"},
                "diff_url": "https://github.com/owner/repo/pull/42.diff",
            },
            "repository": {
                "full_name": "owner/repo",
                "clone_url": "https://github.com/owner/repo.git",
            },
        }

    def test_opened_action_returns_event(self):
        payload = self._make_payload("opened")
        result = parse_pr_event(payload)
        assert result is not None
        assert result["pr_number"] == 42

    def test_synchronize_action_returns_event(self):
        result = parse_pr_event(self._make_payload("synchronize"))
        assert result is not None

    def test_reopened_action_returns_event(self):
        result = parse_pr_event(self._make_payload("reopened"))
        assert result is not None

    def test_closed_action_returns_none(self):
        result = parse_pr_event(self._make_payload("closed"))
        assert result is None

    def test_labeled_action_returns_none(self):
        result = parse_pr_event(self._make_payload("labeled"))
        assert result is None

    def test_result_contains_repo_info(self):
        result = parse_pr_event(self._make_payload())
        assert result["repo_full_name"] == "owner/repo"

    def test_result_contains_head_sha(self):
        result = parse_pr_event(self._make_payload())
        assert result["head_sha"] == "abc123"

    def test_empty_payload_returns_none(self):
        result = parse_pr_event({})
        assert result is None

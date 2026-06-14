from __future__ import annotations

from reviewbot.models.review_models import Finding, ReviewCategory, Severity
from reviewbot.review.consensus import (
    build_category_counts,
    build_severity_counts,
    compute_recommendation,
    deduplicate,
)
from tests.conftest import make_finding


def make_similar(title: str, file: str = "test.py", line_start: int = 1, line_end: int = 5) -> Finding:
    return make_finding(title=title, file_path=file, line_start=line_start, line_end=line_end)


class TestDeduplicate:
    def test_no_duplicates_unchanged(self):
        findings = [
            make_finding(file_path="a.py", line_start=1, line_end=5, title="Issue A"),
            make_finding(file_path="b.py", line_start=1, line_end=5, title="Issue B"),
        ]
        result = deduplicate(findings)
        assert len(result) == 2

    def test_identical_findings_merged(self):
        f1 = make_finding(file_path="a.py", line_start=1, line_end=10, title="Mutable default argument")
        f2 = make_finding(file_path="a.py", line_start=1, line_end=10, title="Mutable default argument")
        result = deduplicate([f1, f2])
        assert len(result) == 1

    def test_merged_keeps_highest_severity(self):
        f1 = make_finding(severity=Severity.LOW, file_path="a.py", line_start=1, line_end=10, title="Same issue found here")
        f2 = make_finding(severity=Severity.CRITICAL, file_path="a.py", line_start=1, line_end=10, title="Same issue found here")
        result = deduplicate([f1, f2])
        assert result[0].severity == Severity.CRITICAL

    def test_different_files_not_merged(self):
        f1 = make_finding(file_path="a.py", title="Same title issue")
        f2 = make_finding(file_path="b.py", title="Same title issue")
        result = deduplicate([f1, f2])
        assert len(result) == 2

    def test_non_overlapping_lines_not_merged(self):
        f1 = make_finding(file_path="a.py", line_start=1, line_end=5, title="Same issue here")
        f2 = make_finding(file_path="a.py", line_start=100, line_end=110, title="Same issue here")
        result = deduplicate([f1, f2])
        assert len(result) == 2

    def test_merged_agents_combined(self):
        f1 = make_finding(agent="architect", file_path="a.py", line_start=1, line_end=10, title="Same issue found here")
        f2 = make_finding(agent="quality", file_path="a.py", line_start=1, line_end=10, title="Same issue found here")
        result = deduplicate([f1, f2])
        assert "architect" in result[0].agent
        assert "quality" in result[0].agent

    def test_empty_list(self):
        assert deduplicate([]) == []


class TestComputeRecommendation:
    def test_no_findings_approve(self):
        assert compute_recommendation([]) == "APPROVE"

    def test_critical_requests_changes(self):
        findings = [make_finding(Severity.CRITICAL)]
        assert compute_recommendation(findings) == "REQUEST_CHANGES"

    def test_three_high_requests_changes(self):
        findings = [make_finding(Severity.HIGH) for _ in range(3)]
        assert compute_recommendation(findings) == "REQUEST_CHANGES"

    def test_two_high_comment(self):
        findings = [make_finding(Severity.HIGH) for _ in range(2)]
        assert compute_recommendation(findings) == "COMMENT"

    def test_only_medium_low_info_comment(self):
        findings = [
            make_finding(Severity.MEDIUM),
            make_finding(Severity.LOW),
            make_finding(Severity.INFO),
        ]
        assert compute_recommendation(findings) == "COMMENT"

    def test_mixed_no_critical_comment(self):
        findings = [make_finding(Severity.HIGH), make_finding(Severity.MEDIUM)]
        assert compute_recommendation(findings) == "COMMENT"


class TestCounts:
    def test_severity_counts_all_zeros_when_empty(self):
        counts = build_severity_counts([])
        assert counts["critical"] == 0
        assert counts["high"] == 0

    def test_severity_counts_correct(self):
        findings = [make_finding(Severity.HIGH), make_finding(Severity.HIGH), make_finding(Severity.LOW)]
        counts = build_severity_counts(findings)
        assert counts["high"] == 2
        assert counts["low"] == 1
        assert counts["critical"] == 0

    def test_category_counts_correct(self):
        findings = [
            make_finding(category=ReviewCategory.ARCHITECTURE),
            make_finding(category=ReviewCategory.ARCHITECTURE),
            make_finding(category=ReviewCategory.TESTING),
        ]
        counts = build_category_counts(findings)
        assert counts["architecture"] == 2
        assert counts["testing"] == 1

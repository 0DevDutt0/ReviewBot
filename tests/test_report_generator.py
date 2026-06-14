from __future__ import annotations

from reviewbot.review.report_generator import generate_report
from tests.conftest import make_finding


def test_empty_findings_contains_approve_message(sample_summary):
    sample_summary.recommendation = "APPROVE"
    report = generate_report(sample_summary, [])
    assert "No findings" in report or "APPROVE" in report


def test_report_contains_review_id(sample_summary, sample_findings):
    report = generate_report(sample_summary, sample_findings)
    assert sample_summary.review_id in report


def test_report_contains_recommendation(sample_summary, sample_findings):
    report = generate_report(sample_summary, sample_findings)
    assert sample_summary.recommendation in report


def test_report_contains_severity_sections(sample_summary, sample_findings):
    report = generate_report(sample_summary, sample_findings)
    assert "Critical" in report or "critical" in report.lower()
    assert "High" in report or "high" in report.lower()


def test_report_contains_finding_title(sample_summary, sample_findings):
    report = generate_report(sample_summary, sample_findings)
    for f in sample_findings:
        assert f.title in report


def test_report_contains_code_snippet(sample_summary):
    finding = make_finding(code_snippet="x = dangerous_call()")
    report = generate_report(sample_summary, [finding])
    assert "x = dangerous_call()" in report


def test_report_with_index(sample_summary, sample_findings, sample_index):
    report = generate_report(sample_summary, sample_findings, index=sample_index)
    assert "Codebase Analysis" in report
    assert "Files analysed" in report


def test_request_changes_badge(sample_summary, sample_findings):
    sample_summary.recommendation = "REQUEST_CHANGES"
    report = generate_report(sample_summary, sample_findings)
    assert "REQUEST CHANGES" in report


def test_fix_code_in_fenced_block(sample_summary):
    finding = make_finding()
    finding.fix_code = "result = safe_call()"
    report = generate_report(sample_summary, [finding])
    assert "```python" in report
    assert "result = safe_call()" in report


def test_step_by_step_fix_rendered(sample_summary):
    finding = make_finding()
    finding.step_by_step_fix = ["Step 1: do this", "Step 2: do that"]
    report = generate_report(sample_summary, [finding])
    assert "Step 1: do this" in report
    assert "Step 2: do that" in report


def test_learn_more_url_rendered(sample_summary):
    finding = make_finding()
    finding.learn_more_url = "https://peps.python.org/pep-0008/"
    report = generate_report(sample_summary, [finding])
    assert "https://peps.python.org/pep-0008/" in report

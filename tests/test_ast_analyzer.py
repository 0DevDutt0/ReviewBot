from __future__ import annotations

from pathlib import Path

import pytest

from reviewbot.indexer.ast_analyzer import ASTAnalyzer
from reviewbot.models.review_models import Severity

FIXTURE = Path(__file__).parent / "fixtures" / "sample_bad_code.py"


@pytest.fixture(scope="module")
def findings():
    source = FIXTURE.read_text(encoding="utf-8")
    analyzer = ASTAnalyzer()
    return analyzer.analyze_file(str(FIXTURE), source)


def test_detects_star_import(findings):
    titles = [f.title for f in findings]
    assert any("star import" in t.lower() or "Star import" in t for t in titles)


def test_detects_mutable_default(findings):
    assert any("mutable default" in f.title.lower() for f in findings)


def test_mutable_default_is_high_severity(findings):
    mutable = [f for f in findings if "mutable default" in f.title.lower()]
    assert all(f.severity == Severity.HIGH for f in mutable)


def test_detects_bare_except(findings):
    assert any("bare except" in f.title.lower() for f in findings)


def test_detects_global_mutation(findings):
    assert any("global" in f.title.lower() for f in findings)


def test_detects_dead_code(findings):
    assert any("dead code" in f.title.lower() for f in findings)


def test_detects_long_parameter_list(findings):
    assert any("parameter" in f.title.lower() for f in findings)


def test_long_param_has_correct_count(findings):
    param_findings = [f for f in findings if "parameter" in f.title.lower()]
    # process_users has 8 args (including self), so title contains a number > 5
    assert any(any(str(n) in f.title for n in range(6, 20)) for f in param_findings)


def test_detects_missing_error_handling(findings):
    assert any("missing error handling" in f.title.lower() for f in findings)


def test_detects_god_function(findings):
    assert any("god function" in f.title.lower() for f in findings)


def test_detects_tight_coupling(findings):
    assert any("tight coupling" in f.title.lower() for f in findings)


def test_detects_feature_envy(findings):
    assert any("feature envy" in f.title.lower() for f in findings)


def test_all_findings_have_required_fields(findings):
    for f in findings:
        assert f.id
        assert f.title
        assert f.description
        assert f.impact
        assert f.fix_description
        assert 0.0 <= f.confidence <= 1.0


def test_invalid_syntax_returns_empty():
    analyzer = ASTAnalyzer()
    result = analyzer.analyze_file("bad.py", "def (broken syntax:")
    assert result == []

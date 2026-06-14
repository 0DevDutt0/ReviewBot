from __future__ import annotations

from reviewbot.models.review_models import Severity, parse_severity


def test_lowercase_pass_through():
    assert parse_severity("critical") == Severity.CRITICAL
    assert parse_severity("high") == Severity.HIGH
    assert parse_severity("medium") == Severity.MEDIUM
    assert parse_severity("low") == Severity.LOW
    assert parse_severity("info") == Severity.INFO


def test_title_case_normalised():
    assert parse_severity("High") == Severity.HIGH
    assert parse_severity("Medium") == Severity.MEDIUM
    assert parse_severity("Critical") == Severity.CRITICAL
    assert parse_severity("Low") == Severity.LOW
    assert parse_severity("Info") == Severity.INFO


def test_alias_major_maps_to_high():
    assert parse_severity("Major") == Severity.HIGH
    assert parse_severity("major") == Severity.HIGH


def test_alias_minor_maps_to_low():
    assert parse_severity("Minor") == Severity.LOW
    assert parse_severity("minor") == Severity.LOW


def test_alias_warning_maps_to_medium():
    assert parse_severity("warning") == Severity.MEDIUM


def test_alias_error_maps_to_high():
    assert parse_severity("error") == Severity.HIGH


def test_alias_note_maps_to_info():
    assert parse_severity("note") == Severity.INFO
    assert parse_severity("hint") == Severity.INFO


def test_unknown_returns_default():
    assert parse_severity("bogus") == Severity.MEDIUM
    assert parse_severity("") == Severity.MEDIUM


def test_custom_default():
    assert parse_severity("bogus", default="low") == Severity.LOW


def test_strips_whitespace():
    assert parse_severity("  high  ") == Severity.HIGH

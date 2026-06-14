from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum


class Severity(StrEnum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


_SEVERITY_ALIASES: dict[str, str] = {
    "major": "high",
    "minor": "low",
    "warning": "medium",
    "error": "high",
    "note": "info",
    "hint": "info",
    "suggestion": "low",
}


def parse_severity(raw: str, default: str = "medium") -> Severity:
    normalised = raw.strip().lower()
    normalised = _SEVERITY_ALIASES.get(normalised, normalised)
    try:
        return Severity(normalised)
    except ValueError:
        return Severity(default)


class ReviewCategory(StrEnum):
    ARCHITECTURE = "architecture"
    CODE_QUALITY = "code_quality"
    PERFORMANCE = "performance"
    TESTING = "testing"
    SECURITY = "security"
    DOCUMENTATION = "documentation"


@dataclass
class Finding:
    id: str
    agent: str
    category: ReviewCategory
    severity: Severity
    title: str
    file_path: str
    line_start: int
    line_end: int
    code_snippet: str
    description: str
    impact: str
    fix_description: str
    fix_code: str
    confidence: float
    why_it_matters: str | None = None
    mental_model: str | None = None
    step_by_step_fix: list[str] | None = None
    learn_more_url: str | None = None


@dataclass
class FileMetrics:
    path: str
    lines: int
    cyclomatic_complexity: float
    maintainability_index: float
    ast_findings: list[Finding] = field(default_factory=list)


@dataclass
class CodebaseIndex:
    root_path: str
    files: list[FileMetrics]
    dependency_graph: dict
    circular_dependencies: list[list[str]]
    core_modules: list[str]
    total_findings: int
    indexed_at: str


@dataclass
class ReviewSummary:
    review_id: str
    repo_path: str
    total_findings: int
    by_severity: dict[str, int]
    by_category: dict[str, int]
    recommendation: str
    executive_summary: str
    created_at: str

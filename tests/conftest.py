from __future__ import annotations

import uuid
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest

from reviewbot.models.review_models import (
    CodebaseIndex,
    FileMetrics,
    Finding,
    ReviewCategory,
    ReviewSummary,
    Severity,
)


def make_finding(
    severity: Severity = Severity.MEDIUM,
    category: ReviewCategory = ReviewCategory.CODE_QUALITY,
    file_path: str = "test.py",
    line_start: int = 1,
    line_end: int = 10,
    title: str = "Test finding",
    agent: str = "test",
    confidence: float = 0.9,
    code_snippet: str = "x = 1",
    fix_code: str = "x = 2",
) -> Finding:
    return Finding(
        id=str(uuid.uuid4()),
        agent=agent,
        category=category,
        severity=severity,
        title=title,
        file_path=file_path,
        line_start=line_start,
        line_end=line_end,
        code_snippet=code_snippet,
        description="A test finding",
        impact="Minor impact",
        fix_description="Fix it",
        fix_code=fix_code,
        confidence=confidence,
    )


@pytest.fixture
def sample_finding() -> Finding:
    return make_finding()


@pytest.fixture
def sample_findings() -> list[Finding]:
    return [
        make_finding(Severity.CRITICAL, title="Critical issue"),
        make_finding(Severity.HIGH, title="High issue"),
        make_finding(Severity.MEDIUM, title="Medium issue"),
        make_finding(Severity.LOW, title="Low issue"),
        make_finding(Severity.INFO, title="Info issue"),
    ]


@pytest.fixture
def sample_index() -> CodebaseIndex:
    fixture_dir = Path(__file__).parent / "fixtures"
    source = (fixture_dir / "sample_bad_code.py").read_text(encoding="utf-8")
    from reviewbot.indexer.ast_analyzer import ASTAnalyzer

    analyzer = ASTAnalyzer()
    ast_findings = analyzer.analyze_file(str(fixture_dir / "sample_bad_code.py"), source)

    file_metrics = FileMetrics(
        path=str(fixture_dir / "sample_bad_code.py"),
        lines=len(source.splitlines()),
        cyclomatic_complexity=3.5,
        maintainability_index=55.0,
        ast_findings=ast_findings,
    )
    return CodebaseIndex(
        root_path=str(fixture_dir),
        files=[file_metrics],
        dependency_graph={"nodes": ["a.py", "b.py"], "edges": [{"source": "a.py", "target": "b.py"}]},
        circular_dependencies=[],
        core_modules=["a.py"],
        total_findings=len(ast_findings),
        indexed_at=datetime.now(UTC).isoformat(),
    )


@pytest.fixture
def sample_summary() -> ReviewSummary:
    return ReviewSummary(
        review_id=str(uuid.uuid4()),
        repo_path="/tmp/test",
        total_findings=3,
        by_severity={"critical": 0, "high": 1, "medium": 2, "low": 0, "info": 0},
        by_category={"code_quality": 3, "architecture": 0, "performance": 0, "testing": 0, "security": 0, "documentation": 0},
        recommendation="COMMENT",
        executive_summary="Test summary",
        created_at=datetime.now(UTC).isoformat(),
    )


@pytest.fixture
def mock_groq_client() -> MagicMock:
    client = MagicMock()
    client.complete = AsyncMock(return_value='{"findings": []}')
    client.complete_json = AsyncMock(return_value={"findings": []})
    return client


@pytest.fixture
def mock_mistral_client() -> MagicMock:
    client = MagicMock()
    client.complete = AsyncMock(return_value='{"findings": []}')
    client.complete_json = AsyncMock(return_value={"findings": []})
    return client


@pytest.fixture
def mock_ollama_client() -> MagicMock:
    client = MagicMock()
    client.complete = AsyncMock(return_value='{"findings": []}')
    client.complete_json = AsyncMock(return_value={"findings": []})
    return client

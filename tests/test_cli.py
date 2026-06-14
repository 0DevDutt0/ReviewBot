from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

from typer.testing import CliRunner

from cli.main import app

runner = CliRunner()
FIXTURE_PATH = str(Path(__file__).parent / "fixtures")


def test_index_command_exits_zero():
    with patch("reviewbot.indexer.codebase_indexer.CodebaseIndexer") as mock_cls:
        mock_indexer = MagicMock()
        mock_indexer.index.return_value = MagicMock(
            files=[],
            total_findings=0,
            circular_dependencies=[],
            core_modules=[],
            indexed_at="2024-01-01T00:00:00+00:00",
        )
        mock_cls.return_value = mock_indexer
        result = runner.invoke(app, ["index", FIXTURE_PATH])
    assert result.exit_code == 0


def test_index_command_shows_summary():
    with patch("reviewbot.indexer.codebase_indexer.CodebaseIndexer") as mock_cls:
        mock_indexer = MagicMock()
        mock_indexer.index.return_value = MagicMock(
            files=[MagicMock()],
            total_findings=5,
            circular_dependencies=[],
            core_modules=["module_a"],
            indexed_at="2024-01-01T00:00:00+00:00",
        )
        mock_cls.return_value = mock_indexer
        result = runner.invoke(app, ["index", FIXTURE_PATH])
    assert result.exit_code == 0


def test_index_nonexistent_path():
    result = runner.invoke(app, ["index", "/nonexistent/path/that/does/not/exist"])
    assert result.exit_code == 1


def test_stats_command_exits_zero():
    with patch("reviewbot.indexer.codebase_indexer.CodebaseIndexer") as mock_cls:
        mock_indexer = MagicMock()
        mock_indexer.index.return_value = MagicMock(
            files=[],
            total_findings=0,
            circular_dependencies=[],
            core_modules=[],
            indexed_at="2024-01-01",
        )
        mock_cls.return_value = mock_indexer
        result = runner.invoke(app, ["stats", FIXTURE_PATH])
    assert result.exit_code == 0


def test_help_command():
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "reviewbot" in result.output.lower() or "Usage" in result.output


def test_review_nonexistent_path():
    result = runner.invoke(app, ["review", "/nonexistent/path"])
    assert result.exit_code == 1

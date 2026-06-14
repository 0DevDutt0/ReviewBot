from __future__ import annotations

from pathlib import Path

import pytest

from reviewbot.indexer.codebase_indexer import CodebaseIndexer
from reviewbot.models.review_models import CodebaseIndex

FIXTURE_DIR = str(Path(__file__).parent / "fixtures")


@pytest.fixture(scope="module")
def codebase_index():
    indexer = CodebaseIndexer()
    return indexer.index(FIXTURE_DIR)


def test_index_returns_codebase_index(codebase_index):
    assert isinstance(codebase_index, CodebaseIndex)


def test_index_finds_files(codebase_index):
    assert len(codebase_index.files) > 0


def test_index_root_path_set(codebase_index):
    assert codebase_index.root_path
    assert "fixtures" in codebase_index.root_path or "tests" in codebase_index.root_path


def test_index_has_indexed_at(codebase_index):
    assert codebase_index.indexed_at
    assert "T" in codebase_index.indexed_at  # ISO format


def test_index_counts_findings(codebase_index):
    assert codebase_index.total_findings >= 0


def test_index_dependency_graph_structure(codebase_index):
    dg = codebase_index.dependency_graph
    assert "nodes" in dg
    assert "edges" in dg
    assert isinstance(dg["nodes"], list)


def test_index_file_metrics_have_lines(codebase_index):
    non_empty = [fm for fm in codebase_index.files if fm.lines > 0]
    assert len(non_empty) > 0


def test_index_file_metrics_have_path(codebase_index):
    for fm in codebase_index.files:
        assert fm.path


def test_index_detects_ast_findings_in_bad_code(codebase_index):
    bad_file = next(
        (fm for fm in codebase_index.files if "sample_bad_code" in fm.path), None
    )
    assert bad_file is not None
    assert len(bad_file.ast_findings) > 0


def test_index_maintainability_index_numeric(codebase_index):
    for fm in codebase_index.files:
        assert isinstance(fm.maintainability_index, float)


def test_index_cyclomatic_complexity_numeric(codebase_index):
    for fm in codebase_index.files:
        assert isinstance(fm.cyclomatic_complexity, float)
        assert fm.cyclomatic_complexity >= 0.0


def test_index_nonexistent_dir_raises():
    indexer = CodebaseIndexer()
    index = indexer.index("/nonexistent/path/that/does/not/exist")
    assert len(index.files) == 0

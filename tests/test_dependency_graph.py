from __future__ import annotations

from reviewbot.indexer.dependency_graph import DependencyGraph

SIMPLE_CODE_A = """
import os
import sys
from reviewbot.models import review_models
"""

SIMPLE_CODE_B = """
from tests.fixtures import sample_bad_code
import os
"""

CIRCULAR_A = """
from module_b import something
"""

CIRCULAR_B = """
from module_a import something
"""


def test_build_adds_nodes():
    dg = DependencyGraph()
    dg.build([("a.py", SIMPLE_CODE_A)])
    assert "a.py" in dg.graph.nodes


def test_build_adds_edges():
    dg = DependencyGraph()
    dg.build([("a.py", SIMPLE_CODE_A)])
    successors = list(dg.graph.successors("a.py"))
    assert "os" in successors
    assert "sys" in successors


def test_empty_graph_no_cycles():
    dg = DependencyGraph()
    assert dg.get_circular_dependencies() == []


def test_detects_circular_dependencies():
    dg = DependencyGraph()
    dg.build([
        ("module_a", CIRCULAR_A),
        ("module_b", CIRCULAR_B),
    ])
    cycles = dg.get_circular_dependencies()
    assert len(cycles) > 0


def test_core_modules_empty_graph():
    dg = DependencyGraph()
    assert dg.get_core_modules() == []


def test_core_modules_returns_most_referenced():
    dg = DependencyGraph()
    dg.build([
        ("a.py", SIMPLE_CODE_A),
        ("b.py", SIMPLE_CODE_B),
    ])
    core = dg.get_core_modules(top_n=5)
    assert isinstance(core, list)
    assert "os" in core  # os is imported by both files


def test_to_adjacency_dict_structure():
    dg = DependencyGraph()
    dg.build([("a.py", SIMPLE_CODE_A)])
    d = dg.to_adjacency_dict()
    assert "nodes" in d
    assert "edges" in d
    assert isinstance(d["nodes"], list)
    assert isinstance(d["edges"], list)


def test_multiple_files():
    dg = DependencyGraph()
    dg.build([("a.py", SIMPLE_CODE_A), ("b.py", SIMPLE_CODE_B)])
    assert "a.py" in dg.graph.nodes
    assert "b.py" in dg.graph.nodes


def test_invalid_syntax_file():
    dg = DependencyGraph()
    dg.build([("bad.py", "def (broken:")])
    assert "bad.py" in dg.graph.nodes

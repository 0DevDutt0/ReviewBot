from __future__ import annotations

import ast

import networkx as nx


class DependencyGraph:
    def __init__(self) -> None:
        self.graph: nx.DiGraph = nx.DiGraph()

    def build(self, python_files: list[tuple[str, str]]) -> None:
        for path, source in python_files:
            self.graph.add_node(path)
            for imp in self._extract_imports(source):
                self.graph.add_edge(path, imp)

    def _extract_imports(self, source: str) -> list[str]:
        imports: list[str] = []
        try:
            tree = ast.parse(source)
        except SyntaxError:
            return imports
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append(alias.name)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imports.append(node.module)
        return imports

    def get_circular_dependencies(self) -> list[list[str]]:
        return [list(cycle) for cycle in nx.simple_cycles(self.graph)]

    def get_core_modules(self, top_n: int = 10) -> list[str]:
        if len(self.graph) == 0:
            return []
        scores = nx.pagerank(self.graph)
        return sorted(scores, key=lambda k: scores[k], reverse=True)[:top_n]

    def to_adjacency_dict(self) -> dict:
        nodes = list(self.graph.nodes())
        edges = list(self.graph.edges())
        return {
            "nodes": nodes,
            "edges": [{"source": s, "target": t} for s, t in edges],
        }

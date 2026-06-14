from __future__ import annotations

import logging
from datetime import UTC, datetime
from pathlib import Path

from radon.complexity import cc_visit
from radon.metrics import mi_visit

from reviewbot.indexer.ast_analyzer import ASTAnalyzer
from reviewbot.indexer.dependency_graph import DependencyGraph
from reviewbot.models.review_models import CodebaseIndex, FileMetrics

logger = logging.getLogger(__name__)


class CodebaseIndexer:
    def __init__(self) -> None:
        self.analyzer = ASTAnalyzer()

    def index(self, root_path: str) -> CodebaseIndex:
        root = Path(root_path).resolve()
        python_files = list(root.rglob("*.py"))
        python_files = [p for p in python_files if "_pycache_" not in str(p)]

        file_contents: list[tuple[str, str]] = []
        for py_file in python_files:
            try:
                source = py_file.read_text(encoding="utf-8", errors="replace")
                file_contents.append((str(py_file), source))
            except OSError as e:
                logger.warning("Cannot read %s: %s", py_file, e)

        dep_graph = DependencyGraph()
        dep_graph.build(file_contents)

        file_metrics: list[FileMetrics] = []
        for file_path, source in file_contents:
            metrics = self._analyze_file(file_path, source)
            file_metrics.append(metrics)

        total_findings = sum(len(fm.ast_findings) for fm in file_metrics)

        return CodebaseIndex(
            root_path=str(root),
            files=file_metrics,
            dependency_graph=dep_graph.to_adjacency_dict(),
            circular_dependencies=dep_graph.get_circular_dependencies(),
            core_modules=dep_graph.get_core_modules(),
            total_findings=total_findings,
            indexed_at=datetime.now(UTC).isoformat(),
        )

    def _analyze_file(self, file_path: str, source: str) -> FileMetrics:
        lines = source.splitlines()
        line_count = len(lines)

        try:
            cc_results = cc_visit(source)
            avg_cc = (
                sum(r.complexity for r in cc_results) / len(cc_results)
                if cc_results
                else 0.0
            )
        except Exception:
            avg_cc = 0.0

        try:
            mi = mi_visit(source, multi=True)
        except Exception:
            mi = 0.0

        ast_findings = self.analyzer.analyze_file(file_path, source)

        return FileMetrics(
            path=file_path,
            lines=line_count,
            cyclomatic_complexity=round(avg_cc, 2),
            maintainability_index=round(float(mi), 2),
            ast_findings=ast_findings,
        )

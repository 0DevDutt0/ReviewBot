from __future__ import annotations

import ast
import uuid
from collections import defaultdict

from radon.complexity import cc_visit

from reviewbot.models.review_models import Finding, ReviewCategory, Severity

_OPEN_CALLS = {"open"}
_REQUEST_CALLS = {"get", "post", "put", "delete", "patch", "request"}


class ASTAnalyzer:
    def analyze_file(self, path: str, source: str) -> list[Finding]:
        try:
            tree = ast.parse(source, filename=path)
        except SyntaxError:
            return []

        findings: list[Finding] = []
        lines = source.splitlines()
        findings.extend(self._check_star_imports(tree, path, lines))
        findings.extend(self._check_mutable_defaults(tree, path, lines))
        findings.extend(self._check_bare_except(tree, path, lines))
        findings.extend(self._check_global_mutation(tree, path, lines))
        findings.extend(self._check_dead_code(tree, path, lines))
        findings.extend(self._check_long_parameter_list(tree, path, lines))
        findings.extend(self._check_missing_error_handling(tree, path, lines))
        findings.extend(self._check_god_function(tree, path, source))
        findings.extend(self._check_tight_coupling(tree, path, lines))
        findings.extend(self._check_feature_envy(tree, path, lines))
        return findings

    def _make(
        self,
        *,
        path: str,
        line_start: int,
        line_end: int,
        lines: list[str],
        title: str,
        description: str,
        impact: str,
        fix_description: str,
        fix_code: str,
        severity: Severity,
        category: ReviewCategory,
        confidence: float = 0.9,
    ) -> Finding:
        snippet_lines = lines[max(0, line_start - 1) : line_end]
        snippet = "\n".join(snippet_lines[:5])
        return Finding(
            id=str(uuid.uuid4()),
            agent="ast_analyzer",
            category=category,
            severity=severity,
            title=title,
            file_path=path,
            line_start=line_start,
            line_end=line_end,
            code_snippet=snippet,
            description=description,
            impact=impact,
            fix_description=fix_description,
            fix_code=fix_code,
            confidence=confidence,
        )

    def _check_star_imports(self, tree: ast.AST, path: str, lines: list[str]) -> list[Finding]:
        findings = []
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    if alias.name == "*":
                        findings.append(
                            self._make(
                                path=path,
                                line_start=node.lineno,
                                line_end=node.lineno,
                                lines=lines,
                                title="Star import pollutes namespace",
                                description=f"`from {node.module} import *` imports all public names into the current namespace.",
                                impact="Namespace pollution, hidden dependencies, import shadowing.",
                                fix_description="Import only the names you need.",
                                fix_code=f"from {node.module} import SomeClass, some_function",
                                severity=Severity.MEDIUM,
                                category=ReviewCategory.CODE_QUALITY,
                            )
                        )
        return findings

    def _check_mutable_defaults(self, tree: ast.AST, path: str, lines: list[str]) -> list[Finding]:
        findings = []
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            defaults = node.args.defaults + node.args.kw_defaults
            for default in defaults:
                if default is None:
                    continue
                if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                    findings.append(
                        self._make(
                            path=path,
                            line_start=node.lineno,
                            line_end=node.lineno,
                            lines=lines,
                            title="Mutable default argument",
                            description=f"Function `{node.name}` uses a mutable default argument (list/dict/set). The same object is shared across all calls.",
                            impact="Shared mutable state causes hard-to-debug bugs when the default is mutated.",
                            fix_description="Use `None` as default and initialise inside the function.",
                            fix_code=f"def {node.name}(items=None):\n    if items is None:\n        items = []",
                            severity=Severity.HIGH,
                            category=ReviewCategory.CODE_QUALITY,
                        )
                    )
        return findings

    def _check_bare_except(self, tree: ast.AST, path: str, lines: list[str]) -> list[Finding]:
        findings = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.ExceptHandler):
                continue
            if node.type is None:
                findings.append(
                    self._make(
                        path=path,
                        line_start=node.lineno,
                        line_end=node.lineno,
                        lines=lines,
                        title="Bare except clause",
                        description="A bare `except:` catches all exceptions including `SystemExit`, `KeyboardInterrupt`, and `GeneratorExit`.",
                        impact="Swallows critical signals, masks errors, and makes debugging impossible.",
                        fix_description="Catch specific exceptions.",
                        fix_code="except (ValueError, TypeError) as e:\n    logger.error(e)",
                        severity=Severity.HIGH,
                        category=ReviewCategory.CODE_QUALITY,
                    )
                )
        return findings

    def _check_global_mutation(self, tree: ast.AST, path: str, lines: list[str]) -> list[Finding]:
        findings = []
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for child in ast.walk(node):
                if isinstance(child, ast.Global):
                    findings.append(
                        self._make(
                            path=path,
                            line_start=child.lineno,
                            line_end=child.lineno,
                            lines=lines,
                            title="Global variable mutation",
                            description=f"Function `{node.name}` mutates global variable(s): {', '.join(child.names)}.",
                            impact="Global state creates hidden coupling and makes testing difficult.",
                            fix_description="Pass state explicitly as parameters or use a class.",
                            fix_code="# Refactor to pass state as parameter or encapsulate in a class",
                            severity=Severity.MEDIUM,
                            category=ReviewCategory.ARCHITECTURE,
                        )
                    )
        return findings

    def _check_dead_code(self, tree: ast.AST, path: str, lines: list[str]) -> list[Finding]:
        findings = []
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            body = node.body
            for i, stmt in enumerate(body[:-1]):
                if isinstance(stmt, (ast.Return, ast.Raise)):
                    findings.append(
                        self._make(
                            path=path,
                            line_start=body[i + 1].lineno,
                            line_end=body[i + 1].lineno,
                            lines=lines,
                            title="Dead code after return/raise",
                            description=f"Unreachable statement in `{node.name}` after return/raise.",
                            impact="Dead code is misleading and increases maintenance burden.",
                            fix_description="Remove the unreachable statement.",
                            fix_code="# Remove the statement after the return/raise",
                            severity=Severity.LOW,
                            category=ReviewCategory.CODE_QUALITY,
                        )
                    )
        return findings

    def _check_long_parameter_list(
        self, tree: ast.AST, path: str, lines: list[str]
    ) -> list[Finding]:
        findings = []
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            args = node.args
            total = (
                len(args.args)
                + len(args.posonlyargs)
                + len(args.kwonlyargs)
                + (1 if args.vararg else 0)
                + (1 if args.kwarg else 0)
            )
            if total > 5:
                findings.append(
                    self._make(
                        path=path,
                        line_start=node.lineno,
                        line_end=node.lineno,
                        lines=lines,
                        title=f"Long parameter list ({total} params)",
                        description=f"Function `{node.name}` has {total} parameters (>5). This indicates the function may be doing too much.",
                        impact="Hard to call correctly, hard to test, often indicates a design smell.",
                        fix_description="Group related parameters into a dataclass or config object.",
                        fix_code="@dataclass\nclass Config:\n    param1: str\n    param2: int\n\ndef func(config: Config) -> None: ...",
                        severity=Severity.MEDIUM,
                        category=ReviewCategory.CODE_QUALITY,
                    )
                )
        return findings

    def _check_missing_error_handling(
        self, tree: ast.AST, path: str, lines: list[str]
    ) -> list[Finding]:
        findings = []

        class _TryChecker(ast.NodeVisitor):
            def __init__(self) -> None:
                self.in_try = False
                self.results: list[ast.Call] = []

            def visit_Try(self, node: ast.Try) -> None:
                prev = self.in_try
                self.in_try = True
                self.generic_visit(node)
                self.in_try = prev

            def visit_Call(self, node: ast.Call) -> None:
                if self.in_try:
                    self.generic_visit(node)
                    return
                func = node.func
                name = ""
                if isinstance(func, ast.Name):
                    name = func.id
                elif isinstance(func, ast.Attribute):
                    name = func.attr
                if name in _OPEN_CALLS or (
                    name in _REQUEST_CALLS
                    and isinstance(func, ast.Attribute)
                    and isinstance(func.value, ast.Name)
                    and func.value.id in ("requests", "httpx")
                ):
                    self.results.append(node)
                self.generic_visit(node)

        checker = _TryChecker()
        checker.visit(tree)
        for call in checker.results:
            func = call.func
            call_name = func.id if isinstance(func, ast.Name) else getattr(func, "attr", "call")
            findings.append(
                self._make(
                    path=path,
                    line_start=call.lineno,
                    line_end=call.lineno,
                    lines=lines,
                    title=f"Missing error handling around `{call_name}()`",
                    description=f"Call to `{call_name}()` is not wrapped in a try/except block.",
                    impact="Unhandled exceptions crash the process. File I/O and HTTP calls often fail in production.",
                    fix_description="Wrap in try/except and handle the specific exception.",
                    fix_code="try:\n    result = open(path)\nexcept OSError as e:\n    logger.error('Failed to open file: %s', e)\n    raise",
                    severity=Severity.HIGH,
                    category=ReviewCategory.CODE_QUALITY,
                )
            )
        return findings

    def _check_god_function(self, tree: ast.AST, path: str, source: str) -> list[Finding]:
        findings = []
        lines = source.splitlines()
        try:
            cc_results = {r.name: r.complexity for r in cc_visit(source)}
        except Exception:
            cc_results = {}

        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            func_lines = node.end_lineno - node.lineno + 1 if node.end_lineno else 0
            cc = cc_results.get(node.name, 0)
            if func_lines > 50 or cc > 10:
                reason = []
                if func_lines > 50:
                    reason.append(f"{func_lines} lines")
                if cc > 10:
                    reason.append(f"cyclomatic complexity {cc}")
                findings.append(
                    self._make(
                        path=path,
                        line_start=node.lineno,
                        line_end=node.end_lineno or node.lineno,
                        lines=lines,
                        title=f"God function `{node.name}` ({', '.join(reason)})",
                        description=f"Function `{node.name}` is too large: {', '.join(reason)}.",
                        impact="Hard to read, test, and maintain. High cognitive load.",
                        fix_description="Extract cohesive blocks into smaller, named helper functions.",
                        fix_code="# Break into smaller functions with single responsibilities",
                        severity=Severity.HIGH,
                        category=ReviewCategory.CODE_QUALITY,
                    )
                )
        return findings

    def _check_tight_coupling(self, tree: ast.AST, path: str, lines: list[str]) -> list[Finding]:
        findings = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            init_method = next(
                (
                    n
                    for n in node.body
                    if isinstance(n, ast.FunctionDef) and n.name == "__init__"
                ),
                None,
            )
            if init_method is None:
                continue
            instantiations: set[str] = set()
            for child in ast.walk(init_method):
                if isinstance(child, ast.Call) and isinstance(child.func, ast.Name):
                    name = child.func.id
                    if name[0].isupper():
                        instantiations.add(name)
            if len(instantiations) > 3:
                findings.append(
                    self._make(
                        path=path,
                        line_start=node.lineno,
                        line_end=node.lineno,
                        lines=lines,
                        title=f"Tight coupling in `{node.name}.__init__`",
                        description=f"`{node.name}.__init__` directly instantiates {len(instantiations)} concrete classes: {', '.join(sorted(instantiations))}.",
                        impact="Breaks dependency inversion. Makes unit testing without real dependencies impossible.",
                        fix_description="Inject dependencies through the constructor instead of creating them inside.",
                        fix_code=f"class {node.name}:\n    def __init__(self, dep_a: DepA, dep_b: DepB) -> None:\n        self.dep_a = dep_a",
                        severity=Severity.HIGH,
                        category=ReviewCategory.ARCHITECTURE,
                    )
                )
        return findings

    def _check_feature_envy(self, tree: ast.AST, path: str, lines: list[str]) -> list[Finding]:
        findings = []
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            attr_access: defaultdict[str, int] = defaultdict(int)
            for child in ast.walk(node):
                if (
                    isinstance(child, ast.Attribute)
                    and isinstance(child.value, ast.Name)
                    and child.value.id != "self"
                ):
                    attr_access[child.value.id] += 1
            envious = {obj: cnt for obj, cnt in attr_access.items() if cnt > 3}
            for obj, cnt in envious.items():
                findings.append(
                    self._make(
                        path=path,
                        line_start=node.lineno,
                        line_end=node.end_lineno or node.lineno,
                        lines=lines,
                        title=f"Feature envy: `{node.name}` heavily uses `{obj}` ({cnt}x)",
                        description=f"Function `{node.name}` accesses `{obj}` {cnt} times, suggesting this logic belongs in `{obj}`'s class.",
                        impact="Violates the Law of Demeter. Logic is in the wrong place.",
                        fix_description=f"Move this logic into the class that owns `{obj}`.",
                        fix_code=f"# Move the logic that operates on `{obj}` into its class",
                        severity=Severity.LOW,
                        category=ReviewCategory.ARCHITECTURE,
                    )
                )
        return findings

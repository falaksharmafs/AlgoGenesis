"""Accepting a submitted solution.

People paste solutions in the form the judge gave them — usually
``class Solution: def twoSum(self, nums, target)``. This module inspects that
source statically (so mistakes are reported before anything executes) and then
wraps it into the ``solve(instance)`` shape the benchmark runner expects.

The wrapper is deliberately forgiving: a top-level function, a differently
named method, or a single public method on any class will all be found.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass, field
from typing import Optional

from .base import Problem


@dataclass
class IntakeReport:
    ok: bool = False
    error: str = ""
    classes: list[str] = field(default_factory=list)
    functions: list[str] = field(default_factory=list)
    methods: dict[str, list[str]] = field(default_factory=dict)
    entry_found: str = ""
    entry_exact: bool = False
    imports: list[str] = field(default_factory=list)
    line_count: int = 0
    notes: list[str] = field(default_factory=list)


def inspect_source(code: str, problem: Problem) -> IntakeReport:
    """Parse a submission and work out how to call it — without running it."""
    report = IntakeReport(line_count=len((code or "").strip().splitlines()))

    if not (code or "").strip():
        report.error = "No code was submitted."
        return report

    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        report.error = f"Syntax error on line {exc.lineno}: {exc.msg}"
        return report

    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            report.classes.append(node.name)
            report.methods[node.name] = [
                item.name
                for item in node.body
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
                and not item.name.startswith("__")
            ]
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            module = getattr(node, "module", None) or ""
            names = [alias.name for alias in node.names]
            report.imports.append(module or ", ".join(names))

    report.functions = [
        node.name
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    ]

    # Preferred: the exact method name the problem declares.
    everywhere = list(report.functions) + [m for ms in report.methods.values() for m in ms]
    if problem.entry in everywhere:
        report.entry_found = problem.entry
        report.entry_exact = True
    else:
        # A single public method on a single class is unambiguous enough.
        single_class = [
            (cls, methods) for cls, methods in report.methods.items() if len(methods) == 1
        ]
        if len(single_class) == 1:
            report.entry_found = single_class[0][1][0]
            report.notes.append(
                f"Expected a method named '{problem.entry}' but found "
                f"'{report.entry_found}' — using that."
            )
        elif len(report.functions) == 1:
            report.entry_found = report.functions[0]
            report.notes.append(
                f"No class found; using the top-level function '{report.entry_found}'."
            )

    if not report.entry_found:
        report.error = (
            f"Could not find an entry point. Define a method named "
            f"'{problem.entry}' (on a class Solution, as the judge gives it) "
            f"or a single top-level function."
        )
        return report

    if "input(" in code or "sys.stdin" in code:
        report.notes.append(
            "This reads from standard input. The harness passes arguments directly, "
            "so those reads will fail."
        )

    report.ok = True
    return report


ADAPTER = '''

# --- AlgoGenesis harness adapter -------------------------------------------
# Bridges the submitted solution to solve(instance). Everything above this
# line is exactly as submitted.

def _algogenesis_entry():
    preferred = {entry!r}
    candidates = []

    obj = globals().get("Solution")
    if isinstance(obj, type):
        instance = obj()
        if hasattr(instance, preferred):
            return getattr(instance, preferred)
        for name in dir(instance):
            if not name.startswith("_") and callable(getattr(instance, name)):
                candidates.append(getattr(instance, name))

    fn = globals().get(preferred)
    if callable(fn):
        return fn

    for value in list(globals().values()):
        if isinstance(value, type) and value.__name__ != "Solution":
            try:
                built = value()
            except Exception:
                continue
            if hasattr(built, preferred):
                return getattr(built, preferred)

    for name, value in globals().items():
        if name.startswith("_") or name in ("solve",):
            continue
        if callable(value) and getattr(value, "__module__", None) == __name__:
            candidates.append(value)

    if len(candidates) == 1:
        return candidates[0]
    if candidates:
        return candidates[0]
    raise AttributeError("no callable entry point named " + preferred + " was found")


_ALGOGENESIS_FN = None


def solve(instance):
    global _ALGOGENESIS_FN
    if _ALGOGENESIS_FN is None:
        _ALGOGENESIS_FN = _algogenesis_entry()
    return _ALGOGENESIS_FN({call})
'''


def build_module(code: str, problem: Problem, *, entry: Optional[str] = None) -> str:
    """Wrap a submission so the existing benchmark runner can execute it."""
    call = ", ".join(f'instance[{arg!r}]' for arg in problem.args)
    adapter = ADAPTER.format(entry=entry or problem.entry, call=call)
    return (code or "").rstrip() + "\n" + adapter

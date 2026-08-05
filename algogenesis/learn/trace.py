"""Execution tracing.

The engine behind Learn Mode. An algorithm written against this API records
what it did — every comparison, swap, write, pointer move and recursive call —
together with the source line that caused it. The interface replays that
recording, so the visualization and the highlighted line of code are the same
event seen twice rather than two things kept in sync by hand.

Deliberately explicit rather than automatic. ``sys.settrace`` over arbitrary
code produces a flood of events with no semantics: it can see that a variable
changed but not that two elements were *compared*. Algorithms here call
``t.gt(i, j)`` and ``t.swap(i, j)``, so every recorded step means something a
learner can be shown.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Optional

#: Hard ceilings. A trace is a teaching aid, not a benchmark — an animation of
#: half a million steps helps nobody, and the payload has to reach a browser.
MAX_STEPS = 12000
MAX_ELEMENTS = 96


class TraceLimit(RuntimeError):
    """Raised internally when a trace exceeds its step budget."""


@dataclass
class Step:
    """One recorded event.

    Kept deliberately compact: this is serialised per step and shipped to the
    browser, so it carries deltas rather than whole-array snapshots.
    """

    k: str  # kind: compare | swap | write | read | pointer | region | call | ret | note | done
    l: int = 0  # source line in the traced function
    i: list[int] = field(default_factory=list)  # indices involved
    w: list[list[Any]] = field(default_factory=list)  # writes as [index, value]
    p: dict[str, int] = field(default_factory=dict)  # named pointers
    r: list[dict[str, Any]] = field(default_factory=list)  # highlighted regions
    d: int = 0  # recursion depth
    n: str = ""  # human note
    res: Optional[bool] = None  # result of a comparison

    def as_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {"k": self.k, "l": self.l, "d": self.d}
        if self.i:
            out["i"] = self.i
        if self.w:
            out["w"] = self.w
        if self.p:
            out["p"] = self.p
        if self.r:
            out["r"] = self.r
        if self.n:
            out["n"] = self.n
        if self.res is not None:
            out["res"] = self.res
        return out


class Trace:
    """The object a traced algorithm is written against."""

    def __init__(self, data: Iterable[Any], *, max_steps: int = MAX_STEPS) -> None:
        self.data: list[Any] = list(data)
        self.initial: list[Any] = list(self.data)
        self.steps: list[Step] = []
        self.max_steps = max_steps
        self.comparisons = 0
        self.swaps = 0
        self.writes = 0
        self.reads = 0
        self.depth = 0
        self.max_depth = 0
        self._pointers: dict[str, int] = {}
        self._regions: list[dict[str, Any]] = []
        self._base_line = 0
        self.truncated = False

    # -- internals ------------------------------------------------------
    @property
    def n(self) -> int:
        return len(self.data)

    def _line(self) -> int:
        """The line in the *traced algorithm* that called us."""
        frame = sys._getframe(2)
        line = frame.f_lineno
        return max(0, line - self._base_line) if self._base_line else line

    def _record(self, step: Step) -> None:
        if len(self.steps) >= self.max_steps:
            self.truncated = True
            raise TraceLimit
        step.d = self.depth
        step.p = dict(self._pointers)
        step.r = [dict(region) for region in self._regions]
        self.steps.append(step)

    # -- the API algorithms use ------------------------------------------
    def gt(self, i: int, j: int) -> bool:
        """Is data[i] greater than data[j]? Records the comparison."""
        self.comparisons += 1
        result = self.data[i] > self.data[j]
        self._record(Step(k="compare", l=self._line(), i=[i, j], res=result))
        return result

    def lt(self, i: int, j: int) -> bool:
        self.comparisons += 1
        result = self.data[i] < self.data[j]
        self._record(Step(k="compare", l=self._line(), i=[i, j], res=result))
        return result

    def le(self, i: int, j: int) -> bool:
        self.comparisons += 1
        result = self.data[i] <= self.data[j]
        self._record(Step(k="compare", l=self._line(), i=[i, j], res=result))
        return result

    def cmp_value(self, i: int, value: Any, op: str = "==") -> bool:
        """Compare an element against a loose value — for searches."""
        self.comparisons += 1
        left = self.data[i]
        result = {
            "==": left == value,
            "<": left < value,
            ">": left > value,
            "<=": left <= value,
            ">=": left >= value,
        }[op]
        self._record(
            Step(k="compare", l=self._line(), i=[i], res=result, n=f"data[{i}] {op} {value}")
        )
        return result

    def decide(
        self,
        left: Any,
        right: Any,
        indices: Iterable[int],
        *,
        op: str = "<=",
        note: str = "",
    ) -> bool:
        """Record a comparison between values held outside the live array.

        Merge sort compares elements sitting in temporary buffers, so there is
        no pair of live indices to point at — but the learner still needs to
        see which positions those values came from.
        """
        self.comparisons += 1
        result = {
            "<=": left <= right,
            "<": left < right,
            ">": left > right,
            ">=": left >= right,
            "==": left == right,
        }[op]
        self._record(
            Step(k="compare", l=self._line(), i=list(indices), res=result, n=note)
        )
        return result

    def swap(self, i: int, j: int) -> None:
        self.swaps += 1
        self.data[i], self.data[j] = self.data[j], self.data[i]
        self._record(
            Step(
                k="swap",
                l=self._line(),
                i=[i, j],
                w=[[i, self.data[i]], [j, self.data[j]]],
            )
        )

    def get(self, i: int) -> Any:
        self.reads += 1
        self._record(Step(k="read", l=self._line(), i=[i]))
        return self.data[i]

    def peek(self, i: int) -> Any:
        """Read without recording — for bookkeeping the learner need not see."""
        return self.data[i]

    def set(self, i: int, value: Any, note: str = "") -> None:
        self.writes += 1
        self.data[i] = value
        self._record(Step(k="write", l=self._line(), i=[i], w=[[i, value]], n=note))

    def pointers(self, **named: Optional[int]) -> None:
        """Move named cursors. Passing None removes one."""
        for name, index in named.items():
            if index is None:
                self._pointers.pop(name, None)
            else:
                self._pointers[name] = int(index)
        self._record(Step(k="pointer", l=self._line()))

    def region(self, name: str, lo: int, hi: int, tone: str = "focus") -> None:
        """Highlight a span, e.g. the sub-array a recursive call owns."""
        self._regions = [r for r in self._regions if r["name"] != name]
        self._regions.append({"name": name, "lo": lo, "hi": hi, "tone": tone})
        self._record(Step(k="region", l=self._line(), n=name))

    def clear_region(self, name: str) -> None:
        self._regions = [r for r in self._regions if r["name"] != name]
        self._record(Step(k="region", l=self._line(), n=name))

    def call(self, label: str) -> None:
        self.depth += 1
        self.max_depth = max(self.max_depth, self.depth)
        self._record(Step(k="call", l=self._line(), n=label))

    def ret(self, label: str = "") -> None:
        self._record(Step(k="ret", l=self._line(), n=label))
        self.depth = max(0, self.depth - 1)

    def note(self, text: str) -> None:
        self._record(Step(k="note", l=self._line(), n=text))

    def done(self, text: str = "") -> None:
        self._record(Step(k="done", l=self._line(), n=text))


# ---------------------------------------------------------------------------
# Running a traced algorithm
# ---------------------------------------------------------------------------


@dataclass
class TraceResult:
    algorithm: str
    initial: list[Any]
    final: list[Any]
    steps: list[dict[str, Any]]
    source: str
    comparisons: int
    swaps: int
    writes: int
    reads: int
    max_depth: int
    truncated: bool
    correct: bool
    note: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "algorithm": self.algorithm,
            "initial": self.initial,
            "final": self.final,
            "steps": self.steps,
            "source": self.source,
            "comparisons": self.comparisons,
            "swaps": self.swaps,
            "writes": self.writes,
            "reads": self.reads,
            "max_depth": self.max_depth,
            "truncated": self.truncated,
            "correct": self.correct,
        }


def run_trace(
    fn: Callable[..., Any],
    data: Iterable[Any],
    *,
    name: str = "",
    expected: Optional[Any] = None,
    max_steps: int = MAX_STEPS,
    **kwargs: Any,
) -> TraceResult:
    """Execute a traced algorithm and collect its recording."""
    import inspect
    import textwrap

    values = list(data)[:MAX_ELEMENTS]
    trace = Trace(values, max_steps=max_steps)

    try:
        source = textwrap.dedent(inspect.getsource(fn))
        # Line numbers are recorded relative to the function's own first line,
        # so they index the source shown in the interface.
        trace._base_line = fn.__code__.co_firstlineno - 1
    except (OSError, TypeError):  # pragma: no cover
        source = ""

    result_value = None
    try:
        result_value = fn(trace, **kwargs)
    except TraceLimit:
        trace.truncated = True
    except Exception as exc:  # noqa: BLE001 - a broken demo must not crash the page
        trace.note(f"stopped: {type(exc).__name__}: {exc}")

    if expected is None:
        correct = True
    elif isinstance(expected, list):
        correct = trace.data == expected
    else:
        correct = result_value == expected

    return TraceResult(
        algorithm=name or getattr(fn, "__name__", "algorithm"),
        initial=trace.initial,
        final=list(trace.data),
        steps=[step.as_dict() for step in trace.steps],
        source=source,
        comparisons=trace.comparisons,
        swaps=trace.swaps,
        writes=trace.writes,
        reads=trace.reads,
        max_depth=trace.max_depth,
        truncated=trace.truncated,
        correct=correct,
    )

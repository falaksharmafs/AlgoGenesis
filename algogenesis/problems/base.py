"""The problem catalogue.

A competitive-programming problem is, structurally, exactly what this codebase
already calls a benchmark domain: a fixed signature, stated constraints, a
checkable answer and a naive baseline to beat. So each catalogued problem
registers itself as a domain and the existing subprocess runner works on it
unchanged.

On provenance: problem numbers, titles, difficulty and tags are facts and are
used as identifiers. Every statement in this catalogue is written from scratch
in our own words — nothing is copied from any platform.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Optional, Sequence

#: Problems are grouped by the technique they teach, not by their tags.
FAMILIES: dict[str, str] = {
    "array": "Arrays & Hashing",
    "two-pointers": "Two Pointers",
    "sliding-window": "Sliding Window",
    "binary-search": "Binary Search",
    "stack": "Stack & Monotonic",
    "linked-list": "Linked List",
    "tree": "Trees",
    "graph": "Graphs",
    "dp": "Dynamic Programming",
    "greedy": "Greedy",
    "heap": "Heap & Priority Queue",
    "intervals": "Intervals",
    "matrix": "Matrix",
    "bits": "Bit Manipulation",
    "design": "Design",
    "math": "Math & Simulation",
    "backtracking": "Backtracking",
    "trie": "Trie & Strings",
}

DIFFICULTIES = ("Easy", "Medium", "Hard")


@dataclass
class Approach:
    """A known way to solve the problem, for the Research stage to survey."""

    name: str
    time: str
    space: str
    note: str
    optimal: bool = False


@dataclass
class Problem:
    """One catalogued problem, with everything needed to measure a solution."""

    id: int
    slug: str
    title: str
    difficulty: str
    family: str
    tags: tuple[str, ...]

    #: Written in our own words. Never copied.
    statement: str
    #: What the solver must implement, in LeetCode's own method form.
    entry: str
    #: Instance keys, in the order the entry method takes them.
    args: tuple[str, ...]
    signature: str
    #: What the size parameter actually scales in a generated instance.
    scale_note: str

    instance_fn: Callable[[int, int], dict[str, Any]]
    reference_fn: Callable[[dict[str, Any]], Any]

    #: The naive solution a beginner writes. Every submission is measured
    #: against this, so it must be correct — just slow.
    brute_source: str
    #: The canonical efficient solution, for a second point of comparison.
    optimal_source: str

    approaches: list[Approach] = field(default_factory=list)
    sizes: tuple[int, ...] = (200, 800, 3200, 12800)
    #: Sizes the quadratic brute force can survive, when they differ.
    brute_sizes: Optional[tuple[int, ...]] = None
    #: Some problems accept more than one correct answer.
    compare: Optional[Callable[[Any, Any], bool]] = None
    hints: tuple[str, ...] = ()

    @property
    def key(self) -> str:
        return f"lc:{self.slug}"

    @property
    def label(self) -> str:
        return f"{self.id}. {self.title}"

    @property
    def optimal_approach(self) -> Optional[Approach]:
        return next((a for a in self.approaches if a.optimal), None)

    def matches(self, answer: Any, expected: Any) -> bool:
        if self.compare is not None:
            return bool(self.compare(answer, expected))
        return answer == expected


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------

REGISTRY: dict[str, Problem] = {}


def register(problem: Problem) -> Problem:
    if problem.slug in REGISTRY:
        raise ValueError(f"duplicate problem slug '{problem.slug}'")
    REGISTRY[problem.slug] = problem
    return problem


def get(slug: str) -> Optional[Problem]:
    return REGISTRY.get(slug.replace("lc:", ""))


def all_problems() -> list[Problem]:
    return sorted(REGISTRY.values(), key=lambda p: p.id)


def by_family() -> dict[str, list[Problem]]:
    grouped: dict[str, list[Problem]] = {}
    for problem in all_problems():
        grouped.setdefault(problem.family, []).append(problem)
    return grouped


def search(
    query: str = "",
    *,
    difficulty: Sequence[str] = (),
    families: Sequence[str] = (),
    tags: Sequence[str] = (),
) -> list[Problem]:
    text = query.strip().lower()
    out = []
    for problem in all_problems():
        if difficulty and problem.difficulty not in difficulty:
            continue
        if families and problem.family not in families:
            continue
        if tags and not set(tags) & set(problem.tags):
            continue
        if text:
            haystack = f"{problem.id} {problem.title} {problem.slug} {' '.join(problem.tags)}".lower()
            if text not in haystack:
                continue
        out.append(problem)
    return out


def stats() -> dict[str, Any]:
    problems = all_problems()
    return {
        "total": len(problems),
        "easy": sum(1 for p in problems if p.difficulty == "Easy"),
        "medium": sum(1 for p in problems if p.difficulty == "Medium"),
        "hard": sum(1 for p in problems if p.difficulty == "Hard"),
        "families": len({p.family for p in problems}),
    }

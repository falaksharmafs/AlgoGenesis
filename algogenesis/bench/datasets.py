"""Problem domains: instance generators plus trusted reference solutions.

The Benchmark Agent does not ask a model how fast something is. It builds a
seeded instance, runs the candidate's ``solve`` against a reference answer, and
reports what the clock actually said. Everything in this module therefore has
to be correct rather than merely plausible.
"""

from __future__ import annotations

import heapq
import random
from typing import Any, Callable, Optional

# ---------------------------------------------------------------------------
# Instance generators
# ---------------------------------------------------------------------------


def _graph_instance(size: int, seed: int) -> dict[str, Any]:
    """A sparse weighted graph with a guaranteed source->target path."""
    rng = random.Random(seed)
    n = max(8, size)
    adj: list[list[tuple[int, int]]] = [[] for _ in range(n)]

    def link(u: int, v: int) -> None:
        w = rng.randint(1, 100)
        adj[u].append((v, w))
        adj[v].append((u, w))

    # A spanning path keeps the graph connected; extra chords make it sparse-random.
    order = list(range(n))
    rng.shuffle(order)
    for i in range(n - 1):
        link(order[i], order[i + 1])
    for _ in range(int(n * 1.4)):
        u, v = rng.randrange(n), rng.randrange(n)
        if u != v:
            link(u, v)

    return {"n": n, "adj": adj, "source": order[0], "target": order[-1]}


def _graph_reference(instance: dict[str, Any]) -> int:
    adj, source, target = instance["adj"], instance["source"], instance["target"]
    dist = {source: 0}
    heap = [(0, source)]
    while heap:
        d, u = heapq.heappop(heap)
        if u == target:
            return d
        if d > dist.get(u, float("inf")):
            continue
        for v, w in adj[u]:
            nd = d + w
            if nd < dist.get(v, float("inf")):
                dist[v] = nd
                heapq.heappush(heap, (nd, v))
    return -1


def _sorting_instance(size: int, seed: int) -> dict[str, Any]:
    """Partially ordered data — the regime where run detection can pay off."""
    rng = random.Random(seed)
    n = max(16, size)
    data = list(range(n))
    # Break the sorted sequence into a handful of shuffled blocks.
    block = max(4, n // 12)
    for start in range(0, n, block):
        chunk = data[start : start + block]
        if rng.random() < 0.45:
            rng.shuffle(chunk)
        data[start : start + block] = chunk
    for _ in range(n // 20):
        i, j = rng.randrange(n), rng.randrange(n)
        data[i], data[j] = data[j], data[i]
    return {"data": data}


def _sorting_reference(instance: dict[str, Any]) -> list[int]:
    return sorted(instance["data"])


def _string_instance(size: int, seed: int) -> dict[str, Any]:
    rng = random.Random(seed)
    alphabet = "abcdefgh"
    n = max(64, size * 8)
    text = "".join(rng.choice(alphabet) for _ in range(n))
    pattern = "".join(rng.choice(alphabet) for _ in range(8))
    # Guarantee a few genuine occurrences so matching work is not trivial.
    text_chars = list(text)
    for _ in range(max(1, n // 2000)):
        at = rng.randrange(0, n - len(pattern))
        text_chars[at : at + len(pattern)] = list(pattern)
    return {"text": "".join(text_chars), "pattern": pattern}


def _string_reference(instance: dict[str, Any]) -> list[int]:
    text, pattern = instance["text"], instance["pattern"]
    out, start = [], text.find(pattern)
    while start != -1:
        out.append(start)
        start = text.find(pattern, start + 1)
    return out


def _generic_instance(size: int, seed: int) -> dict[str, Any]:
    rng = random.Random(seed)
    n = max(16, size)
    return {"data": [rng.randint(-10_000, 10_000) for _ in range(n)]}


def _generic_reference(instance: dict[str, Any]) -> int:
    """Maximum forward difference — a small optimisation-over-a-sequence task."""
    data = instance["data"]
    best, lowest = 0, data[0] if data else 0
    for value in data[1:]:
        best = max(best, value - lowest)
        lowest = min(lowest, value)
    return best


# ---------------------------------------------------------------------------
# Domain registry
# ---------------------------------------------------------------------------


class Domain:
    def __init__(
        self,
        key: str,
        label: str,
        summary: str,
        instance_fn: Callable[[int, int], dict[str, Any]],
        reference_fn: Callable[[dict[str, Any]], Any],
        signature: str,
        keywords: tuple[str, ...],
        default_sizes: tuple[int, ...],
    ) -> None:
        self.key = key
        self.label = label
        self.summary = summary
        self.instance_fn = instance_fn
        self.reference_fn = reference_fn
        self.signature = signature
        self.keywords = keywords
        self.default_sizes = default_sizes


DOMAINS: dict[str, Domain] = {
    "graph": Domain(
        key="graph",
        label="Graph shortest path",
        summary="Sparse weighted undirected graphs, single source to single target.",
        instance_fn=_graph_instance,
        reference_fn=_graph_reference,
        signature=(
            "solve(instance) -> int\n"
            "instance = {'n': int, 'adj': list[list[tuple[int,int]]], "
            "'source': int, 'target': int}\n"
            "adj[u] holds (neighbour, weight) pairs. Return the shortest distance, "
            "or -1 if unreachable."
        ),
        keywords=(
            "graph", "shortest", "path", "traversal", "dijkstra", "bfs", "dfs",
            "network", "route", "node", "edge", "spanning", "astar", "a*",
        ),
        default_sizes=(400, 1600, 6400, 25600),
    ),
    "sorting": Domain(
        key="sorting",
        label="Sorting",
        summary="Partially ordered integer sequences with pre-existing runs.",
        instance_fn=_sorting_instance,
        reference_fn=_sorting_reference,
        signature=(
            "solve(instance) -> list[int]\n"
            "instance = {'data': list[int]}\n"
            "Return the ascending sorted list. Do not mutate the input in place."
        ),
        keywords=("sort", "sorting", "order", "merge", "quick", "heap", "radix", "permutation"),
        default_sizes=(500, 2000, 8000, 32000),
    ),
    "string": Domain(
        key="string",
        label="String matching",
        summary="Locating every occurrence of a pattern in a large text.",
        instance_fn=_string_instance,
        reference_fn=_string_reference,
        signature=(
            "solve(instance) -> list[int]\n"
            "instance = {'text': str, 'pattern': str}\n"
            "Return every start index where pattern occurs, ascending."
        ),
        keywords=(
            "string", "text", "pattern", "substring", "match", "kmp",
            "boyer", "suffix", "trie", "regex",
        ),
        default_sizes=(2000, 8000, 32000, 128000),
    ),
    "generic": Domain(
        key="generic",
        label="Sequence optimisation",
        summary="Best forward improvement over a numeric sequence.",
        instance_fn=_generic_instance,
        reference_fn=_generic_reference,
        signature=(
            "solve(instance) -> int\n"
            "instance = {'data': list[int]}\n"
            "Return max(data[j] - data[i]) over all j > i, or 0 if never positive."
        ),
        keywords=("array", "sequence", "subarray", "dynamic", "window", "optimisation"),
        # Kept modest: the classical baseline here is quadratic on purpose.
        default_sizes=(300, 600, 1200, 2400),
    ),
}


def detect_domain(problem: str) -> str:
    """Pick the benchmark domain a natural-language problem statement lands in."""
    text = (problem or "").lower()
    scores: dict[str, int] = {}
    for key, domain in DOMAINS.items():
        if key == "generic":
            continue
        scores[key] = sum(1 for kw in domain.keywords if kw in text)
    best = max(scores, key=lambda k: scores[k]) if scores else "generic"
    return best if scores.get(best, 0) > 0 else "generic"


def _problem_domain(key: str) -> Optional[Domain]:
    """Build a Domain view of a catalogued problem.

    Imported lazily: the catalogue depends on this module, so a top-level
    import would be circular.
    """
    from ..problems.base import get as get_problem

    problem = get_problem(key)
    if problem is None:
        return None
    return Domain(
        key=problem.key,
        label=problem.label,
        summary=problem.scale_note,
        instance_fn=problem.instance_fn,
        reference_fn=problem.reference_fn,
        signature=problem.signature,
        keywords=problem.tags,
        default_sizes=problem.sizes,
    )


def describe_domain(key: str) -> Domain:
    if key.startswith("lc:"):
        domain = _problem_domain(key)
        if domain is not None:
            return domain
    return DOMAINS.get(key, DOMAINS["generic"])


def make_instance(domain_key: str, size: int, seed: int) -> dict[str, Any]:
    return describe_domain(domain_key).instance_fn(size, seed)


def reference_answer(domain_key: str, instance: dict[str, Any]) -> Any:
    return describe_domain(domain_key).reference_fn(instance)


def answers_match(domain_key: str, answer: Any, expected: Any) -> bool:
    """Some problems accept more than one correct answer."""
    if domain_key.startswith("lc:"):
        from ..problems.base import get as get_problem

        problem = get_problem(domain_key)
        if problem is not None:
            return problem.matches(answer, expected)
    return answer == expected

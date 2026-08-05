"""Classical incumbents.

Every discovery is measured against the textbook algorithm for its domain,
executed in the same process, on the same instance, on the same machine. A
claimed speedup that cannot beat this is not a discovery.
"""

from __future__ import annotations

GRAPH_BASELINE = '''
import heapq


def solve(instance):
    """Textbook Dijkstra with a binary heap."""
    adj = instance["adj"]
    source = instance["source"]
    target = instance["target"]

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
'''

SORTING_BASELINE = '''
def _merge(left, right):
    out = []
    i = j = 0
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            out.append(left[i])
            i += 1
        else:
            out.append(right[j])
            j += 1
    out.extend(left[i:])
    out.extend(right[j:])
    return out


def _msort(values):
    if len(values) <= 1:
        return values
    mid = len(values) // 2
    return _merge(_msort(values[:mid]), _msort(values[mid:]))


def solve(instance):
    """Textbook top-down merge sort."""
    return _msort(list(instance["data"]))
'''

STRING_BASELINE = '''
def solve(instance):
    """Naive character-by-character scan."""
    text = instance["text"]
    pattern = instance["pattern"]
    n, m = len(text), len(pattern)
    out = []
    for i in range(n - m + 1):
        k = 0
        while k < m and text[i + k] == pattern[k]:
            k += 1
        if k == m:
            out.append(i)
    return out
'''

GENERIC_BASELINE = '''
def solve(instance):
    """Exhaustive pairwise comparison."""
    data = instance["data"]
    n = len(data)
    best = 0
    for i in range(n):
        a = data[i]
        for j in range(i + 1, n):
            diff = data[j] - a
            if diff > best:
                best = diff
    return best
'''


BASELINES: dict[str, dict[str, str]] = {
    "graph": {
        "name": "Dijkstra (binary heap)",
        "complexity": "O((V + E) log V)",
        "source": GRAPH_BASELINE,
    },
    "sorting": {
        "name": "Top-down merge sort",
        "complexity": "O(n log n)",
        "source": SORTING_BASELINE,
    },
    "string": {
        "name": "Naive substring scan",
        "complexity": "O(n·m)",
        "source": STRING_BASELINE,
    },
    "generic": {
        "name": "Exhaustive pair search",
        "complexity": "O(n²)",
        "source": GENERIC_BASELINE,
    },
}


def baseline_for(domain_key: str) -> dict[str, str]:
    return BASELINES.get(domain_key, BASELINES["generic"])

"""The curated offline research corpus behind Simulation mode.

An important honesty constraint: every reference below is a real, citable
piece of literature. Simulation mode never invents a paper. What it *does*
fabricate is the reasoning narrative — it is a scripted rehearsal of research,
not a live literature search, and the interface says so.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from . import implementations as impl


@dataclass
class Recipe:
    domain: str
    label: str
    framing: dict[str, Any]
    research: dict[str, Any]
    concepts: list[dict[str, str]]
    edges: list[tuple[str, str, str]]
    hypotheses: list[dict[str, Any]]
    critiques: dict[str, dict[str, Any]]
    complexity: dict[str, dict[str, Any]]
    proof: dict[str, Any]
    ports: dict[str, str]
    mutations: list[dict[str, Any]] = field(default_factory=list)


# ===========================================================================
# GRAPH
# ===========================================================================

GRAPH = Recipe(
    domain="graph",
    label="Graph shortest path",
    framing={
        "restated": (
            "Find the minimum-weight path between a designated source and target in a "
            "sparse, positively weighted undirected graph, faster in practice than a "
            "single-source binary-heap Dijkstra."
        ),
        "objectives": [
            "Reduce the number of settled vertices for point-to-point queries",
            "Preserve exact optimality — no heuristic approximation",
            "Keep the working set within O(V) auxiliary memory",
        ],
        "constraints": [
            "Edge weights are positive integers",
            "The graph is sparse: |E| = O(|V|)",
            "No preprocessing budget — queries must be answered cold",
        ],
        "success_criteria": (
            "A measured wall-clock speedup over textbook Dijkstra on identical seeded "
            "instances, with an exactly matching distance on every trial."
        ),
    },
    research={
        "summary": (
            "Point-to-point shortest path is dominated by one structural fact: a "
            "single-source search settles a ball of radius d(s,t) around the source, "
            "and on a sparse graph that ball grows roughly quadratically in the radius. "
            "Three distinct escape routes appear in the literature. Bidirectional "
            "search (Pohl, 1971) grows two balls of half the radius, which is "
            "asymptotically the same but constant-factor decisive in practice. "
            "Goal-directed search (Hart, Nilsson & Raphael, 1968) reshapes the ball "
            "using a potential function. Priority-structure replacement (Dial, 1969; "
            "Fredman & Tarjan, 1987; Thorup, 1999) attacks the log factor instead of "
            "the vertex count. Only the first two reduce work for point-to-point "
            "queries without preprocessing."
        ),
        "existing": [
            {
                "name": "Dijkstra with binary heap",
                "complexity": "O((V+E) log V)",
                "limitation": "Settles every vertex closer than the target; ignores where the target is.",
            },
            {
                "name": "A* with admissible heuristic",
                "complexity": "O((V+E) log V) worst case",
                "limitation": "Needs coordinates or a landmark preprocessing pass; none available here.",
            },
            {
                "name": "Dial's bucket queue",
                "complexity": "O(E + V·C)",
                "limitation": "Depends on bounded integer weights; degrades as C grows.",
            },
            {
                "name": "Fibonacci-heap Dijkstra",
                "complexity": "O(E + V log V)",
                "limitation": "Theoretically superior, constant factors lose in practice.",
            },
            {
                "name": "Contraction hierarchies",
                "complexity": "near-constant query",
                "limitation": "Requires a heavy preprocessing phase over a static graph.",
            },
        ],
        "references": [
            {
                "title": "A Note on Two Problems in Connexion with Graphs",
                "authors": "E. W. Dijkstra",
                "year": "1959",
                "venue": "Numerische Mathematik 1(1)",
                "kind": "paper",
                "note": "The incumbent. Establishes the settled-set invariant everything else must preserve.",
            },
            {
                "title": "A Formal Basis for the Heuristic Determination of Minimum Cost Paths",
                "authors": "P. Hart, N. Nilsson, B. Raphael",
                "year": "1968",
                "venue": "IEEE Transactions on Systems Science and Cybernetics 4(2)",
                "kind": "paper",
                "note": "Admissibility conditions — the reason a heuristic may not be used here without coordinates.",
            },
            {
                "title": "Algorithm 360: Shortest-Path Forest with Topological Ordering",
                "authors": "R. B. Dial",
                "year": "1969",
                "venue": "Communications of the ACM 12(11)",
                "kind": "paper",
                "note": "Bucket queue for bounded integer weights. Directly reusable given our weight range.",
            },
            {
                "title": "Bi-directional Search",
                "authors": "I. Pohl",
                "year": "1971",
                "venue": "Machine Intelligence 6",
                "kind": "paper",
                "note": "Primary source for the two-frontier idea and its termination subtleties.",
            },
            {
                "title": "Fibonacci Heaps and Their Uses in Improved Network Optimization Algorithms",
                "authors": "M. L. Fredman, R. E. Tarjan",
                "year": "1987",
                "venue": "Journal of the ACM 34(3)",
                "kind": "paper",
                "note": "Best known comparison-based bound; a cautionary tale about constant factors.",
            },
            {
                "title": "Undirected Single-Source Shortest Paths with Positive Integer Weights in Linear Time",
                "authors": "M. Thorup",
                "year": "1999",
                "venue": "Journal of the ACM 46(3)",
                "kind": "paper",
                "note": "Shows the log factor is not fundamental for integer weights.",
            },
            {
                "title": "Computing the Shortest Path: A* Search Meets Graph Theory",
                "authors": "A. V. Goldberg, C. Harrelson",
                "year": "2005",
                "venue": "SODA 2005",
                "kind": "paper",
                "note": "Modern treatment of bidirectional termination conditions used in the design below.",
            },
        ],
        "open_questions": [
            "Does frontier balancing by cost beat balancing by queue size on irregular degree distributions?",
            "At what density does the bidirectional advantage collapse back to unidirectional?",
            "Can the meeting-point bound be tightened without a second relaxation pass?",
        ],
    },
    concepts=[
        {"name": "Graph Theory", "kind": "field", "note": "Root discipline."},
        {"name": "Shortest Path", "kind": "problem", "note": "Minimum-weight route between vertices."},
        {"name": "Dijkstra's Algorithm", "kind": "algorithm", "note": "Greedy settle-nearest-first."},
        {"name": "Bidirectional Search", "kind": "technique", "note": "Two frontiers meeting in the middle."},
        {"name": "Priority Queue", "kind": "structure", "note": "Extract-min abstraction."},
        {"name": "Binary Heap", "kind": "structure", "note": "log-time extract-min."},
        {"name": "Bucket Queue", "kind": "structure", "note": "Constant-time ops for bounded weights."},
        {"name": "Admissible Heuristic", "kind": "technique", "note": "Never overestimates remaining cost."},
        {"name": "Sparse Graph", "kind": "property", "note": "|E| linear in |V|."},
        {"name": "Termination Bound", "kind": "proof-obligation", "note": "When it is safe to stop."},
    ],
    edges=[
        ("Graph Theory", "Shortest Path", "contains"),
        ("Shortest Path", "Dijkstra's Algorithm", "solved-by"),
        ("Shortest Path", "Bidirectional Search", "solved-by"),
        ("Dijkstra's Algorithm", "Priority Queue", "requires"),
        ("Priority Queue", "Binary Heap", "implemented-by"),
        ("Priority Queue", "Bucket Queue", "implemented-by"),
        ("Bucket Queue", "Sparse Graph", "assumes"),
        ("Bidirectional Search", "Termination Bound", "requires"),
        ("Bidirectional Search", "Dijkstra's Algorithm", "extends"),
        ("Admissible Heuristic", "Shortest Path", "accelerates"),
    ],
    hypotheses=[
        {
            "key": "bidirectional",
            "name": "Bidirectional Frontier Contraction",
            "idea": (
                "Run two Dijkstra searches simultaneously — forward from the source, "
                "backward from the target — always expanding whichever frontier is "
                "currently smaller. Track the best source-to-target path through any "
                "vertex touched by both searches, and stop as soon as the sum of the "
                "two heap tops can no longer beat it."
            ),
            "motivation": (
                "A single search settles every vertex within distance d(s,t). Two "
                "searches each settle vertices within roughly d/2. On a sparse graph "
                "where the settled set grows super-linearly in radius, halving the "
                "radius twice over is a large constant-factor win."
            ),
            "expected_improvement": "3-10x fewer settled vertices on sparse instances",
            "possible_weakness": (
                "The termination bound is easy to get wrong — stopping when the frontiers "
                "first touch gives a wrong answer."
            ),
            "ingredients": ["Bidirectional Search", "Binary Heap", "Termination Bound"],
            "confidence": 0.82,
            "code": impl.GRAPH_BIDIRECTIONAL,
        },
        {
            "key": "dial",
            "name": "Bounded-Weight Bucket Cascade",
            "idea": (
                "Discard the binary heap entirely. Because edge weights are integers "
                "bounded by C, every newly relaxed distance falls within a window of "
                "C+1 buckets ahead of the current scan position. A circular array of "
                "buckets therefore serves as an exact priority queue with O(1) insert "
                "and amortised O(1) extract-min."
            ),
            "motivation": (
                "The log V factor in Dijkstra is an artefact of comparison-based "
                "priority queues. With bounded integer weights that factor is avoidable, "
                "as Dial showed in 1969."
            ),
            "expected_improvement": "Removes the log V factor; 1.5-3x on integer-weighted graphs",
            "possible_weakness": "Memory and scan cost both scale with C; large weights kill it.",
            "ingredients": ["Bucket Queue", "Dijkstra's Algorithm", "Sparse Graph"],
            "confidence": 0.61,
            "code": impl.GRAPH_DIAL,
        },
        {
            "key": "bfs_hybrid",
            "name": "Hop-Count Frontier Approximation",
            "idea": (
                "Replace the weighted priority queue with a plain FIFO breadth-first "
                "traversal, treating each edge as unit cost, then report the accumulated "
                "weight along the discovered hop-minimal path."
            ),
            "motivation": (
                "A FIFO queue is dramatically cheaper than a heap, and on many road-like "
                "graphs the fewest-hops path is also close to the cheapest."
            ),
            "expected_improvement": "5-20x faster queue operations",
            "possible_weakness": "Hop count is not weight. This may simply be wrong.",
            "ingredients": ["Sparse Graph", "Priority Queue"],
            "confidence": 0.24,
            "code": None,  # never reaches implementation — the Critic kills it
        },
    ],
    critiques={
        "bidirectional": {
            "severity": "moderate",
            "category": "correctness",
            "finding": (
                "The naive stopping rule — halt when a vertex is settled by both searches — "
                "is unsound. The first vertex settled by both need not lie on the optimal "
                "path; the true shortest route can pass through a vertex neither search has "
                "settled yet."
            ),
            "counterexample": (
                "Path s-a-t with weights 1+1=2, plus s-b(3), b-t(3). Both searches settle b "
                "before a if b is explored first, suggesting 6 while the answer is 2."
            ),
            "suggested_fix": (
                "Do not stop on first contact. Maintain mu = best known meeting cost and "
                "terminate only when top(forward) + top(backward) >= mu."
            ),
            "verdict": "revise",
        },
        "dial": {
            "severity": "moderate",
            "category": "scalability",
            "finding": (
                "Bucket count is C+1 where C is the maximum edge weight, and the scan for "
                "the next non-empty bucket is O(C) in the worst case. The approach is "
                "parameterised by a quantity the problem statement does not bound."
            ),
            "counterexample": (
                "Weights drawn from [1, 10^6] produce a million-bucket array traversed "
                "repeatedly between extractions."
            ),
            "suggested_fix": "Restrict the claim to bounded C, or switch to a radix heap.",
            "verdict": "revise",
        },
        "bfs_hybrid": {
            "severity": "fatal",
            "category": "correctness",
            "finding": (
                "Hop count and path weight are different objectives. Breadth-first search "
                "minimises the former and says nothing about the latter, so this does not "
                "solve the stated problem — it solves a different one and reports the answer "
                "as though it were ours."
            ),
            "counterexample": (
                "s-t direct edge of weight 100, versus s-x(1), x-y(1), y-t(1). BFS returns "
                "the one-hop path costing 100; the optimum is 3."
            ),
            "suggested_fix": (
                "None available. Correcting this means reintroducing a priority queue, at "
                "which point the proposal is Dijkstra."
            ),
            "verdict": "reject",
        },
    },
    complexity={
        "bidirectional": {
            "best": "O(√E) — frontiers meet almost immediately on a short path",
            "average": "O((V' + E') log V') where V' is the union of two half-radius balls",
            "worst": "O((V + E) log V) — degenerates to Dijkstra when the target is unreachable",
            "space": "O(V) — two distance maps and two heaps",
            "scalability": (
                "The advantage grows with the radius of the search: the larger d(s,t), the "
                "more a single search over-explores relative to two half-searches."
            ),
            "parallelism": (
                "Naturally parallel — the two frontiers are independent between "
                "synchronisation points on mu."
            ),
            "explanation": (
                "Let the settled set of a search of radius r have size roughly f(r). A "
                "unidirectional search pays f(d). Bidirectional pays 2·f(d/2). Whenever f "
                "is super-linear — which it is on any graph with growing neighbourhoods — "
                "2·f(d/2) < f(d). The asymptotic class is unchanged; the constant is not, "
                "and the constant is what runs."
            ),
            "curve": {"n_log_n": 1.0},
        },
        "dial": {
            "best": "O(E + C)",
            "average": "O(E + V·C / density)",
            "worst": "O(E + V·C)",
            "space": "O(V + C)",
            "scalability": "Linear in V for fixed C; collapses as C grows large.",
            "parallelism": "Bucket-level parallelism is possible but contention-prone.",
            "explanation": (
                "Every relaxation is an O(1) append. The scan pointer advances at most "
                "V·C times in total across the whole run, giving the additive V·C term."
            ),
            "curve": {"linear": 1.0},
        },
    },
    proof={
        "claim": (
            "Bidirectional Dijkstra with the mu-bound termination rule returns exactly "
            "d(s,t), the minimum-weight path cost from source to target."
        ),
        "assumptions": [
            "All edge weights are non-negative.",
            "The graph is undirected, so the reverse search explores the same edge set.",
            "mu is initialised to +infinity and only ever decreased.",
        ],
        "steps": [
            {
                "step": "Soundness of mu",
                "argument": (
                    "mu is only assigned nd + other[v] where nd is a real forward path cost "
                    "to v and other[v] a real backward path cost from v. Their sum is the "
                    "cost of an actual s-to-t walk. Therefore mu >= d(s,t) always, and mu is "
                    "the cost of some genuine path whenever it is finite."
                ),
            },
            {
                "step": "Completeness at termination",
                "argument": (
                    "Suppose the loop halts because top_f + top_b >= mu, yet some path P has "
                    "cost < mu. Split P at the first vertex v not yet settled by the forward "
                    "search. The forward prefix cost is >= top_f since the heap top is the "
                    "minimum unsettled tentative distance; symmetrically the backward suffix "
                    "from the split is >= top_b. So cost(P) >= top_f + top_b >= mu, "
                    "contradicting cost(P) < mu."
                ),
            },
            {
                "step": "Non-negativity dependency",
                "argument": (
                    "Both arguments lean on the heap top being a lower bound on any unsettled "
                    "distance, which is exactly Dijkstra's invariant and holds only for "
                    "non-negative weights. With a negative edge the proof collapses — as it "
                    "does for Dijkstra itself."
                ),
            },
        ],
        "uncertainty": (
            "The argument is a standard, well-trodden one and we consider it sound for the "
            "stated assumptions. It is a hand argument, not machine-checked. The frontier "
            "balancing heuristic is deliberately outside the proof: it changes only the "
            "order of expansion, never the termination predicate, so it cannot affect "
            "correctness — but that independence is asserted here rather than formally shown."
        ),
        "confidence": 0.86,
    },
    ports={
        "cpp": r'''#include <vector>
#include <queue>
#include <limits>
#include <utility>

// Bidirectional Dijkstra with mu-bound termination.
// adj[u] holds (neighbour, weight) pairs.
long long solve(const std::vector<std::vector<std::pair<int,int>>>& adj,
                int s, int t) {
    if (s == t) return 0;
    const long long INF = std::numeric_limits<long long>::max();
    const int n = static_cast<int>(adj.size());

    std::vector<long long> distF(n, INF), distB(n, INF);
    std::vector<char> seenF(n, 0), seenB(n, 0);

    using Node = std::pair<long long,int>;
    std::priority_queue<Node, std::vector<Node>, std::greater<Node>> heapF, heapB;

    distF[s] = 0; heapF.push({0, s});
    distB[t] = 0; heapB.push({0, t});
    long long best = INF;

    while (!heapF.empty() && !heapB.empty()) {
        if (heapF.top().first + heapB.top().first >= best) break;

        bool forward = heapF.size() <= heapB.size();
        auto& heap  = forward ? heapF  : heapB;
        auto& dist  = forward ? distF  : distB;
        auto& seen  = forward ? seenF  : seenB;
        auto& other = forward ? distB  : distF;

        auto [d, u] = heap.top(); heap.pop();
        if (seen[u]) continue;
        seen[u] = 1;

        for (auto [v, w] : adj[u]) {
            long long nd = d + w;
            if (nd < dist[v]) { dist[v] = nd; heap.push({nd, v}); }
            if (other[v] != INF && nd + other[v] < best) best = nd + other[v];
        }
    }
    return best == INF ? -1 : best;
}''',
        "rust": r'''use std::collections::BinaryHeap;
use std::cmp::Reverse;

/// Bidirectional Dijkstra with mu-bound termination.
pub fn solve(adj: &[Vec<(usize, u64)>], s: usize, t: usize) -> i64 {
    if s == t { return 0; }
    let n = adj.len();
    const INF: u64 = u64::MAX;

    let mut dist = [vec![INF; n], vec![INF; n]];
    let mut seen = [vec![false; n], vec![false; n]];
    let mut heaps: [BinaryHeap<Reverse<(u64, usize)>>; 2] =
        [BinaryHeap::new(), BinaryHeap::new()];

    dist[0][s] = 0; heaps[0].push(Reverse((0, s)));
    dist[1][t] = 0; heaps[1].push(Reverse((0, t)));
    let mut best = INF;

    while !heaps[0].is_empty() && !heaps[1].is_empty() {
        let Reverse((top_f, _)) = *heaps[0].peek().unwrap();
        let Reverse((top_b, _)) = *heaps[1].peek().unwrap();
        if top_f.saturating_add(top_b) >= best { break; }

        let side = if heaps[0].len() <= heaps[1].len() { 0 } else { 1 };
        let Reverse((d, u)) = heaps[side].pop().unwrap();
        if seen[side][u] { continue; }
        seen[side][u] = true;

        for &(v, w) in &adj[u] {
            let nd = d + w;
            if nd < dist[side][v] {
                dist[side][v] = nd;
                heaps[side].push(Reverse((nd, v)));
            }
            let ov = dist[1 - side][v];
            if ov != INF && nd + ov < best { best = nd + ov; }
        }
    }
    if best == INF { -1 } else { best as i64 }
}''',
        "java": r'''import java.util.*;

// Bidirectional Dijkstra with mu-bound termination.
public final class BidirectionalShortestPath {

    public static long solve(List<List<int[]>> adj, int s, int t) {
        if (s == t) return 0;
        final int n = adj.size();
        final long INF = Long.MAX_VALUE;

        long[][] dist = new long[2][n];
        boolean[][] seen = new boolean[2][n];
        for (long[] row : dist) Arrays.fill(row, INF);

        @SuppressWarnings("unchecked")
        PriorityQueue<long[]>[] heaps = new PriorityQueue[2];
        for (int i = 0; i < 2; i++)
            heaps[i] = new PriorityQueue<>(Comparator.comparingLong(a -> a[0]));

        dist[0][s] = 0; heaps[0].add(new long[]{0, s});
        dist[1][t] = 0; heaps[1].add(new long[]{0, t});
        long best = INF;

        while (!heaps[0].isEmpty() && !heaps[1].isEmpty()) {
            if (heaps[0].peek()[0] + heaps[1].peek()[0] >= best) break;

            int side = heaps[0].size() <= heaps[1].size() ? 0 : 1;
            long[] top = heaps[side].poll();
            long d = top[0];
            int u = (int) top[1];
            if (seen[side][u]) continue;
            seen[side][u] = true;

            for (int[] edge : adj.get(u)) {
                int v = edge[0], w = edge[1];
                long nd = d + w;
                if (nd < dist[side][v]) {
                    dist[side][v] = nd;
                    heaps[side].add(new long[]{nd, v});
                }
                long ov = dist[1 - side][v];
                if (ov != INF && nd + ov < best) best = nd + ov;
            }
        }
        return best == INF ? -1 : best;
    }
}''',
        "pseudocode": r'''ALGORITHM BidirectionalFrontierContraction(G, s, t)
  if s = t then return 0

  dist_f[s] <- 0 ;  dist_b[t] <- 0
  Q_f <- {(0, s)} ;  Q_b <- {(0, t)}
  mu  <- +INFINITY

  while Q_f is non-empty and Q_b is non-empty do
      if top(Q_f) + top(Q_b) >= mu then
          break                         // neither side can improve on mu

      side <- the queue with fewer entries
      (d, u) <- EXTRACT-MIN(side)
      if u already settled on this side then continue
      mark u settled on this side

      for each (v, w) in adj[u] do
          if d + w < dist_side[v] then
              dist_side[v] <- d + w
              INSERT(side, (d + w, v))
          if v has a distance on the opposite side then
              mu <- min(mu, d + w + dist_other[v])

  return mu if mu < INFINITY else -1''',
    },
    mutations=[
        {
            "key": "balanced",
            "name": "Cost-Balanced Frontiers",
            "mutation": "Alternate towards the cheaper heap top instead of the smaller heap",
            "idea": (
                "Queue size is a poor proxy for how far a frontier has actually reached. "
                "Balancing on the heap top's cost keeps the two searches at equal radius, "
                "so they meet nearer the true midpoint."
            ),
            "expected_improvement": "Fewer settled vertices on graphs with uneven degree",
            "code": impl.GRAPH_BIDIRECTIONAL_BALANCED,
        },
        {
            "key": "array",
            "name": "Dense Array Substrate",
            "mutation": "Replace distance dictionaries with flat lists and a bytearray of settled flags",
            "idea": (
                "Vertex identifiers are already a dense integer range, so hashing them "
                "buys nothing. Array indexing removes a hash from the innermost "
                "relaxation loop."
            ),
            "expected_improvement": "Constant-factor gain on the hottest loop",
            "code": impl.GRAPH_BIDIRECTIONAL_ARRAY,
        },
        {
            "key": "local",
            "name": "Interpreter Overhead Elision",
            "mutation": "Hoist heap operations into locals and inline the meeting check",
            "idea": (
                "Attribute lookups inside the relaxation loop are paid once per edge. "
                "Binding them to locals converts repeated global lookups into fast "
                "local loads."
            ),
            "expected_improvement": "Small but free constant-factor gain",
            "code": impl.GRAPH_BIDIRECTIONAL_LOCAL,
        },
    ],
)


# ===========================================================================
# SORTING
# ===========================================================================

SORTING = Recipe(
    domain="sorting",
    label="Sorting",
    framing={
        "restated": (
            "Sort integer sequences that arrive partially ordered, beating a textbook "
            "top-down merge sort in measured wall-clock time while remaining a correct, "
            "general comparison sort."
        ),
        "objectives": [
            "Exploit order already present in the input",
            "Remain O(n log n) in the worst case",
            "Stay stable and comparison-based — no key assumptions",
        ],
        "constraints": [
            "Arbitrary comparable elements; no bounded key range may be assumed",
            "Input must not be mutated in place",
        ],
        "success_criteria": "Measured speedup on partially ordered data with exactly matching output.",
    },
    research={
        "summary": (
            "Classical merge sort treats every input as maximally disordered, recursing to "
            "singletons regardless of what structure is already present. The adaptive "
            "sorting literature — surveyed by Knuth and made practical by McIlroy's "
            "optimistic sorting and Peters' Timsort — starts from the opposite premise: "
            "real sequences contain long ordered runs, and a sort that detects them can "
            "approach linear time on nearly-sorted input while preserving the O(n log n) "
            "worst case. The measure of interest is not n alone but the number of existing "
            "runs, r; good adaptive sorts run in O(n log r)."
        ),
        "existing": [
            {
                "name": "Top-down merge sort",
                "complexity": "O(n log n)",
                "limitation": "Recurses to singletons even on already-sorted input.",
            },
            {
                "name": "Quicksort (median-of-three)",
                "complexity": "O(n log n) average",
                "limitation": "Unstable, quadratic worst case, no adaptivity.",
            },
            {
                "name": "Heapsort",
                "complexity": "O(n log n)",
                "limitation": "Poor cache locality, unstable, never adaptive.",
            },
            {
                "name": "Timsort",
                "complexity": "O(n log r)",
                "limitation": "Substantially more intricate; galloping and merge-invariant bookkeeping.",
            },
        ],
        "references": [
            {
                "title": "The Art of Computer Programming, Vol. 3: Sorting and Searching",
                "authors": "D. E. Knuth",
                "year": "1973",
                "venue": "Addison-Wesley",
                "kind": "textbook",
                "note": "Natural merge sort and run detection are treated in the merge sort chapter.",
            },
            {
                "title": "Optimistic Sorting and Information Theoretic Complexity",
                "authors": "P. McIlroy",
                "year": "1993",
                "venue": "SODA 1993",
                "kind": "paper",
                "note": "The O(n log r) adaptive bound this design is aiming at.",
            },
            {
                "title": "Timsort description (listsort.txt)",
                "authors": "T. Peters",
                "year": "2002",
                "venue": "CPython source distribution",
                "kind": "documentation",
                "note": "Practical run detection, minimum run length and galloping mode.",
            },
            {
                "title": "Merge Strategies: from Merge Sort to TimSort",
                "authors": "N. Auger, C. Nicaud, C. Pivoteau",
                "year": "2015",
                "venue": "HAL preprint hal-01212839",
                "kind": "paper",
                "note": "Formal analysis of run-merge orderings and their cost.",
            },
            {
                "title": "Implementing Quicksort Programs",
                "authors": "R. Sedgewick",
                "year": "1978",
                "venue": "Communications of the ACM 21(10)",
                "kind": "paper",
                "note": "Source of the small-block insertion-sort cutoff idea.",
            },
        ],
        "open_questions": [
            "What minimum run length best balances insertion cost against merge depth here?",
            "Does galloping pay for itself at these input sizes, or only on longer runs?",
        ],
    },
    concepts=[
        {"name": "Sorting", "kind": "problem", "note": "Total ordering of a sequence."},
        {"name": "Merge Sort", "kind": "algorithm", "note": "Divide, sort halves, merge."},
        {"name": "Natural Runs", "kind": "property", "note": "Maximal ordered stretches already present."},
        {"name": "Adaptivity", "kind": "property", "note": "Cost falls with pre-existing order."},
        {"name": "Stability", "kind": "property", "note": "Equal elements keep their relative order."},
        {"name": "Insertion Sort", "kind": "algorithm", "note": "Optimal for very short blocks."},
        {"name": "Galloping", "kind": "technique", "note": "Binary search ahead when one run dominates."},
        {"name": "Timsort", "kind": "algorithm", "note": "Production adaptive merge sort."},
        {"name": "Comparison Lower Bound", "kind": "theory", "note": "Omega(n log n) in general."},
    ],
    edges=[
        ("Sorting", "Merge Sort", "solved-by"),
        ("Sorting", "Comparison Lower Bound", "bounded-by"),
        ("Merge Sort", "Natural Runs", "can-exploit"),
        ("Natural Runs", "Adaptivity", "enables"),
        ("Merge Sort", "Stability", "preserves"),
        ("Merge Sort", "Insertion Sort", "hybridises-with"),
        ("Timsort", "Natural Runs", "detects"),
        ("Timsort", "Galloping", "uses"),
        ("Galloping", "Adaptivity", "improves"),
    ],
    hypotheses=[
        {
            "key": "natural",
            "name": "Natural Run-Adaptive Merge",
            "idea": (
                "Scan once to decompose the input into maximal ascending runs, reversing "
                "descending stretches as they are found, then merge the resulting runs "
                "pairwise. Input that is already ordered yields a single run and the sort "
                "reduces to a single linear scan."
            ),
            "motivation": (
                "Merge sort's recursion is doing work to discover order that a single pass "
                "could simply observe. If the data contains r runs, only log r merge passes "
                "are needed instead of log n."
            ),
            "expected_improvement": "2-4x on partially ordered data; linear on sorted input",
            "possible_weakness": "Adversarial zig-zag input produces n/2 runs and no benefit.",
            "ingredients": ["Natural Runs", "Merge Sort", "Adaptivity"],
            "confidence": 0.79,
            "code": impl.SORT_NATURAL_MERGE,
        },
        {
            "key": "hybrid",
            "name": "Binary-Insertion Block Hybrid",
            "idea": (
                "Sort fixed 32-element blocks with binary insertion sort, then merge blocks "
                "bottom-up in doubling widths. The recursion disappears entirely."
            ),
            "motivation": (
                "Recursive call overhead dominates on short segments; Sedgewick's cutoff "
                "result says a linear-time method wins below a threshold."
            ),
            "expected_improvement": "1.3-2x from removed recursion overhead",
            "possible_weakness": "Fixed block size ignores whatever order the input already has.",
            "ingredients": ["Insertion Sort", "Merge Sort"],
            "confidence": 0.55,
            "code": impl.SORT_INSERTION_HYBRID,
        },
        {
            "key": "counting",
            "name": "Direct Address Counting Pass",
            "idea": (
                "Skip comparisons altogether: allocate a tally array indexed by value, "
                "count occurrences in one pass, then emit values in index order."
            ),
            "motivation": "Linear time beats n log n whenever the key range permits it.",
            "expected_improvement": "O(n + k) — asymptotically better than any comparison sort",
            "possible_weakness": "Requires bounded, hashable-to-dense integer keys.",
            "ingredients": ["Sorting", "Comparison Lower Bound"],
            "confidence": 0.30,
            "code": None,  # rejected in debate
        },
    ],
    critiques={
        "natural": {
            "severity": "moderate",
            "category": "worst case",
            "finding": (
                "Run detection is pure overhead when no runs exist. A strictly alternating "
                "sequence produces n/2 runs of length two, so the scan cost is paid for "
                "nothing and the merge tree is as deep as plain merge sort's."
            ),
            "counterexample": "[1, 0, 3, 2, 5, 4, ...] — every run has length exactly 2.",
            "suggested_fix": (
                "Enforce a minimum run length, extending short runs by insertion so the "
                "merge tree depth stays bounded regardless of input shape."
            ),
            "verdict": "revise",
        },
        "hybrid": {
            "severity": "minor",
            "category": "adaptivity",
            "finding": (
                "Fixed-width blocks destroy the very structure that makes real input cheap "
                "to sort: a run spanning a block boundary is split and then merged back "
                "together. The design cannot beat linear time on sorted input."
            ),
            "counterexample": "A fully sorted array still pays every merge pass.",
            "suggested_fix": "Detect run boundaries first and use blocks only to top up short runs.",
            "verdict": "revise",
        },
        "counting": {
            "severity": "fatal",
            "category": "assumptions",
            "finding": (
                "This is not a general sorting algorithm. It presumes keys are small "
                "non-negative integers with a dense range, an assumption the problem "
                "statement explicitly refuses. On sparse or negative keys the tally array "
                "is either enormous or invalid."
            ),
            "counterexample": (
                "Two elements, values -10^9 and 10^9: the tally array would need 2·10^9 slots "
                "to sort two numbers."
            ),
            "suggested_fix": (
                "None within the stated constraints. Restricting the input to bounded keys "
                "changes the problem rather than solving it."
            ),
            "verdict": "reject",
        },
    },
    complexity={
        "natural": {
            "best": "O(n) — a single existing run, one scan and no merges",
            "average": "O(n log r) where r is the number of natural runs",
            "worst": "O(n log n) — reached when r approaches n/2",
            "space": "O(n) auxiliary for the merge buffers",
            "scalability": (
                "Cost is governed by disorder rather than size, so the advantage widens on "
                "the large, mostly-ordered inputs typical of real workloads."
            ),
            "parallelism": "Runs are independent; pairwise merges parallelise cleanly.",
            "explanation": (
                "Detection is one linear scan. Each merge pass halves the number of runs and "
                "touches every element once, so the total is n per pass over ceil(log2 r) "
                "passes. Substituting r = n recovers the classical O(n log n)."
            ),
            "curve": {"n_log_n": 1.0},
        },
        "hybrid": {
            "best": "O(n log n)",
            "average": "O(n log n)",
            "worst": "O(n log n)",
            "space": "O(n)",
            "scalability": "Uniform; no sensitivity to input order in either direction.",
            "parallelism": "Block sorts are embarrassingly parallel.",
            "explanation": (
                "n/32 blocks each cost O(32 log 32) to insertion sort, which is O(n) overall, "
                "followed by log(n/32) bottom-up merge passes of O(n) each."
            ),
            "curve": {"n_log_n": 1.0},
        },
    },
    proof={
        "claim": (
            "Natural run-adaptive merge sort returns a correctly ordered permutation of its "
            "input, and is stable."
        ),
        "assumptions": [
            "The comparison operator is a total order (transitive, antisymmetric, total).",
            "The input list is not mutated by the caller during the sort.",
        ],
        "steps": [
            {
                "step": "Run decomposition is a partition",
                "argument": (
                    "The scan pointer advances monotonically from 0 to n and every element is "
                    "appended to exactly one run. Concatenating the runs therefore yields a "
                    "permutation of the input with no element lost or duplicated."
                ),
            },
            {
                "step": "Each run is ascending",
                "argument": (
                    "An ascending run is extended only while data[i] >= data[i-1]. A descending "
                    "run is extended only while data[i] < data[i-1] and is then reversed, which "
                    "maps a strictly decreasing sequence to a strictly increasing one."
                ),
            },
            {
                "step": "Merge preserves order and stability",
                "argument": (
                    "The merge emits from the left run when left[i] <= right[j]. By induction "
                    "the output is ascending, and because ties resolve in favour of the left "
                    "run — which held the earlier elements — equal elements retain their "
                    "original relative order."
                ),
            },
            {
                "step": "Termination",
                "argument": (
                    "Each pass replaces the run list with one of ceil(len/2) entries. The count "
                    "strictly decreases while above one, so the loop terminates with exactly "
                    "one fully merged run."
                ),
            },
        ],
        "uncertainty": (
            "Stability holds for the base design as argued. It is worth flagging that the "
            "descending-run reversal is only stable because runs are detected with a strict "
            "'<' — using '<=' there would reverse the order of equal elements and silently "
            "break the property."
        ),
        "confidence": 0.9,
    },
    ports={
        "cpp": r'''#include <vector>
#include <algorithm>

// Natural run-adaptive merge sort.
std::vector<int> solve(const std::vector<int>& input) {
    const size_t n = input.size();
    if (n < 2) return input;

    std::vector<std::vector<int>> runs;
    size_t i = 0;
    while (i < n) {
        size_t start = i++;
        if (i < n && input[i] < input[i - 1]) {
            while (i < n && input[i] < input[i - 1]) ++i;
            std::vector<int> run(input.begin() + start, input.begin() + i);
            std::reverse(run.begin(), run.end());
            runs.push_back(std::move(run));
        } else {
            while (i < n && input[i] >= input[i - 1]) ++i;
            runs.emplace_back(input.begin() + start, input.begin() + i);
        }
    }

    while (runs.size() > 1) {
        std::vector<std::vector<int>> next;
        for (size_t k = 0; k + 1 < runs.size(); k += 2) {
            std::vector<int> merged;
            merged.reserve(runs[k].size() + runs[k + 1].size());
            std::merge(runs[k].begin(), runs[k].end(),
                       runs[k + 1].begin(), runs[k + 1].end(),
                       std::back_inserter(merged));
            next.push_back(std::move(merged));
        }
        if (runs.size() % 2) next.push_back(std::move(runs.back()));
        runs = std::move(next);
    }
    return runs[0];
}''',
        "rust": r'''/// Natural run-adaptive merge sort.
pub fn solve(input: &[i64]) -> Vec<i64> {
    let n = input.len();
    if n < 2 { return input.to_vec(); }

    let mut runs: Vec<Vec<i64>> = Vec::new();
    let mut i = 0usize;
    while i < n {
        let start = i;
        i += 1;
        if i < n && input[i] < input[i - 1] {
            while i < n && input[i] < input[i - 1] { i += 1; }
            let mut run = input[start..i].to_vec();
            run.reverse();
            runs.push(run);
        } else {
            while i < n && input[i] >= input[i - 1] { i += 1; }
            runs.push(input[start..i].to_vec());
        }
    }

    fn merge(left: &[i64], right: &[i64]) -> Vec<i64> {
        let mut out = Vec::with_capacity(left.len() + right.len());
        let (mut i, mut j) = (0, 0);
        while i < left.len() && j < right.len() {
            if left[i] <= right[j] { out.push(left[i]); i += 1; }
            else { out.push(right[j]); j += 1; }
        }
        out.extend_from_slice(&left[i..]);
        out.extend_from_slice(&right[j..]);
        out
    }

    while runs.len() > 1 {
        let mut next = Vec::with_capacity(runs.len() / 2 + 1);
        let mut k = 0;
        while k + 1 < runs.len() {
            next.push(merge(&runs[k], &runs[k + 1]));
            k += 2;
        }
        if runs.len() % 2 == 1 { next.push(runs.pop().unwrap()); }
        runs = next;
    }
    runs.remove(0)
}''',
        "java": r'''import java.util.*;

// Natural run-adaptive merge sort.
public final class NaturalMergeSort {

    public static int[] solve(int[] input) {
        int n = input.length;
        if (n < 2) return input.clone();

        List<int[]> runs = new ArrayList<>();
        int i = 0;
        while (i < n) {
            int start = i++;
            if (i < n && input[i] < input[i - 1]) {
                while (i < n && input[i] < input[i - 1]) i++;
                int[] run = Arrays.copyOfRange(input, start, i);
                for (int a = 0, b = run.length - 1; a < b; a++, b--) {
                    int tmp = run[a]; run[a] = run[b]; run[b] = tmp;
                }
                runs.add(run);
            } else {
                while (i < n && input[i] >= input[i - 1]) i++;
                runs.add(Arrays.copyOfRange(input, start, i));
            }
        }

        while (runs.size() > 1) {
            List<int[]> next = new ArrayList<>();
            for (int k = 0; k + 1 < runs.size(); k += 2)
                next.add(merge(runs.get(k), runs.get(k + 1)));
            if (runs.size() % 2 == 1) next.add(runs.get(runs.size() - 1));
            runs = next;
        }
        return runs.get(0);
    }

    private static int[] merge(int[] left, int[] right) {
        int[] out = new int[left.length + right.length];
        int i = 0, j = 0, k = 0;
        while (i < left.length && j < right.length)
            out[k++] = (left[i] <= right[j]) ? left[i++] : right[j++];
        while (i < left.length) out[k++] = left[i++];
        while (j < right.length) out[k++] = right[j++];
        return out;
    }
}''',
        "pseudocode": r'''ALGORITHM NaturalRunAdaptiveMerge(A)
  n <- length(A)
  if n < 2 then return A

  // Phase 1 — observe the order that is already there
  runs <- empty list
  i <- 0
  while i < n do
      start <- i ;  i <- i + 1
      if i < n and A[i] < A[i-1] then
          while i < n and A[i] < A[i-1] do i <- i + 1
          append REVERSE(A[start..i]) to runs
      else
          while i < n and A[i] >= A[i-1] do i <- i + 1
          append A[start..i] to runs

  // Phase 2 — merge pairwise until one run remains
  while |runs| > 1 do
      next <- empty list
      for k <- 0 to |runs| - 2 step 2 do
          append MERGE(runs[k], runs[k+1]) to next
      if |runs| is odd then append last(runs) to next
      runs <- next

  return runs[0]''',
    },
    mutations=[
        {
            "key": "gallop",
            "name": "Galloping Merge",
            "mutation": "Binary-search ahead when one run wins repeatedly, then bulk-copy",
            "idea": (
                "When one run keeps supplying the next element, comparing one at a time "
                "wastes the information. Binary search for the whole block that belongs "
                "next and copy it as a slice."
            ),
            "expected_improvement": "Large gains where runs are long and disjoint",
            "code": impl.SORT_NATURAL_GALLOP,
        },
        {
            "key": "minrun",
            "name": "Minimum Run Length",
            "mutation": "Extend short natural runs by insertion before merging",
            "idea": (
                "Directly answers the Critic's zig-zag counterexample: enforcing a floor on "
                "run length bounds the merge tree depth regardless of input shape."
            ),
            "expected_improvement": "Removes the adversarial worst case; small cost elsewhere",
            "code": impl.SORT_NATURAL_MINRUN,
        },
    ],
)


# ===========================================================================
# STRING
# ===========================================================================

STRING = Recipe(
    domain="string",
    label="String matching",
    framing={
        "restated": (
            "Report every start index at which a short pattern occurs in a long text, "
            "faster than a naive character-by-character scan."
        ),
        "objectives": [
            "Skip text positions rather than examining every one",
            "Report all occurrences, including overlapping ones",
            "Keep preprocessing proportional to the pattern, not the text",
        ],
        "constraints": [
            "Pattern is short relative to the text",
            "Alphabet is small but must not be assumed fixed",
        ],
        "success_criteria": "Exact match with the reference occurrence list, measurably faster.",
    },
    research={
        "summary": (
            "The naive scan costs O(n·m) because a mismatch discards everything learned "
            "about the text. Two families of fixes exist. Prefix-function methods (Knuth, "
            "Morris & Pratt, 1977) never re-examine a text character, guaranteeing O(n+m) "
            "worst case. Suffix-comparison methods (Boyer & Moore, 1977; simplified by "
            "Horspool, 1980) compare right to left and skip whole windows, which is worse "
            "in theory but sublinear in practice — the expected number of characters "
            "examined falls as the alphabet grows. Hashing (Karp & Rabin, 1987) offers a "
            "third route, trading exactness for a probabilistic filter."
        ),
        "existing": [
            {
                "name": "Naive scan",
                "complexity": "O(n·m)",
                "limitation": "Re-examines text characters after every mismatch.",
            },
            {
                "name": "Knuth-Morris-Pratt",
                "complexity": "O(n + m)",
                "limitation": "Never skips text; examines every character exactly once.",
            },
            {
                "name": "Boyer-Moore",
                "complexity": "O(n/m) best, O(n·m) worst",
                "limitation": "Two shift tables and fiddly good-suffix construction.",
            },
            {
                "name": "Rabin-Karp",
                "complexity": "O(n + m) expected",
                "limitation": "Hash collisions force verification; modular arithmetic per character.",
            },
        ],
        "references": [
            {
                "title": "Fast Pattern Matching in Strings",
                "authors": "D. E. Knuth, J. H. Morris, V. R. Pratt",
                "year": "1977",
                "venue": "SIAM Journal on Computing 6(2)",
                "kind": "paper",
                "note": "Linear-time guarantee via the prefix function.",
            },
            {
                "title": "A Fast String Searching Algorithm",
                "authors": "R. S. Boyer, J. S. Moore",
                "year": "1977",
                "venue": "Communications of the ACM 20(10)",
                "kind": "paper",
                "note": "Right-to-left comparison and the bad-character/good-suffix shifts.",
            },
            {
                "title": "Practical Fast Searching in Strings",
                "authors": "R. N. Horspool",
                "year": "1980",
                "venue": "Software: Practice and Experience 10(6)",
                "kind": "paper",
                "note": "Shows the bad-character table alone captures most of the benefit.",
            },
            {
                "title": "Efficient Randomized Pattern-Matching Algorithms",
                "authors": "R. M. Karp, M. O. Rabin",
                "year": "1987",
                "venue": "IBM Journal of Research and Development 31(2)",
                "kind": "paper",
                "note": "Rolling hash as a constant-time window filter.",
            },
            {
                "title": "On-line Construction of Suffix Trees",
                "authors": "E. Ukkonen",
                "year": "1995",
                "venue": "Algorithmica 14(3)",
                "kind": "paper",
                "note": "Index-side alternative; only worth it for repeated queries.",
            },
        ],
        "open_questions": [
            "Does delegating the candidate scan to the runtime's own search primitive beat an explicit skip loop?",
            "At what alphabet size does the bad-character table stop paying for itself?",
        ],
    },
    concepts=[
        {"name": "String Matching", "kind": "problem", "note": "Locate pattern occurrences in text."},
        {"name": "Naive Scan", "kind": "algorithm", "note": "Compare at every offset."},
        {"name": "Prefix Function", "kind": "technique", "note": "Longest border of each prefix."},
        {"name": "Bad Character Rule", "kind": "technique", "note": "Shift by mismatch position."},
        {"name": "Boyer-Moore", "kind": "algorithm", "note": "Right-to-left window comparison."},
        {"name": "Horspool", "kind": "algorithm", "note": "Boyer-Moore with one table."},
        {"name": "Rolling Hash", "kind": "technique", "note": "Constant-time window fingerprint."},
        {"name": "Sublinear Search", "kind": "property", "note": "Fewer comparisons than text length."},
        {"name": "Suffix Automaton", "kind": "structure", "note": "Index built over the text."},
    ],
    edges=[
        ("String Matching", "Naive Scan", "solved-by"),
        ("String Matching", "Boyer-Moore", "solved-by"),
        ("Boyer-Moore", "Bad Character Rule", "uses"),
        ("Horspool", "Boyer-Moore", "simplifies"),
        ("Horspool", "Bad Character Rule", "uses"),
        ("Bad Character Rule", "Sublinear Search", "enables"),
        ("String Matching", "Prefix Function", "solved-by"),
        ("Rolling Hash", "String Matching", "filters"),
        ("Suffix Automaton", "String Matching", "indexes"),
    ],
    hypotheses=[
        {
            "key": "horspool",
            "name": "Right-to-Left Skip Search",
            "idea": (
                "Align the pattern, compare from its last character backwards, and on a "
                "mismatch consult a table keyed by the text character at the window's end "
                "to decide how far the window may jump. Most text positions are never "
                "looked at."
            ),
            "motivation": (
                "A mismatch at the end of the window carries far more information than one "
                "at the start: it can rule out up to m alignments at once, where a "
                "left-to-right scan rules out exactly one."
            ),
            "expected_improvement": "3-6x fewer character comparisons on a small alphabet",
            "possible_weakness": "Degenerates to O(n·m) on highly repetitive text.",
            "ingredients": ["Bad Character Rule", "Horspool", "Sublinear Search"],
            "confidence": 0.84,
            "code": impl.STRING_HORSPOOL,
        },
        {
            "key": "rabin",
            "name": "Rolling Fingerprint Filter",
            "idea": (
                "Hash the pattern once, then slide a rolling hash across the text, updating "
                "in constant time per position and verifying only where fingerprints agree."
            ),
            "motivation": "Turns m-character comparison into a single integer comparison per position.",
            "expected_improvement": "Near-linear with a very small constant",
            "possible_weakness": "Every position still pays modular arithmetic; nothing is ever skipped.",
            "ingredients": ["Rolling Hash", "String Matching"],
            "confidence": 0.58,
            "code": impl.STRING_RABIN_KARP,
        },
        {
            "key": "automaton",
            "name": "Full Suffix Automaton Index",
            "idea": (
                "Build a suffix automaton over the entire text, then answer the query by "
                "walking the pattern through it."
            ),
            "motivation": "Query time becomes proportional to the pattern alone, independent of text length.",
            "expected_improvement": "O(m) queries after construction",
            "possible_weakness": "Construction is O(n) time and memory — for a single query.",
            "ingredients": ["Suffix Automaton", "String Matching"],
            "confidence": 0.27,
            "code": None,  # rejected in debate
        },
    ],
    critiques={
        "horspool": {
            "severity": "moderate",
            "category": "worst case",
            "finding": (
                "The bad-character shift can be as small as one. On repetitive text over a "
                "tiny alphabet the window advances a single position while still paying a "
                "full backward comparison, restoring the naive O(n·m) cost."
            ),
            "counterexample": "text = 'aaaa...a', pattern = 'aaaab' — every window compares m characters and shifts by 1.",
            "suggested_fix": (
                "Accept the worst case as a documented limitation, or add a good-suffix rule. "
                "For the stated random-text regime the expected shift is close to m."
            ),
            "verdict": "revise",
        },
        "rabin": {
            "severity": "moderate",
            "category": "efficiency",
            "finding": (
                "This never skips. Every one of the n-m+1 positions costs a multiply, a "
                "subtract and a modulo — cheap per position, but paid at every position, "
                "whereas the skip-search family examines only a fraction of them."
            ),
            "counterexample": "On a random 128k text the rolling hash performs ~128k modular updates; Horspool touches ~30k characters.",
            "suggested_fix": "Reserve for multi-pattern search, where one pass amortises across many patterns.",
            "verdict": "revise",
        },
        "automaton": {
            "severity": "fatal",
            "category": "cost model",
            "finding": (
                "The proposal optimises the wrong quantity. Building the index is Omega(n) "
                "time and memory, and we are asked to answer one query over one text — so "
                "the construction alone costs more than the entire naive scan it replaces."
            ),
            "counterexample": "One query over a 128k text: automaton construction visits every character before matching begins.",
            "suggested_fix": (
                "Only viable if the same text is queried many times, which is a different "
                "problem statement."
            ),
            "verdict": "reject",
        },
    },
    complexity={
        "horspool": {
            "best": "O(n/m) — every window rejected on its last character with a full shift",
            "average": "O(n) with a constant well below 1 on random text",
            "worst": "O(n·m) — repetitive text forcing unit shifts",
            "space": "O(sigma) for the shift table, independent of text length",
            "scalability": "Scales linearly in n; the skip fraction improves as the alphabet grows.",
            "parallelism": "Text partitions into overlapping chunks of m-1; near-perfect parallel speedup.",
            "explanation": (
                "Expected shift on random text over alphabet sigma is close to min(m, sigma), "
                "so the number of windows examined is roughly n/min(m, sigma), each costing "
                "O(1) amortised in the common case where the last character mismatches."
            ),
            "curve": {"linear": 1.0},
        },
        "rabin": {
            "best": "O(n + m)",
            "average": "O(n + m) expected",
            "worst": "O(n·m) under adversarial hash collisions",
            "space": "O(1)",
            "scalability": "Strictly linear; no sensitivity to alphabet size.",
            "parallelism": "Chunkable with recomputed window hashes at boundaries.",
            "explanation": (
                "One hash update per position, plus verification only on agreement. With a "
                "prime modulus the collision probability per position is about 1/q."
            ),
            "curve": {"linear": 1.0},
        },
    },
    proof={
        "claim": "Horspool search reports exactly the set of indices at which the pattern occurs.",
        "assumptions": [
            "The pattern is non-empty and no longer than the text.",
            "Character equality is well defined and consistent.",
        ],
        "steps": [
            {
                "step": "No false positives",
                "argument": (
                    "An index is reported only after the backward loop has confirmed "
                    "text[i+k] == pattern[k] for every k from m-1 down to 0, which is the "
                    "definition of an occurrence at i."
                ),
            },
            {
                "step": "No false negatives — shift safety",
                "argument": (
                    "Let c = text[i+m-1] be the window's last character. The table stores "
                    "shift[c] = m-1-k for the largest k < m-1 with pattern[k] == c, and m if c "
                    "does not occur in pattern[0..m-2]. Any alignment skipped by that shift "
                    "would place a character other than c at the position holding c, so no "
                    "skipped alignment could have matched."
                ),
            },
            {
                "step": "Overlapping occurrences",
                "argument": (
                    "After a reported match the window advances by exactly one rather than by "
                    "the table shift, so occurrences that overlap a previous match are still "
                    "examined."
                ),
            },
            {
                "step": "Termination",
                "argument": (
                    "Every iteration advances i by at least one — shift values are at least "
                    "one by construction — and the loop is bounded by i <= n-m."
                ),
            },
        ],
        "uncertainty": (
            "Correctness is solid. The performance claim is the softer one: the sublinear "
            "behaviour is an expectation over random text, not a guarantee, and the "
            "Critic's repetitive-text counterexample stands unrefuted."
        ),
        "confidence": 0.88,
    },
    ports={
        "cpp": r'''#include <string>
#include <vector>
#include <array>

// Boyer-Moore-Horspool with a bad-character shift table.
std::vector<size_t> solve(const std::string& text, const std::string& pattern) {
    const size_t n = text.size(), m = pattern.size();
    std::vector<size_t> out;
    if (m == 0 || m > n) return out;

    std::array<size_t, 256> shift;
    shift.fill(m);
    for (size_t k = 0; k + 1 < m; ++k)
        shift[static_cast<unsigned char>(pattern[k])] = m - 1 - k;

    size_t i = 0;
    while (i <= n - m) {
        unsigned char c = static_cast<unsigned char>(text[i + m - 1]);
        if (c == static_cast<unsigned char>(pattern[m - 1])) {
            size_t k = m - 1;
            while (k > 0 && text[i + k - 1] == pattern[k - 1]) --k;
            if (k == 0) { out.push_back(i); ++i; continue; }
        }
        i += shift[c];
    }
    return out;
}''',
        "rust": r'''/// Boyer-Moore-Horspool with a bad-character shift table.
pub fn solve(text: &[u8], pattern: &[u8]) -> Vec<usize> {
    let (n, m) = (text.len(), pattern.len());
    let mut out = Vec::new();
    if m == 0 || m > n { return out; }

    let mut shift = [m; 256];
    for k in 0..m - 1 {
        shift[pattern[k] as usize] = m - 1 - k;
    }

    let last = pattern[m - 1];
    let mut i = 0usize;
    while i <= n - m {
        let c = text[i + m - 1];
        if c == last && text[i..i + m - 1] == pattern[..m - 1] {
            out.push(i);
            i += 1;
            continue;
        }
        i += shift[c as usize];
    }
    out
}''',
        "java": r'''import java.util.*;

// Boyer-Moore-Horspool with a bad-character shift table.
public final class HorspoolSearch {

    public static List<Integer> solve(String text, String pattern) {
        int n = text.length(), m = pattern.length();
        List<Integer> out = new ArrayList<>();
        if (m == 0 || m > n) return out;

        int[] shift = new int[256];
        Arrays.fill(shift, m);
        for (int k = 0; k < m - 1; k++)
            shift[pattern.charAt(k) & 0xFF] = m - 1 - k;

        char last = pattern.charAt(m - 1);
        int i = 0;
        while (i <= n - m) {
            char c = text.charAt(i + m - 1);
            if (c == last) {
                int k = m - 2;
                while (k >= 0 && text.charAt(i + k) == pattern.charAt(k)) k--;
                if (k < 0) { out.add(i); i++; continue; }
            }
            i += shift[c & 0xFF];
        }
        return out;
    }
}''',
        "pseudocode": r'''ALGORITHM RightToLeftSkipSearch(T, P)
  n <- |T| ;  m <- |P|
  if m = 0 or m > n then return empty list

  // Preprocess: how far may the window jump on each character?
  for each character c do shift[c] <- m
  for k <- 0 to m - 2 do shift[P[k]] <- m - 1 - k

  occurrences <- empty list
  i <- 0
  while i <= n - m do
      c <- T[i + m - 1]                  // the window's last character
      if c = P[m - 1] then
          k <- m - 2
          while k >= 0 and T[i + k] = P[k] do k <- k - 1
          if k < 0 then
              append i to occurrences
              i <- i + 1                 // allow overlapping matches
              continue
      i <- i + shift[c]

  return occurrences''',
    },
    mutations=[
        {
            "key": "skiploop",
            "name": "Runtime-Delegated Skip Loop",
            "mutation": "Locate the next candidate window with the runtime's own search primitive",
            "idea": (
                "Scanning for the next occurrence of the pattern's final character is the "
                "bulk of the work. Handing that scan to the language runtime pushes it out "
                "of the interpreter."
            ),
            "expected_improvement": "Large if the primitive is native; a regression if it is not",
            "code": impl.STRING_HORSPOOL_SKIPLOOP,
        },
        {
            "key": "table",
            "name": "Flat Shift Table",
            "mutation": "Index shifts by character ordinal in a 256-entry array instead of a hash map",
            "idea": "Removes one hash computation from the innermost loop while producing identical shifts.",
            "expected_improvement": "Small constant-factor gain",
            "code": impl.STRING_HORSPOOL_TABLE,
        },
    ],
)


# ===========================================================================
# GENERIC — sequence optimisation
# ===========================================================================

GENERIC = Recipe(
    domain="generic",
    label="Sequence optimisation",
    framing={
        "restated": (
            "Given a numeric sequence, find the largest forward difference — the maximum "
            "of data[j] - data[i] over all j > i — without examining every pair."
        ),
        "objectives": [
            "Avoid the quadratic pair enumeration",
            "Single pass over the data if possible",
            "Constant auxiliary memory",
        ],
        "constraints": ["Order matters: the smaller index must come first", "Result is 0 if no positive difference exists"],
        "success_criteria": "Exact agreement with the reference optimum, at asymptotically lower cost.",
    },
    research={
        "summary": (
            "This is the maximum-forward-difference problem, structurally identical to the "
            "maximum subarray problem on the sequence of consecutive differences — the "
            "classic example Bentley used in Programming Pearls to demonstrate that "
            "algorithm design beats micro-optimisation. The key observation is that the "
            "best pair ending at position j depends on the prefix only through a single "
            "scalar: the minimum seen so far. That collapses a two-dimensional search into "
            "one accumulator, taking the problem from quadratic to linear."
        ),
        "existing": [
            {
                "name": "Exhaustive pair search",
                "complexity": "O(n²)",
                "limitation": "Re-derives prefix information at every index.",
            },
            {
                "name": "Divide and conquer",
                "complexity": "O(n log n)",
                "limitation": "Recursion overhead; still not optimal.",
            },
            {
                "name": "Kadane-style scan",
                "complexity": "O(n)",
                "limitation": "Optimal for this formulation; little headroom left.",
            },
        ],
        "references": [
            {
                "title": "Programming Pearls: Algorithm Design Techniques",
                "authors": "J. Bentley",
                "year": "1984",
                "venue": "Communications of the ACM 27(9)",
                "kind": "paper",
                "note": "The canonical quadratic-to-linear reduction for this problem shape.",
            },
            {
                "title": "A General Method for Solving Divide-and-Conquer Recurrences",
                "authors": "J. Bentley, D. Haken, J. Saxe",
                "year": "1980",
                "venue": "SIGACT News 12(3)",
                "kind": "paper",
                "note": "Cost model for the O(n log n) intermediate approach.",
            },
            {
                "title": "Introduction to Algorithms",
                "authors": "T. Cormen, C. Leiserson, R. Rivest, C. Stein",
                "year": "2009",
                "venue": "MIT Press, 3rd edition",
                "kind": "textbook",
                "note": "Maximum subarray treatment and its equivalence to this formulation.",
            },
        ],
        "open_questions": [
            "Can block-wise built-in reductions beat a per-element loop in an interpreted setting?",
            "Does branch arrangement measurably change throughput at these sizes?",
        ],
    },
    concepts=[
        {"name": "Sequence Optimisation", "kind": "problem", "note": "Best forward improvement."},
        {"name": "Maximum Subarray", "kind": "problem", "note": "Equivalent formulation on differences."},
        {"name": "Prefix Aggregate", "kind": "technique", "note": "Summarise the prefix in one scalar."},
        {"name": "Kadane's Scan", "kind": "algorithm", "note": "Linear accumulator sweep."},
        {"name": "Divide and Conquer", "kind": "technique", "note": "Split, solve, combine across the seam."},
        {"name": "Single Pass", "kind": "property", "note": "One traversal, constant memory."},
        {"name": "Constant Factor", "kind": "property", "note": "What remains once the exponent is optimal."},
    ],
    edges=[
        ("Sequence Optimisation", "Maximum Subarray", "equivalent-to"),
        ("Sequence Optimisation", "Kadane's Scan", "solved-by"),
        ("Kadane's Scan", "Prefix Aggregate", "uses"),
        ("Prefix Aggregate", "Single Pass", "enables"),
        ("Divide and Conquer", "Sequence Optimisation", "solves"),
        ("Single Pass", "Constant Factor", "shifts-focus-to"),
    ],
    hypotheses=[
        {
            "key": "single_pass",
            "name": "Running-Minimum Single Pass",
            "idea": (
                "Traverse once, carrying the smallest value seen so far. At each position "
                "the best difference ending there is the current value minus that running "
                "minimum; keep the largest such difference."
            ),
            "motivation": (
                "The optimal partner for index j is always the minimum over the prefix, so "
                "the entire prefix compresses into one number. There is nothing else about "
                "the past that the future needs."
            ),
            "expected_improvement": "Quadratic to linear — orders of magnitude at scale",
            "possible_weakness": "None asymptotically; only constant factors remain to argue about.",
            "ingredients": ["Prefix Aggregate", "Kadane's Scan", "Single Pass"],
            "confidence": 0.93,
            "code": impl.GENERIC_SINGLE_PASS,
        },
        {
            "key": "divide",
            "name": "Split-and-Seam Recursion",
            "idea": (
                "Recursively solve both halves and additionally consider the pair that spans "
                "the split: the maximum of the right half minus the minimum of the left. "
                "Each call returns its best difference along with its min and max."
            ),
            "motivation": "A textbook decomposition that provably breaks the quadratic barrier.",
            "expected_improvement": "O(n log n) — a large improvement over O(n²)",
            "possible_weakness": "Strictly worse than a linear scan, with recursion overhead on top.",
            "ingredients": ["Divide and Conquer", "Sequence Optimisation"],
            "confidence": 0.62,
            "code": impl.GENERIC_DIVIDE_CONQUER,
        },
    ],
    critiques={
        "single_pass": {
            "severity": "minor",
            "category": "edge cases",
            "finding": (
                "The empty sequence dereferences data[0], and a strictly decreasing sequence "
                "must return 0 rather than a negative difference. Both are guard conditions "
                "rather than design flaws, but both are easy to omit."
            ),
            "counterexample": "[] raises IndexError; [5, 4, 3] must yield 0, not -1.",
            "suggested_fix": "Return 0 on empty input and initialise the best difference to 0.",
            "verdict": "revise",
        },
        "divide": {
            "severity": "severe",
            "category": "efficiency",
            "finding": (
                "Correct, but dominated. It performs O(n log n) work and O(log n) stack frames "
                "to compute something a single linear scan with one accumulator obtains "
                "exactly. There is no input regime in which this is the better choice."
            ),
            "counterexample": "At n = 2400 the recursion costs roughly 14x the linear scan for an identical answer.",
            "suggested_fix": "Collapse the recursion into the running-minimum sweep.",
            "verdict": "revise",
        },
    },
    complexity={
        "single_pass": {
            "best": "O(n) — the bound is tight; every element must be inspected",
            "average": "O(n)",
            "worst": "O(n)",
            "space": "O(1) — two scalars",
            "scalability": "Perfectly linear and streaming-friendly; the input need never be held in memory.",
            "parallelism": (
                "Reducible: each block contributes (min, max, best), and blocks combine "
                "associatively, so a parallel scan applies directly."
            ),
            "explanation": (
                "Any correct algorithm must read every element — an unread element could be a "
                "new minimum — so Omega(n) is a lower bound and this attains it. Everything "
                "beyond this point is constant-factor work."
            ),
            "curve": {"linear": 1.0},
        },
        "divide": {
            "best": "O(n log n)",
            "average": "O(n log n)",
            "worst": "O(n log n)",
            "space": "O(log n) stack",
            "scalability": "Adequate but strictly dominated by the linear scan.",
            "parallelism": "Subproblems are independent and parallelise naturally.",
            "explanation": "T(n) = 2T(n/2) + O(1) with O(n) leaves gives O(n log n) by the master theorem.",
            "curve": {"n_log_n": 1.0},
        },
    },
    proof={
        "claim": (
            "The running-minimum single pass returns max(0, max over j > i of data[j] - data[i])."
        ),
        "assumptions": [
            "Values are totally ordered and subtraction is well defined.",
            "The result is defined as 0 when no positive forward difference exists.",
        ],
        "steps": [
            {
                "step": "Loop invariant",
                "argument": (
                    "Before processing index j, `lowest` equals min(data[0..j-1]) and `best` "
                    "equals the maximum forward difference achievable using only indices "
                    "below j."
                ),
            },
            {
                "step": "Invariant is preserved",
                "argument": (
                    "At index j the only new pairs available are (i, j) for i < j, whose best "
                    "value is data[j] - min(data[0..j-1]) = data[j] - lowest. The algorithm "
                    "considers exactly that quantity, then folds data[j] into `lowest`."
                ),
            },
            {
                "step": "Conclusion",
                "argument": (
                    "At termination the invariant holds for j = n, so `best` is the maximum "
                    "over all valid pairs. Initialising `best` to 0 supplies the "
                    "no-positive-difference case."
                ),
            },
            {
                "step": "Optimality",
                "argument": (
                    "An adversary argument gives a matching lower bound: any algorithm that "
                    "skips an element can be defeated by setting that element to a new global "
                    "minimum, so Omega(n) reads are necessary."
                ),
            },
        ],
        "uncertainty": (
            "This one is airtight for the stated formulation. The only caveat is definitional: "
            "if the intended semantics allowed i = j or required a genuinely negative answer "
            "on decreasing input, the clamp to 0 would be wrong."
        ),
        "confidence": 0.95,
    },
    ports={
        "cpp": r'''#include <vector>
#include <algorithm>

// Single pass carrying the running minimum.
long long solve(const std::vector<long long>& data) {
    if (data.empty()) return 0;
    long long best = 0, lowest = data[0];
    for (long long value : data) {
        long long diff = value - lowest;
        if (diff > best) best = diff;
        else if (value < lowest) lowest = value;
    }
    return best;
}''',
        "rust": r'''/// Single pass carrying the running minimum.
pub fn solve(data: &[i64]) -> i64 {
    if data.is_empty() { return 0; }
    let mut best = 0i64;
    let mut lowest = data[0];
    for &value in data {
        let diff = value - lowest;
        if diff > best { best = diff; }
        else if value < lowest { lowest = value; }
    }
    best
}''',
        "java": r'''// Single pass carrying the running minimum.
public final class MaxForwardDifference {

    public static long solve(long[] data) {
        if (data.length == 0) return 0;
        long best = 0, lowest = data[0];
        for (long value : data) {
            long diff = value - lowest;
            if (diff > best) best = diff;
            else if (value < lowest) lowest = value;
        }
        return best;
    }
}''',
        "pseudocode": r'''ALGORITHM RunningMinimumSinglePass(A)
  if A is empty then return 0

  best   <- 0
  lowest <- A[0]

  for each value in A do
      // Invariant: lowest is the minimum of everything seen before now,
      //            best is the optimum over all pairs seen so far.
      diff <- value - lowest
      if diff > best then
          best <- diff
      else if value < lowest then
          lowest <- value

  return best''',
    },
    mutations=[
        {
            "key": "hoisted",
            "name": "Flattened Branch Chain",
            "mutation": "One comparison per element instead of two",
            "idea": (
                "The running minimum can only change on elements that do not improve the "
                "answer, so the two tests are mutually exclusive and can share a branch."
            ),
            "expected_improvement": "Fewer comparisons per element",
            "code": impl.GENERIC_SINGLE_PASS_HOISTED,
        },
        {
            "key": "chunked",
            "name": "Block Reduction",
            "mutation": "Process in blocks so built-in reductions handle the bulk work",
            "idea": (
                "Native min/max over a slice run far faster than an interpreted loop. Combine "
                "each block's extremes with the minimum carried in from earlier blocks."
            ),
            "expected_improvement": "Depends entirely on whether the block overhead is repaid",
            "code": impl.GENERIC_SINGLE_PASS_CHUNKED,
        },
    ],
)


RECIPES: dict[str, Recipe] = {
    "graph": GRAPH,
    "sorting": SORTING,
    "string": STRING,
    "generic": GENERIC,
}


def recipe_for(domain: str) -> Recipe:
    return RECIPES.get(domain, GENERIC)

"""Real, executable algorithm bodies used by Simulation mode.

Nothing here is decorative. Every string in this module is source code the
Benchmark Agent actually runs in a subprocess and checks against a reference
answer, which is why Simulation mode still produces honest numbers: the
*reasoning* is scripted, the *measurements* are not.
"""

from __future__ import annotations

# ===========================================================================
# Graph — shortest path on sparse weighted graphs
# ===========================================================================

GRAPH_BIDIRECTIONAL = '''
import heapq


def solve(instance):
    """Bidirectional Dijkstra with frontier balancing.

    Two searches grow towards each other from source and target. The scan
    stops once the two heap fronts can no longer improve on the best meeting
    path found so far, which on sparse graphs settles far fewer nodes than a
    single outward search.
    """
    adj = instance["adj"]
    s, t = instance["source"], instance["target"]
    if s == t:
        return 0

    INF = float("inf")
    dist_f, dist_b = {s: 0}, {t: 0}
    heap_f, heap_b = [(0, s)], [(0, t)]
    done_f, done_b = set(), set()
    best = INF

    while heap_f and heap_b:
        # Stopping rule: neither front can beat the incumbent meeting path.
        if heap_f[0][0] + heap_b[0][0] >= best:
            break

        forward = len(heap_f) <= len(heap_b)
        heap = heap_f if forward else heap_b
        dist = dist_f if forward else dist_b
        done = done_f if forward else done_b
        other = dist_b if forward else dist_f

        d, u = heapq.heappop(heap)
        if u in done:
            continue
        done.add(u)

        for v, w in adj[u]:
            nd = d + w
            if nd < dist.get(v, INF):
                dist[v] = nd
                heapq.heappush(heap, (nd, v))
            if v in other:
                candidate = nd + other[v]
                if candidate < best:
                    best = candidate

    return best if best < INF else -1
'''

GRAPH_DIAL = '''
def solve(instance):
    """Dial's bucket queue: integer weights make the heap unnecessary.

    Edge weights are bounded by C, so distances only ever land within a
    window of C+1 buckets. A circular array of buckets replaces the priority
    queue entirely, trading log-factor heap operations for array indexing.
    """
    adj = instance["adj"]
    s, t, n = instance["source"], instance["target"], instance["n"]

    C = 1
    for edges in adj:
        for _, w in edges:
            if w > C:
                C = w

    INF = float("inf")
    dist = [INF] * n
    dist[s] = 0
    width = C + 1
    buckets = [[] for _ in range(width)]
    buckets[0].append(s)
    pending = 1
    idx = 0

    while pending > 0:
        while not buckets[idx]:
            idx = (idx + 1) % width
        u = buckets[idx].pop()
        pending -= 1
        du = dist[u]
        if du == INF or du % width != idx:
            continue  # stale entry left behind by a later relaxation
        if u == t:
            return du
        for v, w in adj[u]:
            nd = du + w
            if nd < dist[v]:
                dist[v] = nd
                buckets[nd % width].append(v)
                pending += 1

    return dist[t] if dist[t] < INF else -1
'''

GRAPH_BIDIRECTIONAL_BALANCED = '''
import heapq


def solve(instance):
    """Bidirectional Dijkstra, balanced by frontier *cost* rather than size.

    Mutation: alternate towards whichever side has the cheaper heap top. On
    graphs with uneven local density this keeps the two searches meeting
    nearer the middle, settling fewer nodes than size-based balancing.
    """
    adj = instance["adj"]
    s, t = instance["source"], instance["target"]
    if s == t:
        return 0

    INF = float("inf")
    dist_f, dist_b = {s: 0}, {t: 0}
    heap_f, heap_b = [(0, s)], [(0, t)]
    done_f, done_b = set(), set()
    best = INF

    while heap_f and heap_b:
        top_f, top_b = heap_f[0][0], heap_b[0][0]
        if top_f + top_b >= best:
            break

        forward = top_f <= top_b
        heap = heap_f if forward else heap_b
        dist = dist_f if forward else dist_b
        done = done_f if forward else done_b
        other = dist_b if forward else dist_f

        d, u = heapq.heappop(heap)
        if u in done:
            continue
        done.add(u)

        for v, w in adj[u]:
            nd = d + w
            if nd < dist.get(v, INF):
                dist[v] = nd
                heapq.heappush(heap, (nd, v))
                if v in other:
                    candidate = nd + other[v]
                    if candidate < best:
                        best = candidate
            elif v in other:
                candidate = nd + other[v]
                if candidate < best:
                    best = candidate

    return best if best < INF else -1
'''

GRAPH_BIDIRECTIONAL_ARRAY = '''
import heapq


def solve(instance):
    """Bidirectional Dijkstra over flat arrays instead of dictionaries.

    Mutation: node ids are already a dense integer range, so dictionary
    hashing is pure overhead. Distances and settled flags move to lists,
    which removes a hash per relaxation on the hottest loop in the algorithm.
    """
    adj = instance["adj"]
    s, t, n = instance["source"], instance["target"], instance["n"]
    if s == t:
        return 0

    INF = float("inf")
    dist_f = [INF] * n
    dist_b = [INF] * n
    seen_f = bytearray(n)
    seen_b = bytearray(n)
    dist_f[s] = 0
    dist_b[t] = 0
    heap_f, heap_b = [(0, s)], [(0, t)]
    best = INF

    while heap_f and heap_b:
        if heap_f[0][0] + heap_b[0][0] >= best:
            break

        forward = len(heap_f) <= len(heap_b)
        heap = heap_f if forward else heap_b
        dist = dist_f if forward else dist_b
        seen = seen_f if forward else seen_b
        other = dist_b if forward else dist_f

        d, u = heapq.heappop(heap)
        if seen[u]:
            continue
        seen[u] = 1

        for v, w in adj[u]:
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                heapq.heappush(heap, (nd, v))
            ov = other[v]
            if ov < INF:
                candidate = nd + ov
                if candidate < best:
                    best = candidate

    return best if best < INF else -1
'''

GRAPH_BIDIRECTIONAL_LOCAL = '''
import heapq


def solve(instance):
    """Bidirectional Dijkstra with the interpreter overhead squeezed out.

    Mutation: hoist ``heappush``/``heappop`` and the adjacency list into
    locals and inline the meeting-point check. No asymptotic change — this
    targets the constant factor that dominates at realistic input sizes.
    """
    adj = instance["adj"]
    s, t, n = instance["source"], instance["target"], instance["n"]
    if s == t:
        return 0

    push, pop = heapq.heappush, heapq.heappop
    INF = float("inf")
    dist_f = [INF] * n
    dist_b = [INF] * n
    seen_f = bytearray(n)
    seen_b = bytearray(n)
    dist_f[s] = 0
    dist_b[t] = 0
    heap_f, heap_b = [(0, s)], [(0, t)]
    best = INF

    while heap_f and heap_b:
        if heap_f[0][0] + heap_b[0][0] >= best:
            break

        if len(heap_f) <= len(heap_b):
            heap, dist, seen, other = heap_f, dist_f, seen_f, dist_b
        else:
            heap, dist, seen, other = heap_b, dist_b, seen_b, dist_f

        d, u = pop(heap)
        if seen[u]:
            continue
        seen[u] = 1

        for v, w in adj[u]:
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                push(heap, (nd, v))
            ov = other[v]
            if ov != INF and nd + ov < best:
                best = nd + ov

    return best if best < INF else -1
'''


# ===========================================================================
# Sorting — partially ordered sequences
# ===========================================================================

SORT_NATURAL_MERGE = '''
def solve(instance):
    """Natural run-adaptive merge sort.

    Real data arrives partly ordered. Rather than recursing blindly down to
    singletons, this detects maximal ascending runs already present (reversing
    descending ones in place) and merges only those. Fully sorted input costs
    a single linear scan.
    """
    data = list(instance["data"])
    n = len(data)
    if n < 2:
        return data

    runs = []
    i = 0
    while i < n:
        start = i
        i += 1
        if i < n and data[i] < data[i - 1]:
            while i < n and data[i] < data[i - 1]:
                i += 1
            runs.append(data[start:i][::-1])
        else:
            while i < n and data[i] >= data[i - 1]:
                i += 1
            runs.append(data[start:i])

    def merge(left, right):
        out = []
        append = out.append
        i = j = 0
        li, lj = len(left), len(right)
        while i < li and j < lj:
            if left[i] <= right[j]:
                append(left[i])
                i += 1
            else:
                append(right[j])
                j += 1
        if i < li:
            out.extend(left[i:])
        if j < lj:
            out.extend(right[j:])
        return out

    while len(runs) > 1:
        merged = []
        for k in range(0, len(runs) - 1, 2):
            merged.append(merge(runs[k], runs[k + 1]))
        if len(runs) % 2:
            merged.append(runs[-1])
        runs = merged

    return runs[0]
'''

SORT_INSERTION_HYBRID = '''
def solve(instance):
    """Merge sort with a binary-insertion floor for small blocks.

    Recursion overhead dominates on short segments, so blocks below a
    threshold are sorted by binary insertion instead of being split further.
    """
    import bisect

    data = list(instance["data"])
    n = len(data)
    RUN = 32

    for start in range(0, n, RUN):
        end = min(start + RUN, n)
        block = data[start:end]
        out = []
        for value in block:
            bisect.insort(out, value)
        data[start:end] = out

    def merge(left, right):
        res = []
        i = j = 0
        while i < len(left) and j < len(right):
            if left[i] <= right[j]:
                res.append(left[i])
                i += 1
            else:
                res.append(right[j])
                j += 1
        res.extend(left[i:])
        res.extend(right[j:])
        return res

    width = RUN
    while width < n:
        for start in range(0, n, width * 2):
            mid = min(start + width, n)
            end = min(start + width * 2, n)
            if mid < end:
                data[start:end] = merge(data[start:mid], data[mid:end])
        width *= 2

    return data
'''

SORT_NATURAL_GALLOP = '''
def solve(instance):
    """Natural merge sort with galloping.

    Mutation: when one run keeps winning the comparison, binary-search ahead
    for the whole block that belongs next and copy it in one slice, instead of
    comparing element by element. Long ordered stretches become bulk copies.
    """
    from bisect import bisect_right, bisect_left

    data = list(instance["data"])
    n = len(data)
    if n < 2:
        return data

    runs = []
    i = 0
    while i < n:
        start = i
        i += 1
        if i < n and data[i] < data[i - 1]:
            while i < n and data[i] < data[i - 1]:
                i += 1
            runs.append(data[start:i][::-1])
        else:
            while i < n and data[i] >= data[i - 1]:
                i += 1
            runs.append(data[start:i])

    def merge(left, right):
        out = []
        i = j = 0
        li, lj = len(left), len(right)
        while i < li and j < lj:
            if left[i] <= right[j]:
                # How much of `left` fits before the next element of `right`?
                nxt = bisect_right(left, right[j], i)
                out.extend(left[i:nxt])
                i = nxt
            else:
                nxt = bisect_left(right, left[i], j)
                out.extend(right[j:nxt])
                j = nxt
        if i < li:
            out.extend(left[i:])
        if j < lj:
            out.extend(right[j:])
        return out

    while len(runs) > 1:
        merged = []
        for k in range(0, len(runs) - 1, 2):
            merged.append(merge(runs[k], runs[k + 1]))
        if len(runs) % 2:
            merged.append(runs[-1])
        runs = merged

    return runs[0]
'''

SORT_NATURAL_MINRUN = '''
def solve(instance):
    """Natural merge sort with a minimum run length.

    Mutation: pathological input degenerates into thousands of two-element
    runs and the merge tree gets deep. Short natural runs are extended to a
    minimum length by insertion, bounding the number of merge passes.
    """
    from bisect import insort

    data = list(instance["data"])
    n = len(data)
    if n < 2:
        return data

    MIN_RUN = 24
    runs = []
    i = 0
    while i < n:
        start = i
        i += 1
        if i < n and data[i] < data[i - 1]:
            while i < n and data[i] < data[i - 1]:
                i += 1
            run = data[start:i][::-1]
        else:
            while i < n and data[i] >= data[i - 1]:
                i += 1
            run = data[start:i]

        # Top the run up to MIN_RUN by absorbing the following elements.
        if len(run) < MIN_RUN and i < n:
            take = min(MIN_RUN - len(run), n - i)
            for value in data[i : i + take]:
                insort(run, value)
            i += take
        runs.append(run)

    def merge(left, right):
        out = []
        append = out.append
        i = j = 0
        li, lj = len(left), len(right)
        while i < li and j < lj:
            if left[i] <= right[j]:
                append(left[i])
                i += 1
            else:
                append(right[j])
                j += 1
        if i < li:
            out.extend(left[i:])
        if j < lj:
            out.extend(right[j:])
        return out

    while len(runs) > 1:
        merged = []
        for k in range(0, len(runs) - 1, 2):
            merged.append(merge(runs[k], runs[k + 1]))
        if len(runs) % 2:
            merged.append(runs[-1])
        runs = merged

    return runs[0]
'''


# ===========================================================================
# String matching
# ===========================================================================

STRING_HORSPOOL = '''
def solve(instance):
    """Boyer-Moore-Horspool with a bad-character shift table.

    Comparison runs right to left; a mismatch consults the last character of
    the window and jumps by however far that character allows, so most text
    positions are never examined at all.
    """
    text = instance["text"]
    pattern = instance["pattern"]
    n, m = len(text), len(pattern)
    if m == 0 or m > n:
        return []

    shift = {}
    for k in range(m - 1):
        shift[pattern[k]] = m - 1 - k

    out = []
    i = 0
    last = pattern[m - 1]
    while i <= n - m:
        c = text[i + m - 1]
        if c == last:
            k = m - 2
            while k >= 0 and text[i + k] == pattern[k]:
                k -= 1
            if k < 0:
                out.append(i)
                i += 1
                continue
        i += shift.get(c, m)
    return out
'''

STRING_RABIN_KARP = '''
def solve(instance):
    """Rabin-Karp rolling hash.

    A window hash is updated in constant time as the window slides; the text
    is only compared character by character when hashes agree.
    """
    text = instance["text"]
    pattern = instance["pattern"]
    n, m = len(text), len(pattern)
    if m == 0 or m > n:
        return []

    BASE, MOD = 256, 1_000_003
    high = pow(BASE, m - 1, MOD)

    target = 0
    window = 0
    for k in range(m):
        target = (target * BASE + ord(pattern[k])) % MOD
        window = (window * BASE + ord(text[k])) % MOD

    out = []
    for i in range(n - m + 1):
        if window == target and text[i : i + m] == pattern:
            out.append(i)
        if i < n - m:
            window = ((window - ord(text[i]) * high) * BASE + ord(text[i + m])) % MOD
    return out
'''

STRING_HORSPOOL_SKIPLOOP = '''
def solve(instance):
    """Horspool with a skip loop on the last character.

    Mutation: before doing any real work, race ahead using the interpreter's
    own ``str.find`` to locate the next position where the final pattern
    character even occurs. The scan for candidate windows drops into C.
    """
    text = instance["text"]
    pattern = instance["pattern"]
    n, m = len(text), len(pattern)
    if m == 0 or m > n:
        return []

    shift = {}
    for k in range(m - 1):
        shift[pattern[k]] = m - 1 - k

    out = []
    last = pattern[m - 1]
    prefix = pattern[:-1]
    i = 0
    while i <= n - m:
        hit = text.find(last, i + m - 1)
        if hit == -1:
            break
        i = hit - m + 1
        if text[i : i + m - 1] == prefix:
            out.append(i)
            i += 1
        else:
            i += shift.get(last, m)
    return out
'''

STRING_HORSPOOL_TABLE = '''
def solve(instance):
    """Horspool over a flat 256-entry shift table.

    Mutation: replace the dictionary lookup in the innermost loop with an
    array index on the character's ordinal. Same shifts, one less hash.
    """
    text = instance["text"]
    pattern = instance["pattern"]
    n, m = len(text), len(pattern)
    if m == 0 or m > n:
        return []

    shift = [m] * 256
    for k in range(m - 1):
        shift[ord(pattern[k]) & 0xFF] = m - 1 - k

    out = []
    last = pattern[m - 1]
    i = 0
    while i <= n - m:
        c = text[i + m - 1]
        if c == last:
            k = m - 2
            while k >= 0 and text[i + k] == pattern[k]:
                k -= 1
            if k < 0:
                out.append(i)
                i += 1
                continue
        i += shift[ord(c) & 0xFF]
    return out
'''


# ===========================================================================
# Generic sequence optimisation
# ===========================================================================

GENERIC_SINGLE_PASS = '''
def solve(instance):
    """Single pass carrying the running minimum.

    The best forward difference ending at position j only needs the smallest
    value seen before j, so one traversal replaces the quadratic pair search.
    """
    data = instance["data"]
    if not data:
        return 0

    best = 0
    lowest = data[0]
    for value in data:
        diff = value - lowest
        if diff > best:
            best = diff
        elif value < lowest:
            lowest = value
    return best
'''

GENERIC_DIVIDE_CONQUER = '''
def solve(instance):
    """Divide and conquer over halves.

    The optimum either lies wholly in one half or spans the split, in which
    case it is the maximum of the right half minus the minimum of the left.
    """
    data = instance["data"]
    if not data:
        return 0

    def go(lo, hi):
        if hi - lo <= 1:
            return 0, data[lo], data[lo]
        mid = (lo + hi) // 2
        lbest, lmin, lmax = go(lo, mid)
        rbest, rmin, rmax = go(mid, hi)
        return (
            max(lbest, rbest, rmax - lmin),
            min(lmin, rmin),
            max(lmax, rmax),
        )

    return max(0, go(0, len(data))[0])
'''

GENERIC_SINGLE_PASS_HOISTED = '''
def solve(instance):
    """Single pass with the comparison chain flattened.

    Mutation: one branch per element instead of two, and the running minimum
    updated only on the path where it can actually change.
    """
    data = instance["data"]
    if not data:
        return 0

    lowest = data[0]
    best = 0
    for value in data:
        if value < lowest:
            lowest = value
        else:
            diff = value - lowest
            if diff > best:
                best = diff
    return best
'''

GENERIC_SINGLE_PASS_CHUNKED = '''
def solve(instance):
    """Single pass in chunks, using built-ins for the inner work.

    Mutation: ``min`` and ``max`` over a slice run in C. Process the sequence
    in blocks, combining each block's extremes with the running minimum
    carried in from everything before it.
    """
    data = instance["data"]
    if not data:
        return 0

    BLOCK = 512
    best = 0
    lowest = data[0]
    for start in range(0, len(data), BLOCK):
        chunk = data[start : start + BLOCK]
        span = max(chunk) - lowest
        if span > best:
            best = span
        # Only the block's own interior can beat what the carry-in produced.
        local_low = chunk[0]
        for value in chunk:
            if value < local_low:
                local_low = value
            else:
                diff = value - local_low
                if diff > best:
                    best = diff
        if local_low < lowest:
            lowest = local_low
    return best
'''

"""Traced algorithm implementations.

Each of these is a real, correct implementation written against the tracing
API. The source shown in the interface is *this* source — read back with
``inspect.getsource`` — so the highlighted line always corresponds to the code
the learner is looking at, and can never drift out of step with it.
"""

from __future__ import annotations

from .trace import Trace


# ===========================================================================
# Sorting
# ===========================================================================


def bubble_sort(t: Trace) -> None:
    n = t.n
    for end in range(n - 1, 0, -1):
        swapped = False
        for j in range(end):
            t.pointers(j=j, boundary=end)
            if t.gt(j, j + 1):
                t.swap(j, j + 1)
                swapped = True
        t.region("sorted", end, n - 1, "done")
        if not swapped:
            t.note("A full pass with no swaps — the array is already in order.")
            break
    t.done("sorted")


def selection_sort(t: Trace) -> None:
    n = t.n
    for i in range(n - 1):
        smallest = i
        t.pointers(i=i, smallest=smallest)
        for j in range(i + 1, n):
            t.pointers(j=j)
            if t.lt(j, smallest):
                smallest = j
                t.pointers(smallest=smallest)
        if smallest != i:
            t.swap(i, smallest)
        t.region("sorted", 0, i, "done")
    t.done("sorted")


def insertion_sort(t: Trace) -> None:
    n = t.n
    for i in range(1, n):
        t.region("sorted", 0, i - 1, "done")
        t.pointers(i=i)
        j = i
        # Walk the new element left until it sits above something smaller.
        while j > 0 and t.gt(j - 1, j):
            t.swap(j - 1, j)
            j -= 1
            t.pointers(j=j)
    t.region("sorted", 0, n - 1, "done")
    t.done("sorted")


def merge_sort(t: Trace) -> None:
    def merge(lo: int, mid: int, hi: int) -> None:
        left = [t.peek(x) for x in range(lo, mid)]
        right = [t.peek(x) for x in range(mid, hi)]
        i = j = 0
        k = lo
        while i < len(left) and j < len(right):
            t.pointers(left=lo + i, right=mid + j, write=k)
            if t.decide(left[i], right[j], (lo + i, mid + j), op="<="):
                t.set(k, left[i])
                i += 1
            else:
                t.set(k, right[j])
                j += 1
            k += 1
        while i < len(left):
            t.set(k, left[i])
            i += 1
            k += 1
        while j < len(right):
            t.set(k, right[j])
            j += 1
            k += 1

    def sort(lo: int, hi: int) -> None:
        if hi - lo <= 1:
            return
        mid = (lo + hi) // 2
        t.call(f"sort({lo}, {hi})")
        t.region("active", lo, hi - 1, "focus")
        sort(lo, mid)
        sort(mid, hi)
        t.region("active", lo, hi - 1, "focus")
        t.note(f"Merging [{lo}:{mid}] with [{mid}:{hi}] — both halves are now ordered.")
        merge(lo, mid, hi)
        t.ret()

    sort(0, t.n)
    t.clear_region("active")
    t.done("sorted")


def quick_sort(t: Trace) -> None:
    def partition(lo: int, hi: int) -> int:
        # Lomuto scheme: the last element is the pivot.
        t.pointers(pivot=hi)
        boundary = lo
        for j in range(lo, hi):
            t.pointers(j=j, boundary=boundary)
            if t.lt(j, hi):
                if boundary != j:
                    t.swap(boundary, j)
                boundary += 1
        t.swap(boundary, hi)
        return boundary

    def sort(lo: int, hi: int) -> None:
        if lo >= hi:
            return
        t.call(f"sort({lo}, {hi})")
        t.region("active", lo, hi, "focus")
        split = partition(lo, hi)
        t.note(f"Pivot settled at index {split}. Everything left is smaller.")
        sort(lo, split - 1)
        sort(split + 1, hi)
        t.ret()

    sort(0, t.n - 1)
    t.clear_region("active")
    t.done("sorted")


def heap_sort(t: Trace) -> None:
    def sift_down(root: int, end: int) -> None:
        while True:
            child = 2 * root + 1
            if child > end:
                return
            t.pointers(root=root, child=child)
            if child + 1 <= end and t.lt(child, child + 1):
                child += 1
            if t.lt(root, child):
                t.swap(root, child)
                root = child
            else:
                return

    n = t.n
    t.note("Phase 1 — rearrange the array into a max-heap.")
    for start in range(n // 2 - 1, -1, -1):
        sift_down(start, n - 1)

    t.note("Phase 2 — repeatedly move the largest element to the end.")
    for end in range(n - 1, 0, -1):
        t.swap(0, end)
        t.region("sorted", end, n - 1, "done")
        sift_down(0, end - 1)
    t.done("sorted")


def counting_sort(t: Trace) -> None:
    n = t.n
    if n == 0:
        t.done("empty")
        return
    highest = max(t.peek(i) for i in range(n))
    lowest = min(t.peek(i) for i in range(n))
    t.note(f"Values run from {lowest} to {highest}, so a tally of {highest - lowest + 1} slots suffices.")

    counts = [0] * (highest - lowest + 1)
    for i in range(n):
        t.pointers(reading=i)
        counts[t.get(i) - lowest] += 1

    t.note("Tally complete. Writing values back in ascending order — no comparisons at all.")
    write = 0
    for value_offset, count in enumerate(counts):
        for _ in range(count):
            t.pointers(write=write)
            t.set(write, value_offset + lowest)
            write += 1
    t.done("sorted")


# ===========================================================================
# Searching
# ===========================================================================


def linear_search(t: Trace, target: int = 0) -> int:
    for i in range(t.n):
        t.pointers(i=i)
        if t.cmp_value(i, target, "=="):
            t.note(f"Found {target} at index {i} after {i + 1} comparison(s).")
            t.done("found")
            return i
    t.note(f"{target} is not present. Every element had to be examined.")
    t.done("absent")
    return -1


def binary_search(t: Trace, target: int = 0) -> int:
    lo, hi = 0, t.n - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        t.pointers(lo=lo, hi=hi, mid=mid)
        t.region("window", lo, hi, "focus")
        if t.cmp_value(mid, target, "=="):
            t.note(f"Found {target} at index {mid}.")
            t.clear_region("window")
            t.done("found")
            return mid
        if t.cmp_value(mid, target, "<"):
            t.note("Too small — discard this half and everything below it.")
            lo = mid + 1
        else:
            t.note("Too large — discard this half and everything above it.")
            hi = mid - 1
    t.clear_region("window")
    t.note(f"{target} is not present. The window closed after {t.comparisons} comparisons.")
    t.done("absent")
    return -1


# ===========================================================================
# Two pointers and windows
# ===========================================================================


def two_sum_sorted(t: Trace, target: int = 0) -> list[int]:
    lo, hi = 0, t.n - 1
    while lo < hi:
        t.pointers(lo=lo, hi=hi)
        total = t.peek(lo) + t.peek(hi)
        found = t.decide(total, target, (lo, hi), op="==", note=f"{total} vs target {target}")
        if found:
            t.note(f"Indices {lo} and {hi} sum to {target}.")
            t.done("found")
            return [lo, hi]
        if t.decide(total, target, (lo, hi), op="<", note="sum too small"):
            t.note("Sum is short — only a larger left value can help.")
            lo += 1
        else:
            t.note("Sum overshoots — only a smaller right value can help.")
            hi -= 1
    t.note("The pointers met without finding a pair.")
    t.done("absent")
    return []


def max_subarray(t: Trace) -> int:
    """Kadane's scan — the running-best accumulator."""
    best = current = t.peek(0)
    start = best_start = best_end = 0
    for i in range(1, t.n):
        t.pointers(i=i)
        value = t.get(i)
        if current + value < value:
            current = value
            start = i
            t.note(f"Everything before index {i} was a net loss — restart the run here.")
        else:
            current = current + value
        if current > best:
            best = current
            best_start, best_end = start, i
            t.region("best", best_start, best_end, "done")
    t.note(f"Largest contiguous sum is {best}, over indices {best_start}..{best_end}.")
    t.done("complete")
    return best


def reverse_array(t: Trace) -> None:
    lo, hi = 0, t.n - 1
    while lo < hi:
        t.pointers(lo=lo, hi=hi)
        t.swap(lo, hi)
        lo += 1
        hi -= 1
    t.done("reversed")


TRACED: dict[str, Any] = {
    "bubble-sort": bubble_sort,
    "selection-sort": selection_sort,
    "insertion-sort": insertion_sort,
    "merge-sort": merge_sort,
    "quick-sort": quick_sort,
    "heap-sort": heap_sort,
    "counting-sort": counting_sort,
    "linear-search": linear_search,
    "binary-search": binary_search,
    "two-sum-sorted": two_sum_sorted,
    "max-subarray": max_subarray,
    "reverse-array": reverse_array,
}

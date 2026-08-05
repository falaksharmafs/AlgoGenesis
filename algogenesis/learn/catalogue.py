"""Every algorithm gets its own workspace.

An entry here is not a code snippet with a paragraph attached. It carries the
algorithm's history, the ladder of approaches that lead to it, what it costs,
where it is actually used, what people get wrong about it, and a graded hint
sequence for the AI Teacher.

Historical claims and citations are real and checkable. Where something is
disputed or apocryphal, it says so rather than repeating a tidy story.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Optional, Sequence

from . import algorithms as A
from .implementations import implementations_for


@dataclass
class Variant:
    """One way of implementing the same idea."""

    name: str
    when: str
    pros: str
    cons: str
    code: str = ""


@dataclass
class AlgorithmEntry:
    slug: str
    name: str
    category: str
    tagline: str

    overview: str
    how_it_works: list[str]
    history: str
    invented: str

    best: str
    average: str
    worst: str
    space: str
    stable: Optional[bool] = None
    in_place: Optional[bool] = None

    traced: Optional[Callable[..., Any]] = None
    trace_kwargs: dict[str, Any] = field(default_factory=dict)
    #: How to build a demo input: "shuffled" | "sorted" | "reversed" | "few-unique"
    demo_shape: str = "shuffled"
    demo_size: int = 22

    variants: list[Variant] = field(default_factory=list)
    optimisations: list[str] = field(default_factory=list)
    real_world: list[str] = field(default_factory=list)
    pitfalls: list[str] = field(default_factory=list)
    interview: list[str] = field(default_factory=list)
    papers: list[dict[str, str]] = field(default_factory=list)
    related: list[str] = field(default_factory=list)
    #: Five graded hints, weakest first. The AI Teacher reveals them one at a time.
    hints: list[str] = field(default_factory=list)
    #: Multi-language implementations, keyed by language.
    implementations: dict[str, str] = field(default_factory=dict)
    #: Problems in the practice catalogue this algorithm solves.
    solves: list[str] = field(default_factory=list)

    @property
    def code(self) -> dict[str, str]:
        """Verified Python / C++ / Java sources, keyed by language.

        Every one of these is compiled and executed by
        ``tools/verify_implementations.py`` before it can be displayed.
        """
        return implementations_for(self.slug)

    @property
    def complexity_row(self) -> list[tuple[str, str]]:
        rows = [
            ("Best case", self.best),
            ("Average case", self.average),
            ("Worst case", self.worst),
            ("Space", self.space),
        ]
        if self.stable is not None:
            rows.append(("Stable", "yes" if self.stable else "no"))
        if self.in_place is not None:
            rows.append(("In place", "yes" if self.in_place else "no"))
        return rows


CATEGORIES = {
    "sorting": "Sorting",
    "searching": "Searching",
    "two-pointers": "Two Pointers",
    "arrays": "Array Techniques",
}


# ===========================================================================

ENTRIES: list[AlgorithmEntry] = [
    AlgorithmEntry(
        slug="bubble-sort",
        name="Bubble Sort",
        category="sorting",
        tagline="Repeatedly swap neighbours until nothing is out of order.",
        overview=(
            "Bubble sort compares each adjacent pair and swaps them when they are the "
            "wrong way round. After one full pass the largest element has travelled to "
            "the end, which is where the name comes from. Repeat on the shrinking "
            "unsorted prefix and the array becomes ordered.\n\n"
            "It is almost never the right choice in practice. It earns its place because "
            "it is the shortest correct sort anyone can write, and because watching it "
            "run makes the cost of a quadratic algorithm immediately obvious."
        ),
        how_it_works=[
            "Walk from the left, comparing each element with its neighbour.",
            "If the left one is larger, swap them.",
            "After a full pass, the largest remaining value has reached the end.",
            "Shrink the range by one and repeat.",
            "If a pass makes no swaps at all, the array is already sorted — stop early.",
        ],
        history=(
            "The method is old enough that no single inventor is credited. It appears in "
            "the literature by 1956 under the name 'exchange sorting'. Knuth discusses it "
            "in The Art of Computer Programming and is famously dismissive: it has little "
            "to recommend it except a catchy name and the fact that it leads to some "
            "interesting theoretical problems."
        ),
        invented="c. 1956, no single attributed inventor",
        best="O(n) — one clean pass over already-sorted input",
        average="O(n²)",
        worst="O(n²)",
        space="O(1)",
        stable=True,
        in_place=True,
        traced=A.bubble_sort,
        demo_size=20,
        variants=[
            Variant(
                "With early exit",
                "Always — it costs one boolean",
                "Turns already-sorted input into a single O(n) pass",
                "Does nothing for random input",
            ),
            Variant(
                "Cocktail shaker",
                "When small values sit near the end",
                "Alternates direction, so 'turtles' move fast in both directions",
                "Same quadratic worst case; more code",
            ),
        ],
        optimisations=[
            "Track whether any swap occurred; if none did, stop immediately.",
            "Remember the index of the last swap — everything beyond it is settled.",
            "Alternate scan direction each pass to move small trailing values faster.",
        ],
        real_world=[
            "Teaching. It is the standard first sort because the invariant is visible.",
            "Tiny, nearly-sorted datasets in embedded code where binary size matters more than speed.",
            "Detecting whether a sequence is already sorted, using the early-exit pass alone.",
        ],
        pitfalls=[
            "Looping to n instead of n-1 on the inner scan reads one past the end.",
            "Forgetting the early exit throws away the only property that makes it tolerable.",
            "Shrinking the range from the wrong side leaves the array unsorted.",
        ],
        interview=[
            "Why is bubble sort stable, and what would break that property?",
            "How would you detect that an array is already sorted in one pass?",
            "What is the exact number of comparisons for reversed input of size n?",
        ],
        papers=[
            {
                "title": "The Art of Computer Programming, Vol. 3: Sorting and Searching",
                "authors": "D. E. Knuth",
                "year": "1973",
                "note": "Section 5.2.2 covers exchange sorting and its analysis.",
            }
        ],
        related=["insertion-sort", "selection-sort", "merge-sort"],
        hints=[
            "After one full pass, is there any element you know is in its final position?",
            "The largest value always ends up at the far right. What does that mean for the next pass?",
            "Loop over shrinking ranges: for end in range(n-1, 0, -1), scan j from 0 to end.",
            "Inside the scan: if data[j] > data[j+1], swap them. Track whether any swap happened.",
            "If a whole pass completes with no swaps, the array is sorted and you can break out.",
        ],
        solves=[],
    ),
    AlgorithmEntry(
        slug="selection-sort",
        name="Selection Sort",
        category="sorting",
        tagline="Find the smallest remaining element, put it where it belongs.",
        overview=(
            "Selection sort scans the unsorted region for the smallest value and swaps it "
            "into the first unsorted slot. It performs exactly the same number of "
            "comparisons regardless of input — roughly n²/2 — but at most n-1 swaps, "
            "which is its one genuine advantage.\n\n"
            "That matters when writes are expensive: flash memory with limited write "
            "cycles, or records so large that moving one costs far more than comparing two."
        ),
        how_it_works=[
            "Treat the array as a sorted prefix (initially empty) and an unsorted rest.",
            "Scan the unsorted rest for its smallest element.",
            "Swap that element into the first unsorted position.",
            "The sorted prefix grows by one. Repeat.",
        ],
        history=(
            "Another method with no single inventor, documented alongside the other "
            "elementary sorts by the 1960s. Its distinguishing property — the minimal "
            "number of writes among simple comparison sorts — is why it survives in "
            "contexts where the cost model is unusual."
        ),
        invented="c. 1960s, no single attributed inventor",
        best="O(n²) — the comparison count never improves",
        average="O(n²)",
        worst="O(n²)",
        space="O(1)",
        stable=False,
        in_place=True,
        traced=A.selection_sort,
        demo_size=20,
        variants=[
            Variant(
                "Bidirectional",
                "When you want both ends settled at once",
                "Finds min and max per pass, halving the number of passes",
                "More bookkeeping; same asymptotic cost",
            ),
            Variant(
                "Stable, with shifting",
                "When equal keys must keep their order",
                "Restores stability",
                "Shifting reintroduces O(n²) writes, losing the main advantage",
            ),
        ],
        optimisations=[
            "Skip the swap entirely when the minimum is already in position.",
            "Find the minimum and maximum in the same pass to halve the outer loop.",
        ],
        real_world=[
            "Memory with limited write endurance, where the O(n) write count is decisive.",
            "Sorting records so large that a swap costs far more than a comparison.",
            "Finding the k smallest elements — stop after k passes rather than sorting fully.",
        ],
        pitfalls=[
            "It is not stable: swapping a distant minimum jumps it over equal keys.",
            "The comparison count is fixed, so 'nearly sorted' input gives no benefit at all.",
        ],
        interview=[
            "Why is selection sort not stable, and can it be made stable cheaply?",
            "When would you prefer it to insertion sort?",
            "How would you adapt it to return only the k smallest elements?",
        ],
        papers=[
            {
                "title": "The Art of Computer Programming, Vol. 3: Sorting and Searching",
                "authors": "D. E. Knuth",
                "year": "1973",
                "note": "Analysis of selection and its write-count advantage.",
            }
        ],
        related=["bubble-sort", "insertion-sort", "heap-sort"],
        hints=[
            "What is the smallest element of the whole array, and where does it belong?",
            "Once the smallest is in place, the same question applies to the rest.",
            "Keep an index i for the boundary; scan j from i+1 to n-1 tracking the minimum.",
            "After the scan, swap the minimum into position i.",
            "Repeat for i from 0 to n-2. The final element is already in place.",
        ],
    ),
    AlgorithmEntry(
        slug="insertion-sort",
        name="Insertion Sort",
        category="sorting",
        tagline="Place each element into the sorted region behind it, like a hand of cards.",
        overview=(
            "Insertion sort grows a sorted prefix one element at a time, sliding each new "
            "element left until it sits above something smaller. It is how nearly everyone "
            "sorts a hand of playing cards without being taught.\n\n"
            "Its real importance is that it is genuinely fast on the inputs that occur most "
            "often in practice: small arrays and nearly-sorted ones. It runs in O(n + d) "
            "where d is the number of inversions, so almost-ordered input costs almost "
            "nothing. Every serious production sort — Timsort, introsort — falls back to "
            "insertion sort for small segments."
        ),
        how_it_works=[
            "The first element alone is trivially a sorted prefix.",
            "Take the next element and compare it leftwards.",
            "Shift larger elements right until you find its slot.",
            "Drop it in. The sorted prefix has grown by one.",
        ],
        history=(
            "Known from the earliest days of computing and analysed thoroughly by Knuth. "
            "Its modern significance comes from hybrid sorts: both Timsort (Peters, 2002) "
            "and introsort (Musser, 1997) use insertion sort as the base case, because "
            "below roughly 16-32 elements its low overhead beats any asymptotically "
            "superior method."
        ),
        invented="c. 1940s-50s, no single attributed inventor",
        best="O(n) — already sorted, one comparison per element",
        average="O(n²)",
        worst="O(n²) — reversed input",
        space="O(1)",
        stable=True,
        in_place=True,
        traced=A.insertion_sort,
        demo_size=20,
        variants=[
            Variant(
                "Binary insertion sort",
                "When comparisons are far more expensive than moves",
                "Reduces comparisons to O(n log n)",
                "Still O(n²) element moves, so wall-clock rarely improves",
            ),
            Variant(
                "Shell sort",
                "As a genuine general-purpose improvement",
                "Pre-sorts distant elements with gaps, reaching about O(n^1.3)",
                "Performance depends heavily on the gap sequence chosen",
            ),
        ],
        optimisations=[
            "Shift elements rather than swapping — one write per move instead of three.",
            "Use binary search to find the insertion point when comparisons are costly.",
            "Use it as the base case of merge sort or quicksort below ~32 elements.",
        ],
        real_world=[
            "The base case inside Timsort, which is Python's and Java's standard sort.",
            "The base case inside introsort, which is C++'s std::sort.",
            "Online sorting — maintaining order as elements arrive one at a time.",
        ],
        pitfalls=[
            "Using swaps instead of shifts triples the number of writes.",
            "Comparing with `>=` instead of `>` in the shift loop destroys stability.",
            "Forgetting the j > 0 guard walks off the front of the array.",
        ],
        interview=[
            "Why do production sorts fall back to insertion sort for small inputs?",
            "What input makes insertion sort run in linear time, and why?",
            "How does it relate to the number of inversions in the array?",
        ],
        papers=[
            {
                "title": "Timsort description (listsort.txt)",
                "authors": "T. Peters",
                "year": "2002",
                "note": "Explains the minimum-run design and why insertion sort is the base case.",
            },
            {
                "title": "Introspective Sorting and Selection Algorithms",
                "authors": "D. R. Musser",
                "year": "1997",
                "note": "Introsort; also uses insertion sort below a threshold.",
            },
        ],
        related=["bubble-sort", "merge-sort", "quick-sort"],
        hints=[
            "The first element is already a sorted list of length one. What about the second?",
            "For each new element, where does it belong relative to everything before it?",
            "Loop i from 1 to n-1. Compare data[i] leftwards while it is smaller than its neighbour.",
            "Shift larger elements one position right rather than swapping repeatedly.",
            "Stop when you reach index 0 or find an element that is not larger. Insert there.",
        ],
    ),
    AlgorithmEntry(
        slug="merge-sort",
        name="Merge Sort",
        category="sorting",
        tagline="Split in half, sort each half, then merge the two ordered halves.",
        overview=(
            "Merge sort splits the array down the middle, sorts each half recursively, and "
            "merges the two ordered halves into one. The merge is the whole trick: combining "
            "two sorted lists takes a single linear pass, because you only ever need to look "
            "at the front of each.\n\n"
            "It guarantees O(n log n) in every case — no adversarial input degrades it — and "
            "it is stable. Its cost is O(n) extra space, which is what rules it out where "
            "memory is tight and what makes it the natural choice for sorting data too large "
            "to fit in memory at all."
        ),
        how_it_works=[
            "If the range holds one element or fewer, it is already sorted.",
            "Split the range at its midpoint.",
            "Recursively sort the left half, then the right half.",
            "Merge: walk both halves, repeatedly taking the smaller front element.",
            "The merged result is written back over the original range.",
        ],
        history=(
            "Described by John von Neumann in 1945, which makes it one of the oldest "
            "algorithms designed specifically for a stored-program computer. The divide-and-"
            "conquer structure it demonstrated became a template for a large part of "
            "algorithm design that followed."
        ),
        invented="John von Neumann, 1945",
        best="O(n log n)",
        average="O(n log n)",
        worst="O(n log n) — the guarantee is the point",
        space="O(n)",
        stable=True,
        in_place=False,
        traced=A.merge_sort,
        demo_size=16,
        variants=[
            Variant(
                "Bottom-up (iterative)",
                "When recursion depth is a concern",
                "No call stack; merges runs of width 1, 2, 4, …",
                "Loses the natural recursive structure and is harder to read",
            ),
            Variant(
                "Natural merge sort",
                "When input is often partly ordered",
                "Detects existing runs, reaching O(n) on sorted input",
                "Run detection is wasted work on genuinely random data",
            ),
            Variant(
                "In-place merge",
                "When O(n) auxiliary space is unaffordable",
                "Reduces space to O(1) or O(log n)",
                "Substantially more complex and slower by a large constant",
            ),
            Variant(
                "External merge sort",
                "Data larger than memory",
                "Sorts chunks that fit in RAM, then k-way merges them from disk",
                "Dominated by I/O rather than comparisons",
            ),
        ],
        optimisations=[
            "Fall back to insertion sort for segments below ~32 elements.",
            "Skip the merge entirely when the last element of the left half is already ≤ the first of the right.",
            "Allocate the scratch buffer once and reuse it, instead of per merge.",
            "Alternate source and destination buffers to avoid copying back each pass.",
        ],
        real_world=[
            "Timsort — Python's sorted() and Java's Arrays.sort for objects — is a natural merge sort with run detection.",
            "External sorting of datasets larger than memory, in databases and log processing.",
            "Anywhere stability is required, such as sorting by one key after another.",
            "Parallel and distributed sorting, since the halves are independent until the merge.",
        ],
        pitfalls=[
            "Computing the midpoint as (lo + hi) / 2 can overflow in fixed-width integer languages; use lo + (hi - lo) / 2.",
            "Comparing with `<` instead of `<=` when taking from the left run breaks stability.",
            "Allocating a new buffer inside every merge call turns the constant factor into a problem.",
            "Forgetting to copy the remaining tail of whichever run is not exhausted.",
        ],
        interview=[
            "Why is merge sort preferred over quicksort for linked lists?",
            "How would you sort a file that does not fit in memory?",
            "Where exactly does stability come from in the merge step?",
            "Can merge sort be done in O(1) extra space, and what does that cost?",
        ],
        papers=[
            {
                "title": "First Draft of a Report on the EDVAC",
                "authors": "J. von Neumann",
                "year": "1945",
                "note": "The origin of the merge sort idea.",
            },
            {
                "title": "Timsort description (listsort.txt)",
                "authors": "T. Peters",
                "year": "2002",
                "note": "The production descendant: run detection, galloping, merge invariants.",
            },
            {
                "title": "Merge Strategies: from Merge Sort to TimSort",
                "authors": "N. Auger, C. Nicaud, C. Pivoteau",
                "year": "2015",
                "note": "Formal analysis of merge orderings and their cost.",
            },
        ],
        related=["quick-sort", "insertion-sort", "heap-sort"],
        hints=[
            "If someone handed you two already-sorted piles, how would you combine them into one?",
            "Combining two sorted piles needs only one pass — you always take the smaller of the two fronts.",
            "So: split the array in half, sort each half somehow, then merge. What sorts each half? The same function.",
            "Base case: a range of one element is already sorted. Otherwise split at mid = (lo + hi) // 2.",
            "Merge with two indices i and j into the two halves and one write index k, taking left[i] when left[i] <= right[j] — the <= is what keeps it stable.",
        ],
        # The merge step of this algorithm *is* the problem.
        solves=["merge-sorted-array"],
    ),
    AlgorithmEntry(
        slug="quick-sort",
        name="Quicksort",
        category="sorting",
        tagline="Pick a pivot, partition around it, recurse on both sides.",
        overview=(
            "Quicksort chooses a pivot, rearranges the array so everything smaller sits to "
            "its left and everything larger to its right, then recurses on the two sides. "
            "The pivot is in its final position after a single partition — no merge step is "
            "needed.\n\n"
            "It averages O(n log n) with a smaller constant than merge sort and sorts in "
            "place, which is why it or a hybrid of it is the default sort in most standard "
            "libraries. Its weakness is real: a poor pivot choice degrades it to O(n²), and "
            "on already-sorted input the naive version hits exactly that."
        ),
        how_it_works=[
            "Choose a pivot element from the range.",
            "Partition: move everything smaller than the pivot to its left, larger to its right.",
            "The pivot is now in its final sorted position.",
            "Recurse on the sub-range left of the pivot, then the one right of it.",
        ],
        history=(
            "Invented by Tony Hoare in 1959 while he was a visiting student in Moscow, "
            "working on machine translation — he needed to sort words to look them up in a "
            "dictionary. Published in 1961. Hoare later remarked that he had written the "
            "algorithm before he knew how to prove it correct."
        ),
        invented="C. A. R. Hoare, 1959 (published 1961)",
        best="O(n log n) — balanced partitions",
        average="O(n log n)",
        worst="O(n²) — every partition maximally unbalanced",
        space="O(log n) recursion stack",
        stable=False,
        in_place=True,
        traced=A.quick_sort,
        demo_size=18,
        variants=[
            Variant(
                "Lomuto partition",
                "Teaching, and simple implementations",
                "Short and easy to get right",
                "More swaps; degrades badly on arrays with many equal keys",
            ),
            Variant(
                "Hoare partition",
                "Production use",
                "Roughly three times fewer swaps than Lomuto",
                "The pivot does not end up in its final position, which surprises people",
            ),
            Variant(
                "Three-way partition (Dutch national flag)",
                "Many duplicate keys",
                "Groups equal elements together; linear on all-equal input",
                "Extra bookkeeping when duplicates are rare",
            ),
            Variant(
                "Introsort",
                "Standard libraries",
                "Switches to heapsort when recursion gets too deep, guaranteeing O(n log n)",
                "Three algorithms to implement instead of one",
            ),
        ],
        optimisations=[
            "Choose the pivot as the median of three (first, middle, last) to avoid the sorted-input worst case.",
            "Randomise the pivot so no fixed input is adversarial.",
            "Recurse into the smaller partition and loop on the larger — bounds stack depth to O(log n).",
            "Switch to insertion sort below ~16 elements.",
            "Use three-way partitioning when duplicate keys are expected.",
        ],
        real_world=[
            "C++'s std::sort is introsort — quicksort with a heapsort fallback.",
            "Quickselect, the same partition idea, finds the k-th smallest element in O(n) average time.",
            "Most language runtimes use a quicksort variant for primitive arrays where stability is not required.",
        ],
        pitfalls=[
            "Choosing the first or last element as pivot makes already-sorted input hit O(n²) — the most common real failure.",
            "Naive partitioning on arrays of all-equal keys is also quadratic; three-way partitioning fixes it.",
            "Recursing on both sides without tail-call handling can overflow the stack on adversarial input.",
            "It is not stable, so it is the wrong choice when equal keys must retain their order.",
        ],
        interview=[
            "Why is quicksort usually faster than merge sort despite the worse asymptotic bound?",
            "What input makes naive quicksort quadratic, and how do you defend against it?",
            "How would you find the k-th smallest element without fully sorting?",
            "How do you sort an array with only three distinct values in one pass?",
        ],
        papers=[
            {
                "title": "Algorithm 64: Quicksort",
                "authors": "C. A. R. Hoare",
                "year": "1961",
                "note": "The original publication, in Communications of the ACM.",
            },
            {
                "title": "Quicksort",
                "authors": "C. A. R. Hoare",
                "year": "1962",
                "note": "The fuller treatment, in The Computer Journal.",
            },
            {
                "title": "Implementing Quicksort Programs",
                "authors": "R. Sedgewick",
                "year": "1978",
                "note": "The practical engineering: median-of-three, small-case cutoff, loop structure.",
            },
            {
                "title": "Introspective Sorting and Selection Algorithms",
                "authors": "D. R. Musser",
                "year": "1997",
                "note": "Introsort — how standard libraries remove the quadratic worst case.",
            },
        ],
        related=["merge-sort", "heap-sort", "insertion-sort"],
        hints=[
            "If you could put just one element in its correct final position cheaply, what would that buy you?",
            "Pick any element as a pivot. Can you rearrange so smaller values are left of it and larger ones right?",
            "After partitioning, the pivot is final. The two sides are independent sub-problems — recurse.",
            "Lomuto: keep a boundary index; scan j across the range and swap any element smaller than the pivot to the boundary.",
            "Finally swap the pivot into the boundary position and return it as the split point.",
        ],
        # Quickselect — the same partition step — solves top-k without sorting.
        solves=["top-k-frequent-elements"],
    ),
    AlgorithmEntry(
        slug="heap-sort",
        name="Heap Sort",
        category="sorting",
        tagline="Build a heap, then repeatedly extract the maximum.",
        overview=(
            "Heap sort rearranges the array into a binary max-heap, then repeatedly swaps "
            "the root — the largest remaining element — to the end and restores the heap "
            "property on what is left.\n\n"
            "It is the only common sort that is simultaneously O(n log n) in the worst case "
            "and O(1) in space. It loses to quicksort in practice because its memory access "
            "pattern jumps around the array and defeats the CPU cache. Its guaranteed bound "
            "is why introsort uses it as a safety net."
        ),
        how_it_works=[
            "Treat the array as a complete binary tree: node i has children 2i+1 and 2i+2.",
            "Heapify: from the last internal node backwards, sift each node down into place.",
            "The root now holds the largest element. Swap it to the end of the array.",
            "Shrink the heap by one and sift the new root down.",
            "Repeat until the heap holds one element.",
        ],
        history=(
            "Invented by J. W. J. Williams in 1964, who introduced the heap data structure "
            "in the same paper. Robert Floyd improved the construction phase in the same "
            "year, showing that a heap can be built bottom-up in O(n) rather than "
            "O(n log n) — a result that surprises people the first time they meet it."
        ),
        invented="J. W. J. Williams, 1964; heap construction improved by R. W. Floyd, 1964",
        best="O(n log n)",
        average="O(n log n)",
        worst="O(n log n)",
        space="O(1)",
        stable=False,
        in_place=True,
        traced=A.heap_sort,
        demo_size=18,
        variants=[
            Variant(
                "Bottom-up heapify (Floyd)",
                "Always, for the build phase",
                "Builds the heap in O(n) instead of O(n log n)",
                "Slightly less obvious than inserting one at a time",
            ),
            Variant(
                "Min-heap variant",
                "Descending order, or priority queues",
                "Same structure with the comparison reversed",
                "None — it is the same algorithm",
            ),
            Variant(
                "d-ary heap",
                "When sift-down dominates",
                "Shallower tree, fewer levels to descend",
                "More comparisons per level",
            ),
        ],
        optimisations=[
            "Build the heap bottom-up: O(n) rather than n insertions at O(log n) each.",
            "Sift down rather than up during construction — most nodes are near the leaves.",
            "For a d-ary heap, choosing d = 4 often improves cache behaviour measurably.",
        ],
        real_world=[
            "The fallback inside introsort, guaranteeing C++'s std::sort never goes quadratic.",
            "Priority queues — the heap structure itself matters far more than the sort.",
            "Embedded and real-time systems, where the O(1) space and hard worst-case bound both matter.",
            "Selecting the top k elements from a large stream.",
        ],
        pitfalls=[
            "Off-by-one errors in child indices: for zero-based arrays the children of i are 2i+1 and 2i+2.",
            "Starting the build from index 0 instead of n//2 - 1 does unnecessary work and can be wrong.",
            "Forgetting to shrink the heap bound after each extraction re-sorts settled elements.",
        ],
        interview=[
            "Why is building a heap O(n) rather than O(n log n)?",
            "Why is heap sort usually slower than quicksort despite a better worst case?",
            "How would you find the k largest elements in a stream of unknown length?",
        ],
        papers=[
            {
                "title": "Algorithm 232: Heapsort",
                "authors": "J. W. J. Williams",
                "year": "1964",
                "note": "The original, in Communications of the ACM.",
            },
            {
                "title": "Algorithm 245: Treesort 3",
                "authors": "R. W. Floyd",
                "year": "1964",
                "note": "The linear-time bottom-up heap construction.",
            },
        ],
        related=["quick-sort", "merge-sort", "selection-sort"],
        hints=[
            "If you had a structure that could hand you the largest remaining element cheaply, how would you sort?",
            "A binary max-heap gives you the maximum at the root in O(1), and restores itself in O(log n).",
            "An array can *be* the heap: node i has children at 2i+1 and 2i+2. No pointers needed.",
            "Build phase: for i from n//2 - 1 down to 0, sift node i down until it is larger than both children.",
            "Sort phase: swap the root with the last heap element, shrink the heap by one, sift the new root down.",
        ],
        solves=["top-k-frequent-elements"],
    ),
    AlgorithmEntry(
        slug="counting-sort",
        name="Counting Sort",
        category="sorting",
        tagline="Tally how often each value occurs, then write them back in order.",
        overview=(
            "Counting sort does not compare elements at all. It counts how many times each "
            "value occurs, then walks the tally in order and writes each value out the right "
            "number of times. That sidesteps the Ω(n log n) comparison lower bound entirely, "
            "because it never performs a comparison to sidestep.\n\n"
            "The catch is in the assumption: it needs keys drawn from a bounded range of "
            "integers. Cost is O(n + k) for a range of size k, so it is superb when k is "
            "comparable to n and useless when the range is enormous."
        ),
        how_it_works=[
            "Find the smallest and largest values to size the tally array.",
            "Count how many times each value occurs.",
            "Walk the tally from lowest value to highest.",
            "Write each value back into the array, as many times as it was counted.",
        ],
        history=(
            "Attributed to Harold H. Seward in 1954. It is the foundation of radix sort, "
            "which applies counting sort digit by digit to extend the idea to keys far "
            "larger than any tally array could hold."
        ),
        invented="Harold H. Seward, 1954",
        best="O(n + k)",
        average="O(n + k)",
        worst="O(n + k)",
        space="O(k)",
        stable=True,
        in_place=False,
        traced=A.counting_sort,
        demo_shape="few-unique",
        demo_size=22,
        variants=[
            Variant(
                "Stable counting sort with prefix sums",
                "When sorting records by a key, not bare integers",
                "Preserves original order of equal keys — required for radix sort",
                "Needs a second array and a prefix-sum pass",
            ),
            Variant(
                "Radix sort",
                "Large integer or string keys",
                "Applies counting sort per digit, handling huge key ranges",
                "Several passes; needs a stable inner sort",
            ),
            Variant(
                "Bucket sort",
                "Uniformly distributed real values",
                "Distributes into buckets, then sorts each",
                "Degrades badly if the distribution is skewed",
            ),
        ],
        optimisations=[
            "Offset by the minimum value so the tally array is only as large as the actual range.",
            "Use prefix sums over the counts to place elements directly and keep the sort stable.",
            "Skip the pass entirely when max - min exceeds some multiple of n — it is the wrong tool there.",
        ],
        real_world=[
            "The inner loop of radix sort, which sorts integers and fixed-length strings.",
            "Sorting ages, scores, pixel intensities, or any small bounded key.",
            "Suffix array construction, where counting sort keeps the overall cost linear.",
        ],
        pitfalls=[
            "Negative values break a naive tally index; offset by the minimum.",
            "A huge key range allocates an enormous array — check max - min before committing.",
            "The naive write-back version is not stable, which silently breaks radix sort built on it.",
        ],
        interview=[
            "How does counting sort beat the O(n log n) comparison lower bound?",
            "When would counting sort be a bad choice despite linear time?",
            "Why does radix sort require its inner sort to be stable?",
        ],
        papers=[
            {
                "title": "Information Sorting in the Application of Electronic Digital Computers to Business Operations",
                "authors": "H. H. Seward",
                "year": "1954",
                "note": "MIT master's thesis; the origin of counting and radix sorting.",
            },
            {
                "title": "The Art of Computer Programming, Vol. 3: Sorting and Searching",
                "authors": "D. E. Knuth",
                "year": "1973",
                "note": "Section 5.2 covers distribution sorting and the lower-bound argument.",
            },
        ],
        related=["merge-sort", "quick-sort"],
        hints=[
            "What if you never compared two elements at all — could you still sort?",
            "If you knew every value was between 0 and 100, what could you record in one pass?",
            "Count occurrences of each value into a tally array indexed by the value itself.",
            "Then walk the tally from lowest to highest, writing each value out count-many times.",
            "Offset by the minimum so negative values work, and size the tally as max - min + 1.",
        ],
        # Bucketing by frequency is counting sort applied to the count itself.
        solves=["top-k-frequent-elements"],
    ),
    AlgorithmEntry(
        slug="binary-search",
        name="Binary Search",
        category="searching",
        tagline="Halve the search space with every comparison.",
        overview=(
            "Binary search repeatedly examines the middle of the remaining range. If the "
            "target is smaller it discards the upper half, if larger the lower half. Each "
            "comparison eliminates half of what is left, so a million elements are searched "
            "in twenty steps.\n\n"
            "It is the standard example of an algorithm that is easy to describe and "
            "notoriously easy to get wrong. Bentley reported that when he set it as an "
            "exercise to professional programmers, roughly 90% produced buggy versions — "
            "and the version in Java's standard library carried an overflow bug undetected "
            "for nine years."
        ),
        how_it_works=[
            "Maintain a window with a low and high bound, initially the whole array.",
            "Look at the element in the middle of the window.",
            "If it equals the target, you are done.",
            "If it is smaller than the target, discard it and everything below it.",
            "If it is larger, discard it and everything above it.",
            "Repeat until the window is empty.",
        ],
        history=(
            "The idea appears as early as 1946 in John Mauchly's work, but a correct "
            "implementation handling arrays of arbitrary size was not published until "
            "1962. Jon Bentley's Programming Pearls made its difficulty famous. In 2006 "
            "Joshua Bloch documented that the binary search in the Java standard library — "
            "and the one in his own book — computed the midpoint as (low + high) / 2, which "
            "overflows for arrays larger than 2³⁰ elements. It had been there since 1997."
        ),
        invented="J. Mauchly, 1946; first correct general implementation published 1962",
        best="O(1) — the target is the first midpoint",
        average="O(log n)",
        worst="O(log n)",
        space="O(1) iterative, O(log n) recursive",
        traced=A.binary_search,
        trace_kwargs={"target": None},  # filled in from the demo data
        demo_shape="sorted",
        demo_size=24,
        variants=[
            Variant(
                "Iterative",
                "Almost always",
                "Constant space, no call overhead",
                "Slightly more fiddly bound updates",
            ),
            Variant(
                "Recursive",
                "Teaching",
                "Mirrors the description directly",
                "O(log n) stack for no benefit",
            ),
            Variant(
                "Lower bound / upper bound",
                "Duplicates present, or insertion points needed",
                "Finds the first or last matching position, not just any",
                "The loop invariant is subtler and easier to get wrong",
            ),
            Variant(
                "Binary search on the answer",
                "Optimisation problems with a monotone predicate",
                "Turns 'find the smallest x that works' into a search",
                "Requires proving the predicate is actually monotone",
            ),
        ],
        optimisations=[
            "Compute the midpoint as lo + (hi - lo) // 2 to avoid integer overflow.",
            "Use a branchless or single-comparison loop when the compiler can predict poorly.",
            "For repeated searches over small arrays, linear scan may win on cache behaviour alone.",
        ],
        real_world=[
            "Database index lookups over sorted B-tree pages.",
            "git bisect, which binary searches commit history for the change that broke something.",
            "Finding insertion points to keep a sorted list sorted — Python's bisect module.",
            "Binary search on the answer, ubiquitous in competitive programming and scheduling.",
        ],
        pitfalls=[
            "(lo + hi) // 2 overflows in fixed-width integer languages — the Java standard library bug.",
            "Using while lo < hi versus lo <= hi changes which elements are ever examined; mixing them up causes infinite loops or missed matches.",
            "Updating hi = mid instead of mid - 1 (or vice versa) is the classic infinite loop.",
            "It requires sorted input. Applying it to unsorted data fails silently rather than loudly.",
        ],
        interview=[
            "Write binary search without using a debugger, then justify each bound update.",
            "How do you find the first occurrence of a value that appears many times?",
            "How would you search a sorted array that has been rotated at an unknown point?",
            "What is the overflow bug, and why did it survive nine years in a standard library?",
        ],
        papers=[
            {
                "title": "Programming Pearls: Writing Correct Programs",
                "authors": "J. Bentley",
                "year": "1983",
                "note": "The binary search correctness argument, and the report that most programmers get it wrong.",
            },
            {
                "title": "Extra, Extra — Read All About It: Nearly All Binary Searches and Mergesorts Are Broken",
                "authors": "J. Bloch",
                "year": "2006",
                "note": "The midpoint overflow bug in the Java standard library.",
            },
        ],
        related=["linear-search", "merge-sort"],
        hints=[
            "The array is sorted. What does comparing against the middle element tell you about everything else?",
            "One comparison should let you throw away half the array. Which half, and why?",
            "Keep two bounds, lo and hi. Look at mid = lo + (hi - lo) // 2.",
            "If data[mid] < target, the answer must be above mid, so lo = mid + 1. Otherwise hi = mid - 1.",
            "Loop while lo <= hi. If you exit the loop, the target is not present.",
        ],
        solves=[],
    ),
    AlgorithmEntry(
        slug="linear-search",
        name="Linear Search",
        category="searching",
        tagline="Look at everything until you find it.",
        overview=(
            "Linear search examines each element in turn until it finds the target or runs "
            "out of array. It is the baseline every other search is measured against.\n\n"
            "It is worth understanding properly rather than dismissing: it makes no "
            "assumptions at all — no sorted order, no index, no preprocessing — and on small "
            "or cache-resident arrays it frequently beats binary search in wall-clock time, "
            "because sequential memory access is enormously faster than jumping around."
        ),
        how_it_works=[
            "Start at the first element.",
            "Compare it with the target.",
            "If it matches, return the index.",
            "Otherwise move to the next and repeat.",
            "If you reach the end, the target is absent.",
        ],
        history=(
            "The most basic search there is, with no meaningful attribution. Its continued "
            "relevance is a cache-behaviour result rather than a historical one: modern "
            "CPUs prefetch sequential memory so effectively that scanning a small array can "
            "outperform an asymptotically superior search that jumps."
        ),
        invented="No attribution — the obvious method",
        best="O(1) — the target is first",
        average="O(n)",
        worst="O(n)",
        space="O(1)",
        traced=A.linear_search,
        trace_kwargs={"target": None},
        demo_shape="shuffled",
        demo_size=20,
        variants=[
            Variant(
                "Sentinel search",
                "Very hot loops",
                "Places the target at the end to remove the bounds check",
                "Mutates the array; saves little on modern hardware",
            ),
            Variant(
                "Early exit on sorted data",
                "Sorted input, target likely absent",
                "Stops once elements exceed the target",
                "Still O(n); binary search dominates it",
            ),
        ],
        optimisations=[
            "Return immediately on the first match rather than scanning the whole array.",
            "Search sequentially in memory order; do not stride if you can avoid it.",
            "For small arrays, prefer this to binary search — the cache behaviour usually wins.",
        ],
        real_world=[
            "Searching unsorted data, where nothing else applies.",
            "Small collections, where the constant factor beats any smarter method.",
            "The fallback inside hash table buckets after a collision.",
        ],
        pitfalls=[
            "Returning a boolean when the caller needs the index.",
            "Continuing the scan after a match when only the first occurrence is wanted.",
        ],
        interview=[
            "When is linear search genuinely faster than binary search?",
            "How would you search an unsorted array for the k-th largest element?",
        ],
        papers=[],
        related=["binary-search"],
        hints=[
            "You have no guarantees about order. What can you actually rule out without looking?",
            "Nothing — so every element may need examining.",
            "Loop i from 0 to n-1 and compare data[i] with the target.",
            "Return i on the first match.",
            "If the loop finishes, return -1 to signal absence.",
        ],
    ),
    AlgorithmEntry(
        slug="two-sum-sorted",
        name="Two Pointers",
        category="two-pointers",
        tagline="Walk inward from both ends, using order to rule out whole regions.",
        overview=(
            "Given a sorted array, two pointers start at the ends and move inward. If the "
            "pair sums to too little, only a larger left value can help, so the left pointer "
            "advances. If it sums to too much, the right pointer retreats.\n\n"
            "Each step eliminates an entire row or column of the pair space, which is why a "
            "quadratic search collapses to linear. The technique generalises far beyond this "
            "one problem: 3Sum, container-with-most-water, palindrome checks and merging all "
            "rest on the same observation."
        ),
        how_it_works=[
            "Place one pointer at the start and one at the end.",
            "Compute the sum of the two elements they point at.",
            "If it equals the target, you are done.",
            "If it is too small, advance the left pointer — nothing smaller can help.",
            "If it is too large, retreat the right pointer.",
            "Stop when the pointers meet.",
        ],
        history=(
            "The two-pointer technique has no single origin; it emerges naturally from the "
            "structure of sorted data and appears throughout the classical literature on "
            "merging and searching. Its modern prominence comes from competitive programming "
            "and technical interviews, where it is the canonical way to turn a quadratic "
            "scan into a linear one."
        ),
        invented="No single attribution — a consequence of sorted structure",
        best="O(1)",
        average="O(n)",
        worst="O(n)",
        space="O(1)",
        traced=A.two_sum_sorted,
        trace_kwargs={"target": None},
        demo_shape="sorted",
        demo_size=18,
        variants=[
            Variant(
                "Opposite ends, converging",
                "Sorted arrays, pair-finding",
                "Linear time, constant space",
                "Requires sorted input",
            ),
            Variant(
                "Same direction (fast and slow)",
                "Cycle detection, in-place filtering",
                "Detects cycles in O(1) space — Floyd's algorithm",
                "A different mental model from the converging form",
            ),
            Variant(
                "Sliding window",
                "Contiguous subarrays with a constraint",
                "Both pointers move forward only; each element enters and leaves once",
                "Needs the constraint to be monotone in the window",
            ),
        ],
        optimisations=[
            "Skip duplicate values after a match when distinct pairs are required.",
            "Exit early once the remaining range cannot possibly reach the target.",
        ],
        real_world=[
            "The merge step of merge sort is two pointers over two arrays.",
            "Palindrome checking, in-place reversal, and array partitioning.",
            "Floyd's cycle detection, which finds loops in linked lists in constant space.",
            "Interval and scheduling problems after sorting by start time.",
        ],
        pitfalls=[
            "Applying it to unsorted input — the whole justification disappears.",
            "Using `while lo <= hi` when an element must not pair with itself.",
            "Forgetting to skip duplicates, producing the same pair repeatedly.",
        ],
        interview=[
            "Why does moving the left pointer lose nothing when the sum is too small?",
            "How does 3Sum reduce to this technique?",
            "How would you detect a cycle in a linked list using O(1) space?",
        ],
        papers=[
            {
                "title": "Programming Pearls: Algorithm Design Techniques",
                "authors": "J. Bentley",
                "year": "1984",
                "note": "The general pattern of collapsing quadratic searches using structure.",
            }
        ],
        related=["binary-search", "merge-sort"],
        hints=[
            "The array is sorted. If the two ends sum to too little, could any pair involving the left element work?",
            "No — the right element is already the largest available. So the left element can be discarded entirely.",
            "Place lo at 0 and hi at n-1. Compute data[lo] + data[hi].",
            "If the sum is below the target, lo += 1. If above, hi -= 1.",
            "Stop when lo >= hi. Each step removes one element, so this is linear.",
        ],
        solves=["two-sum-ii", "3sum", "container-with-most-water", "trapping-rain-water"],
    ),
    AlgorithmEntry(
        slug="max-subarray",
        name="Kadane's Algorithm",
        category="arrays",
        tagline="One pass, one accumulator: the largest contiguous sum.",
        overview=(
            "Kadane's algorithm finds the contiguous subarray with the largest sum in a "
            "single pass. At each position it asks one question: is it better to extend the "
            "run I am on, or to abandon it and start fresh here?\n\n"
            "That question needs only one number carried forward, which is why an apparently "
            "two-dimensional search over all start and end pairs collapses to a linear scan. "
            "It is the canonical example of the insight that a whole prefix can sometimes be "
            "summarised by a single scalar."
        ),
        how_it_works=[
            "Start a running sum at the first element.",
            "At each new element, choose: extend the current run, or restart from here.",
            "Restarting is better exactly when the running sum has gone negative.",
            "Track the best sum ever seen alongside the running one.",
        ],
        history=(
            "The problem was posed by Ulf Grenander in 1977 in the context of pattern "
            "recognition in digitised images. Michael Shamos found an O(n log n) "
            "divide-and-conquer solution overnight; Jay Kadane produced the linear-time "
            "algorithm within minutes of hearing the problem. Bentley published the story in "
            "Programming Pearls, and it became the standard illustration that algorithm "
            "design beats micro-optimisation."
        ),
        invented="Jay Kadane, 1977 (problem posed by Ulf Grenander)",
        best="O(n)",
        average="O(n)",
        worst="O(n)",
        space="O(1)",
        traced=A.max_subarray,
        demo_shape="mixed",
        demo_size=20,
        variants=[
            Variant(
                "Tracking indices",
                "When you need the subarray, not just its sum",
                "Returns the actual range",
                "A little more bookkeeping",
            ),
            Variant(
                "Allowing empty subarrays",
                "When the answer may legitimately be zero",
                "Handles all-negative input gracefully",
                "Changes the answer for all-negative input — decide deliberately",
            ),
            Variant(
                "2D version",
                "Maximum-sum rectangle in a matrix",
                "Applies Kadane per column-pair, giving O(n³) rather than O(n⁴)",
                "Substantially more involved",
            ),
        ],
        optimisations=[
            "Fold the two comparisons into one branch — the running sum only resets when it is negative.",
            "Track start and end indices only when the best is actually improved.",
        ],
        real_world=[
            "Finding the best-performing window in a time series — trading, monitoring, analytics.",
            "Image processing: the maximum-sum rectangle problem it was originally posed for.",
            "Genomic sequence analysis, locating regions of maximal score.",
        ],
        pitfalls=[
            "Initialising the best sum to 0 gives the wrong answer for an all-negative array.",
            "Resetting the run to 0 rather than to the current element, which skips elements.",
            "Confusing 'maximum subarray' with 'maximum subsequence' — the former must be contiguous.",
        ],
        interview=[
            "How would you also return the indices of the best subarray?",
            "What changes if the array is all negative?",
            "How would you extend this to find the maximum-sum rectangle in a matrix?",
            "How does the divide-and-conquer solution work, and why is it worse?",
        ],
        papers=[
            {
                "title": "Programming Pearls: Algorithm Design Techniques",
                "authors": "J. Bentley",
                "year": "1984",
                "note": "The origin story and the four solutions, from cubic to linear.",
            }
        ],
        related=["two-sum-sorted"],
        hints=[
            "Think about the best subarray that ends exactly at position j. What does it depend on?",
            "Only on the best subarray ending at j-1 — if that sum was negative, it is worth abandoning.",
            "Carry a running sum. At each element, either extend it or restart from the current element.",
            "Restart when running + value < value, which is exactly when running is negative.",
            "Track the maximum running sum ever seen; that is the answer.",
        ],
        # Best-time-to-buy is Kadane's over the sequence of daily differences.
        solves=["best-time-to-buy-and-sell-stock"],
    ),
]


ALGORITHMS: dict[str, AlgorithmEntry] = {entry.slug: entry for entry in ENTRIES}


def get_algorithm(slug: str) -> Optional[AlgorithmEntry]:
    return ALGORITHMS.get(slug)


def categories() -> dict[str, list[AlgorithmEntry]]:
    grouped: dict[str, list[AlgorithmEntry]] = {}
    for entry in ENTRIES:
        grouped.setdefault(entry.category, []).append(entry)
    return grouped


def search_algorithms(query: str = "", category: Sequence[str] = ()) -> list[AlgorithmEntry]:
    text = (query or "").strip().lower()
    out = []
    for entry in ENTRIES:
        if category and entry.category not in category:
            continue
        if text and text not in f"{entry.name} {entry.slug} {entry.tagline}".lower():
            continue
        out.append(entry)
    return out

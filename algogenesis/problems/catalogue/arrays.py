"""Arrays & hashing.

Every statement here is written from scratch. Instance generators are built so
the answer is well defined and the brute force is genuinely the slow way.
"""

from __future__ import annotations

import random
from typing import Any

from ..base import Approach, Problem, register

# Size sweeps are chosen by what the BRUTE FORCE can survive, not the optimal
# solution — both run on every instance, so the slow one sets the ceiling.
STEEP = (150, 300, 600, 1200)  # brute is worse than quadratic
QUAD = (300, 600, 1200, 2400)  # brute is quadratic with a cheap inner step
QUAD_HEAVY = (200, 400, 800, 1600)  # quadratic with sorting or similar inside
LINEAR = (2000, 8000, 32000, 128000)  # brute is near-linear


# ---------------------------------------------------------------------------
# 1. Two Sum
# ---------------------------------------------------------------------------


def _two_sum_instance(size: int, seed: int) -> dict[str, Any]:
    rng = random.Random(seed)
    n = max(5, size)
    # Small distinct filler, plus two large values whose sum no other pair can
    # reach — so the answer is provably unique.
    ceiling = 10 * n
    filler = rng.sample(range(1, ceiling), n - 3)
    a, b = ceiling * 10 + 1, ceiling * 10 + 3
    target = a + b

    # A deliberate trap. `target` is even, so the array also carries the value
    # target/2 exactly once. A solution that lets an element pair with itself
    # (the classic `for j in range(len(nums))` bug) will return that index
    # twice and be caught. Because target/2 appears only once, the genuine
    # answer is still unique.
    trap = target // 2
    body = filler + [trap]
    rng.shuffle(body)
    # The answering pair goes at the end, deterministically. A scanning
    # solution short-circuits as soon as it finds the pair, so a randomly
    # placed answer makes runtime depend on luck rather than on n — timings
    # come out non-monotonic and no growth curve can be read from them. Fixing
    # the position measures the worst case and measures it consistently.
    return {"nums": body + [a, b], "target": target}


def _two_sum_reference(instance: dict[str, Any]) -> list[int]:
    seen: dict[int, int] = {}
    for index, value in enumerate(instance["nums"]):
        need = instance["target"] - value
        if need in seen:
            return sorted([seen[need], index])
        seen[value] = index
    return []


register(
    Problem(
        id=1,
        slug="two-sum",
        title="Two Sum",
        difficulty="Easy",
        family="array",
        tags=("array", "hash-table"),
        statement=(
            "Given a list of integers and a target value, return the indices of the two "
            "entries that add up to the target. Exactly one such pair exists, and an "
            "element may not be paired with itself."
        ),
        entry="twoSum",
        args=("nums", "target"),
        signature="twoSum(self, nums: List[int], target: int) -> List[int]",
        scale_note=(
            "n is the length of nums. The answering pair sits at the end, so scanning "
            "solutions are measured on their worst case rather than on where the answer "
            "happened to land."
        ),
        instance_fn=_two_sum_instance,
        reference_fn=_two_sum_reference,
        sizes=QUAD,
        compare=lambda got, want: sorted(got or []) == sorted(want or []),
        brute_source='''
def solve(instance):
    nums, target = instance["nums"], instance["target"]
    for i in range(len(nums)):
        for j in range(i + 1, len(nums)):
            if nums[i] + nums[j] == target:
                return [i, j]
    return []
''',
        optimal_source='''
def solve(instance):
    nums, target = instance["nums"], instance["target"]
    seen = {}
    for i, value in enumerate(nums):
        need = target - value
        if need in seen:
            return [seen[need], i]
        seen[value] = i
    return []
''',
        approaches=[
            Approach("Nested loops", "O(n²)", "O(1)", "Check every pair. Correct, and quadratic."),
            Approach(
                "Sort then two pointers",
                "O(n log n)",
                "O(n)",
                "Sorting loses the original indices, so they must be carried alongside.",
            ),
            Approach(
                "One-pass hash map",
                "O(n)",
                "O(n)",
                "Ask for the complement before inserting the current value — one traversal.",
                optimal=True,
            ),
        ],
        hints=(
            "You are asked for the *complement* of each value. What structure answers "
            "'have I seen x?' in constant time?",
        ),
    )
)


# ---------------------------------------------------------------------------
# 217. Contains Duplicate
# ---------------------------------------------------------------------------


def _contains_dup_instance(size: int, seed: int) -> dict[str, Any]:
    rng = random.Random(seed)
    n = max(4, size)
    nums = rng.sample(range(n * 6), n)
    if rng.random() < 0.5:  # half the instances genuinely contain a duplicate
        nums[rng.randrange(n)] = nums[rng.randrange(n)]
    return {"nums": nums}


def _contains_dup_reference(instance: dict[str, Any]) -> bool:
    nums = instance["nums"]
    return len(set(nums)) != len(nums)


register(
    Problem(
        id=217,
        slug="contains-duplicate",
        title="Contains Duplicate",
        difficulty="Easy",
        family="array",
        tags=("array", "hash-table", "sorting"),
        statement=(
            "Return true if any value occurs more than once in the list, and false if "
            "every element is distinct."
        ),
        entry="containsDuplicate",
        args=("nums",),
        signature="containsDuplicate(self, nums: List[int]) -> bool",
        scale_note="n is the length of nums.",
        instance_fn=_contains_dup_instance,
        reference_fn=_contains_dup_reference,
        sizes=QUAD,
        brute_source='''
def solve(instance):
    nums = instance["nums"]
    for i in range(len(nums)):
        for j in range(i + 1, len(nums)):
            if nums[i] == nums[j]:
                return True
    return False
''',
        optimal_source='''
def solve(instance):
    nums = instance["nums"]
    seen = set()
    for value in nums:
        if value in seen:
            return True
        seen.add(value)
    return False
''',
        approaches=[
            Approach("Nested loops", "O(n²)", "O(1)", "Compare every pair."),
            Approach("Sort and scan neighbours", "O(n log n)", "O(1)", "Duplicates become adjacent."),
            Approach(
                "Hash set",
                "O(n)",
                "O(n)",
                "Return the moment a value is seen twice — often well before the end.",
                optimal=True,
            ),
        ],
    )
)


# ---------------------------------------------------------------------------
# 242. Valid Anagram
# ---------------------------------------------------------------------------


def _anagram_instance(size: int, seed: int) -> dict[str, Any]:
    rng = random.Random(seed)
    n = max(4, size)
    s = "".join(rng.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(n))
    letters = list(s)
    rng.shuffle(letters)
    t = "".join(letters)
    if rng.random() < 0.4:  # perturb some instances so the answer is not always true
        index = rng.randrange(n)
        t = t[:index] + rng.choice("abcdefghijklmnopqrstuvwxyz") + t[index + 1 :]
    return {"s": s, "t": t}


def _anagram_reference(instance: dict[str, Any]) -> bool:
    return sorted(instance["s"]) == sorted(instance["t"])


register(
    Problem(
        id=242,
        slug="valid-anagram",
        title="Valid Anagram",
        difficulty="Easy",
        family="array",
        tags=("hash-table", "string", "sorting"),
        statement=(
            "Given two strings, decide whether the second is a rearrangement of the "
            "first — the same letters, each used the same number of times."
        ),
        entry="isAnagram",
        args=("s", "t"),
        signature="isAnagram(self, s: str, t: str) -> bool",
        scale_note="n is the length of each string.",
        instance_fn=_anagram_instance,
        reference_fn=_anagram_reference,
        sizes=QUAD,
        brute_source='''
def solve(instance):
    s, t = instance["s"], instance["t"]
    if len(s) != len(t):
        return False
    remaining = list(t)
    for ch in s:
        found = -1
        for i in range(len(remaining)):
            if remaining[i] == ch:
                found = i
                break
        if found < 0:
            return False
        remaining.pop(found)
    return True
''',
        optimal_source='''
def solve(instance):
    s, t = instance["s"], instance["t"]
    if len(s) != len(t):
        return False
    counts = {}
    for ch in s:
        counts[ch] = counts.get(ch, 0) + 1
    for ch in t:
        if counts.get(ch, 0) == 0:
            return False
        counts[ch] -= 1
    return True
''',
        approaches=[
            Approach("Search and remove", "O(n²)", "O(n)", "Find each letter in the other string and delete it."),
            Approach("Sort both", "O(n log n)", "O(n)", "Anagrams share a sorted form."),
            Approach(
                "Character counts",
                "O(n)",
                "O(1)",
                "One tally per string. The alphabet is bounded, so the space is constant.",
                optimal=True,
            ),
        ],
    )
)


# ---------------------------------------------------------------------------
# 121. Best Time to Buy and Sell Stock
# ---------------------------------------------------------------------------


def _stock_instance(size: int, seed: int) -> dict[str, Any]:
    rng = random.Random(seed)
    n = max(4, size)
    price = rng.randint(50, 500)
    prices = []
    for _ in range(n):
        price = max(1, price + rng.randint(-20, 20))
        prices.append(price)
    return {"prices": prices}


def _stock_reference(instance: dict[str, Any]) -> int:
    best, lowest = 0, float("inf")
    for price in instance["prices"]:
        if price < lowest:
            lowest = price
        elif price - lowest > best:
            best = price - lowest
    return int(best)


register(
    Problem(
        id=121,
        slug="best-time-to-buy-and-sell-stock",
        title="Best Time to Buy and Sell Stock",
        difficulty="Easy",
        family="array",
        tags=("array", "dynamic-programming"),
        statement=(
            "Each entry is the price on one day. Choose a day to buy and a strictly "
            "later day to sell, and return the largest profit available. If no pair "
            "yields a profit, return 0."
        ),
        entry="maxProfit",
        args=("prices",),
        signature="maxProfit(self, prices: List[int]) -> int",
        scale_note="n is the number of days.",
        instance_fn=_stock_instance,
        reference_fn=_stock_reference,
        sizes=QUAD,
        brute_source='''
def solve(instance):
    prices = instance["prices"]
    best = 0
    for i in range(len(prices)):
        for j in range(i + 1, len(prices)):
            profit = prices[j] - prices[i]
            if profit > best:
                best = profit
    return best
''',
        optimal_source='''
def solve(instance):
    prices = instance["prices"]
    best = 0
    lowest = float("inf")
    for price in prices:
        if price < lowest:
            lowest = price
        elif price - lowest > best:
            best = price - lowest
    return best
''',
        approaches=[
            Approach("Every pair", "O(n²)", "O(1)", "Try all buy/sell days."),
            Approach(
                "Running minimum",
                "O(n)",
                "O(1)",
                "The best sale on day j only needs the cheapest day before j — a single scalar.",
                optimal=True,
            ),
        ],
        hints=("What is the only thing about the past that day j actually needs to know?",),
    )
)


# ---------------------------------------------------------------------------
# 238. Product of Array Except Self
# ---------------------------------------------------------------------------


def _product_instance(size: int, seed: int) -> dict[str, Any]:
    rng = random.Random(seed)
    n = max(4, size)
    # Keep values small and mostly ±1..3 so the products stay manageable, and
    # include a couple of zeros because they are the interesting case.
    nums = [rng.choice([-3, -2, -1, 1, 2, 3]) for _ in range(n)]
    if rng.random() < 0.4:
        nums[rng.randrange(n)] = 0
    return {"nums": nums}


def _product_reference(instance: dict[str, Any]) -> list[int]:
    nums = instance["nums"]
    n = len(nums)
    out = [1] * n
    running = 1
    for i in range(n):
        out[i] = running
        running *= nums[i]
    running = 1
    for i in range(n - 1, -1, -1):
        out[i] *= running
        running *= nums[i]
    return out


register(
    Problem(
        id=238,
        slug="product-of-array-except-self",
        title="Product of Array Except Self",
        difficulty="Medium",
        family="array",
        tags=("array", "prefix-sum"),
        statement=(
            "Return a list in which each position holds the product of every element "
            "except the one at that position. Division is not allowed."
        ),
        entry="productExceptSelf",
        args=("nums",),
        signature="productExceptSelf(self, nums: List[int]) -> List[int]",
        scale_note="n is the length of nums.",
        instance_fn=_product_instance,
        reference_fn=_product_reference,
        sizes=QUAD,
        brute_source='''
def solve(instance):
    nums = instance["nums"]
    n = len(nums)
    out = []
    for i in range(n):
        product = 1
        for j in range(n):
            if i != j:
                product *= nums[j]
        out.append(product)
    return out
''',
        optimal_source='''
def solve(instance):
    nums = instance["nums"]
    n = len(nums)
    out = [1] * n
    running = 1
    for i in range(n):
        out[i] = running
        running *= nums[i]
    running = 1
    for i in range(n - 1, -1, -1):
        out[i] *= running
        running *= nums[i]
    return out
''',
        approaches=[
            Approach("Recompute each product", "O(n²)", "O(1)", "Multiply the other n-1 values for every position."),
            Approach(
                "Divide the total product",
                "O(n)",
                "O(1)",
                "Forbidden by the statement, and it breaks on zeros anyway.",
            ),
            Approach(
                "Prefix and suffix passes",
                "O(n)",
                "O(1) extra",
                "Everything to the left, then everything to the right, accumulated into the output.",
                optimal=True,
            ),
        ],
    )
)


# ---------------------------------------------------------------------------
# 128. Longest Consecutive Sequence
# ---------------------------------------------------------------------------


def _consecutive_instance(size: int, seed: int) -> dict[str, Any]:
    rng = random.Random(seed)
    n = max(4, size)
    nums: list[int] = []
    while len(nums) < n:
        start = rng.randrange(-n * 4, n * 4)
        run = rng.randint(1, max(2, n // 20))
        nums.extend(range(start, start + run))
    rng.shuffle(nums)
    return {"nums": nums[:n]}


def _consecutive_reference(instance: dict[str, Any]) -> int:
    values = set(instance["nums"])
    best = 0
    for value in values:
        if value - 1 in values:
            continue
        length = 1
        while value + length in values:
            length += 1
        best = max(best, length)
    return best


register(
    Problem(
        id=128,
        slug="longest-consecutive-sequence",
        title="Longest Consecutive Sequence",
        difficulty="Medium",
        family="array",
        tags=("array", "hash-table", "union-find"),
        statement=(
            "Find the length of the longest run of consecutive integers that appears "
            "in the list. The values need not be adjacent in the input, and the "
            "intended solution runs in linear time."
        ),
        entry="longestConsecutive",
        args=("nums",),
        signature="longestConsecutive(self, nums: List[int]) -> int",
        scale_note="n is the length of nums.",
        instance_fn=_consecutive_instance,
        reference_fn=_consecutive_reference,
        # The naive version does list membership inside a loop, so it is worse
        # than quadratic — the sweep has to stay small for it to finish at all.
        sizes=STEEP,
        brute_source='''
def solve(instance):
    nums = instance["nums"]
    best = 0
    for value in nums:
        length = 1
        nxt = value + 1
        while nxt in nums:      # list membership: linear every time
            length += 1
            nxt += 1
        if length > best:
            best = length
    return best
''',
        optimal_source='''
def solve(instance):
    values = set(instance["nums"])
    best = 0
    for value in values:
        if value - 1 in values:
            continue            # only start counting from a run's first element
        length = 1
        while value + length in values:
            length += 1
        if length > best:
            best = length
    return best
''',
        approaches=[
            Approach("Scan the list for each successor", "O(n³)", "O(1)", "Membership in a list is itself linear."),
            Approach("Sort then walk", "O(n log n)", "O(1)", "Consecutive runs become adjacent; watch for duplicates."),
            Approach(
                "Hash set, count only from run starts",
                "O(n)",
                "O(n)",
                "Skipping any value with a predecessor is what keeps the total linear.",
                optimal=True,
            ),
        ],
        hints=("Without the 'only start from a run start' check, the set solution is still quadratic.",),
    )
)


# ---------------------------------------------------------------------------
# 560. Subarray Sum Equals K
# ---------------------------------------------------------------------------


def _subarray_instance(size: int, seed: int) -> dict[str, Any]:
    rng = random.Random(seed)
    n = max(4, size)
    nums = [rng.randint(-4, 6) for _ in range(n)]
    return {"nums": nums, "k": rng.randint(-3, 8)}


def _subarray_reference(instance: dict[str, Any]) -> int:
    counts = {0: 1}
    running = 0
    total = 0
    for value in instance["nums"]:
        running += value
        total += counts.get(running - instance["k"], 0)
        counts[running] = counts.get(running, 0) + 1
    return total


register(
    Problem(
        id=560,
        slug="subarray-sum-equals-k",
        title="Subarray Sum Equals K",
        difficulty="Medium",
        family="array",
        tags=("array", "hash-table", "prefix-sum"),
        statement=(
            "Count how many contiguous, non-empty subarrays sum to exactly k. Values "
            "may be negative, so a sliding window does not apply."
        ),
        entry="subarraySum",
        args=("nums", "k"),
        signature="subarraySum(self, nums: List[int], k: int) -> int",
        scale_note="n is the length of nums.",
        instance_fn=_subarray_instance,
        reference_fn=_subarray_reference,
        sizes=QUAD,
        brute_source='''
def solve(instance):
    nums, k = instance["nums"], instance["k"]
    n = len(nums)
    total = 0
    for i in range(n):
        running = 0
        for j in range(i, n):
            running += nums[j]
            if running == k:
                total += 1
    return total
''',
        optimal_source='''
def solve(instance):
    nums, k = instance["nums"], instance["k"]
    counts = {0: 1}
    running = 0
    total = 0
    for value in nums:
        running += value
        total += counts.get(running - k, 0)
        counts[running] = counts.get(running, 0) + 1
    return total
''',
        approaches=[
            Approach("Every start and end", "O(n²)", "O(1)", "Accumulate sums from each starting index."),
            Approach(
                "Prefix sums in a hash map",
                "O(n)",
                "O(n)",
                "A subarray sums to k exactly when two prefix sums differ by k. Seed the map with {0: 1}.",
                optimal=True,
            ),
        ],
        hints=("Negative numbers rule out two pointers. What does prefix[j] - prefix[i] == k mean?",),
    )
)


# ---------------------------------------------------------------------------
# 169. Majority Element
# ---------------------------------------------------------------------------


def _majority_instance(size: int, seed: int) -> dict[str, Any]:
    rng = random.Random(seed)
    n = max(4, size)
    winner = rng.randint(0, 50)
    count = n // 2 + 1
    minority = [rng.randint(51, 200) for _ in range(n - count)]
    rng.shuffle(minority)
    # Adversarial ordering: every minority value comes before the majority
    # block, so a candidate-by-candidate brute force must test roughly n/2 of
    # them before it finds the answer. Under a uniform shuffle it would trip
    # over the winner within the first few elements and its quadratic
    # behaviour would never show up in the measurements.
    return {"nums": minority + [winner] * count}


def _majority_reference(instance: dict[str, Any]) -> int:
    counts: dict[int, int] = {}
    for value in instance["nums"]:
        counts[value] = counts.get(value, 0) + 1
    return max(counts, key=lambda key: counts[key])


register(
    Problem(
        id=169,
        slug="majority-element",
        title="Majority Element",
        difficulty="Easy",
        family="array",
        tags=("array", "hash-table", "divide-and-conquer", "counting"),
        statement=(
            "One value occupies more than half the list. Return it. A majority element "
            "is guaranteed to exist."
        ),
        entry="majorityElement",
        args=("nums",),
        signature="majorityElement(self, nums: List[int]) -> int",
        scale_note="n is the length of nums.",
        instance_fn=_majority_instance,
        reference_fn=_majority_reference,
        sizes=QUAD,
        brute_source='''
def solve(instance):
    nums = instance["nums"]
    n = len(nums)
    for candidate in nums:
        count = 0
        for value in nums:
            if value == candidate:
                count += 1
        if count > n // 2:
            return candidate
    return -1
''',
        optimal_source='''
def solve(instance):
    count = 0
    candidate = None
    for value in instance["nums"]:
        if count == 0:
            candidate = value
        count += 1 if value == candidate else -1
    return candidate
''',
        approaches=[
            Approach("Count each candidate", "O(n²)", "O(1)", "Tally every value against the whole list."),
            Approach("Hash map of counts", "O(n)", "O(n)", "Straightforward and fast, but uses linear space."),
            Approach(
                "Boyer-Moore voting",
                "O(n)",
                "O(1)",
                "Pair off unlike elements; a strict majority always survives the cancellation.",
                optimal=True,
            ),
        ],
    )
)


# ---------------------------------------------------------------------------
# 268. Missing Number
# ---------------------------------------------------------------------------


def _missing_instance(size: int, seed: int) -> dict[str, Any]:
    rng = random.Random(seed)
    n = max(4, size)
    missing = rng.randrange(n + 1)
    nums = [v for v in range(n + 1) if v != missing]
    rng.shuffle(nums)
    return {"nums": nums}


def _missing_reference(instance: dict[str, Any]) -> int:
    nums = instance["nums"]
    n = len(nums)
    return n * (n + 1) // 2 - sum(nums)


register(
    Problem(
        id=268,
        slug="missing-number",
        title="Missing Number",
        difficulty="Easy",
        family="array",
        tags=("array", "hash-table", "math", "bit-manipulation"),
        statement=(
            "The list holds n distinct values drawn from the range 0 through n, so "
            "exactly one value in that range is absent. Return it."
        ),
        entry="missingNumber",
        args=("nums",),
        signature="missingNumber(self, nums: List[int]) -> int",
        scale_note="n is the length of nums.",
        instance_fn=_missing_instance,
        reference_fn=_missing_reference,
        sizes=QUAD,
        brute_source='''
def solve(instance):
    nums = instance["nums"]
    for candidate in range(len(nums) + 1):
        found = False
        for value in nums:
            if value == candidate:
                found = True
                break
        if not found:
            return candidate
    return -1
''',
        optimal_source='''
def solve(instance):
    nums = instance["nums"]
    n = len(nums)
    return n * (n + 1) // 2 - sum(nums)
''',
        approaches=[
            Approach("Search for each candidate", "O(n²)", "O(1)", "Scan the list once per candidate."),
            Approach("Hash set lookup", "O(n)", "O(n)", "Correct, but spends linear space on a counting problem."),
            Approach(
                "Gauss sum, or XOR",
                "O(n)",
                "O(1)",
                "The expected total minus the actual total is the gap. XOR of indices and values does the same without overflow.",
                optimal=True,
            ),
        ],
    )
)


# ---------------------------------------------------------------------------
# 136. Single Number
# ---------------------------------------------------------------------------


def _single_instance(size: int, seed: int) -> dict[str, Any]:
    rng = random.Random(seed)
    n = max(2, size // 2)
    values = rng.sample(range(1, n * 8), n)
    loner = values[0]
    nums = [v for v in values[1:] for _ in (0, 1)] + [loner]
    rng.shuffle(nums)
    return {"nums": nums}


def _single_reference(instance: dict[str, Any]) -> int:
    result = 0
    for value in instance["nums"]:
        result ^= value
    return result


register(
    Problem(
        id=136,
        slug="single-number",
        title="Single Number",
        difficulty="Easy",
        family="bits",
        tags=("array", "bit-manipulation"),
        statement=(
            "Every value appears exactly twice except one, which appears once. Return "
            "that value, using constant extra space."
        ),
        entry="singleNumber",
        args=("nums",),
        signature="singleNumber(self, nums: List[int]) -> int",
        scale_note="n is the length of nums.",
        instance_fn=_single_instance,
        reference_fn=_single_reference,
        sizes=QUAD,
        brute_source='''
def solve(instance):
    nums = instance["nums"]
    for i in range(len(nums)):
        count = 0
        for j in range(len(nums)):
            if nums[i] == nums[j]:
                count += 1
        if count == 1:
            return nums[i]
    return -1
''',
        optimal_source='''
def solve(instance):
    result = 0
    for value in instance["nums"]:
        result ^= value
    return result
''',
        approaches=[
            Approach("Count occurrences of each", "O(n²)", "O(1)", "Tally every value against the list."),
            Approach("Hash map", "O(n)", "O(n)", "Fast, but the statement asks for constant space."),
            Approach(
                "XOR everything",
                "O(n)",
                "O(1)",
                "x ^ x is 0 and x ^ 0 is x, so the pairs annihilate and the loner remains.",
                optimal=True,
            ),
        ],
    )
)


# ---------------------------------------------------------------------------
# 347. Top K Frequent Elements
# ---------------------------------------------------------------------------


def _topk_instance(size: int, seed: int) -> dict[str, Any]:
    rng = random.Random(seed)
    n = max(16, size)
    # Frequencies 1, 2, 3, … d are all distinct, so the top-k set is unique for
    # any k. Choosing d ≈ sqrt(2n) makes the total length land near n — the
    # sum 1 + 2 + … + d is d(d+1)/2.
    distinct = max(4, int((2 * n) ** 0.5))
    nums: list[int] = []
    for value in range(distinct):
        nums.extend([value] * (value + 1))
    rng.shuffle(nums)
    return {"nums": nums, "k": max(1, min(distinct // 4, 10))}


def _topk_reference(instance: dict[str, Any]) -> list[int]:
    counts: dict[int, int] = {}
    for value in instance["nums"]:
        counts[value] = counts.get(value, 0) + 1
    ordered = sorted(counts, key=lambda key: -counts[key])
    return sorted(ordered[: instance["k"]])


register(
    Problem(
        id=347,
        slug="top-k-frequent-elements",
        title="Top K Frequent Elements",
        difficulty="Medium",
        family="heap",
        tags=("array", "hash-table", "heap", "bucket-sort"),
        statement=(
            "Return the k values that occur most often. Instances are generated so "
            "that the k-th and (k+1)-th frequencies differ, making the answer unique. "
            "Order does not matter."
        ),
        entry="topKFrequent",
        args=("nums", "k"),
        signature="topKFrequent(self, nums: List[int], k: int) -> List[int]",
        scale_note="n is the length of nums.",
        instance_fn=_topk_instance,
        reference_fn=_topk_reference,
        sizes=(500, 2000, 8000, 32000),  # brute is O(k·distinct), so it scales
        compare=lambda got, want: sorted(got or []) == sorted(want or []),
        brute_source='''
def solve(instance):
    nums, k = instance["nums"], instance["k"]
    distinct = []
    for value in nums:
        if value not in distinct:      # membership in a list: linear each time
            distinct.append(value)
    tallies = []
    for value in distinct:
        count = 0
        for other in nums:             # rescan the whole list per distinct value
            if other == value:
                count += 1
        tallies.append((count, value))
    tallies.sort(reverse=True)
    return [value for _, value in tallies[:k]]
''',
        optimal_source='''
def solve(instance):
    nums, k = instance["nums"], instance["k"]
    counts = {}
    for value in nums:
        counts[value] = counts.get(value, 0) + 1

    # Bucket by frequency: a value cannot occur more than len(nums) times.
    buckets = [[] for _ in range(len(nums) + 1)]
    for value, count in counts.items():
        buckets[count].append(value)

    out = []
    for count in range(len(buckets) - 1, 0, -1):
        for value in buckets[count]:
            out.append(value)
            if len(out) == k:
                return out
    return out
''',
        approaches=[
            Approach("Repeated scan for the maximum", "O(k·d)", "O(d)", "d distinct values, rescanned k times."),
            Approach("Sort by frequency", "O(n + d log d)", "O(d)", "Simple and usually fast enough."),
            Approach("Size-k heap", "O(n + d log k)", "O(d)", "Keep only the k best seen so far."),
            Approach(
                "Bucket by frequency",
                "O(n)",
                "O(n)",
                "Frequencies are bounded by n, so they can index an array directly — no comparisons.",
                optimal=True,
            ),
        ],
    )
)


# ---------------------------------------------------------------------------
# 49. Group Anagrams
# ---------------------------------------------------------------------------


def _group_instance(size: int, seed: int) -> dict[str, Any]:
    rng = random.Random(seed)
    n = max(8, size)
    roots = [
        "".join(rng.choice("abcdef") for _ in range(rng.randint(3, 7)))
        for _ in range(max(3, n // 6))
    ]
    words = []
    for _ in range(n):
        letters = list(rng.choice(roots))
        rng.shuffle(letters)
        words.append("".join(letters))
    return {"strs": words}


def _group_reference(instance: dict[str, Any]) -> list[list[str]]:
    groups: dict[str, list[str]] = {}
    for word in instance["strs"]:
        groups.setdefault("".join(sorted(word)), []).append(word)
    return sorted([sorted(group) for group in groups.values()])


def _group_compare(got: Any, want: Any) -> bool:
    if not isinstance(got, list):
        return False
    return sorted([sorted(group) for group in got]) == want


register(
    Problem(
        id=49,
        slug="group-anagrams",
        title="Group Anagrams",
        difficulty="Medium",
        family="array",
        tags=("array", "hash-table", "string", "sorting"),
        statement=(
            "Partition the given words so that each group contains exactly those words "
            "that are rearrangements of one another. Group order and within-group "
            "order do not matter."
        ),
        entry="groupAnagrams",
        args=("strs",),
        signature="groupAnagrams(self, strs: List[str]) -> List[List[str]]",
        scale_note="n is the number of words.",
        instance_fn=_group_instance,
        reference_fn=_group_reference,
        sizes=QUAD_HEAVY,
        compare=_group_compare,
        brute_source='''
def solve(instance):
    words = instance["strs"]
    groups = []
    for word in words:
        placed = False
        for group in groups:
            if sorted(group[0]) == sorted(word):
                group.append(word)
                placed = True
                break
        if not placed:
            groups.append([word])
    return groups
''',
        optimal_source='''
def solve(instance):
    groups = {}
    for word in instance["strs"]:
        key = "".join(sorted(word))
        groups.setdefault(key, []).append(word)
    return list(groups.values())
''',
        approaches=[
            Approach("Compare against each group", "O(n²·k log k)", "O(nk)", "Re-sorts a representative for every comparison."),
            Approach(
                "Sorted word as a hash key",
                "O(n·k log k)",
                "O(nk)",
                "Anagrams share a sorted form, so it can index a map directly.",
                optimal=True,
            ),
            Approach("Character-count tuple as key", "O(n·k)", "O(nk)", "Avoids the sort when the alphabet is small."),
        ],
    )
)


# ---------------------------------------------------------------------------
# 448. Find All Numbers Disappeared in an Array
# ---------------------------------------------------------------------------


def _disappeared_instance(size: int, seed: int) -> dict[str, Any]:
    rng = random.Random(seed)
    n = max(4, size)
    nums = [rng.randint(1, n) for _ in range(n)]
    return {"nums": nums}


def _disappeared_reference(instance: dict[str, Any]) -> list[int]:
    nums = instance["nums"]
    present = set(nums)
    return [value for value in range(1, len(nums) + 1) if value not in present]


register(
    Problem(
        id=448,
        slug="find-disappeared-numbers",
        title="Find All Numbers Disappeared in an Array",
        difficulty="Easy",
        family="array",
        tags=("array", "hash-table"),
        statement=(
            "The list has n entries, each between 1 and n. Return every value in that "
            "range that does not appear, in ascending order."
        ),
        entry="findDisappearedNumbers",
        args=("nums",),
        signature="findDisappearedNumbers(self, nums: List[int]) -> List[int]",
        scale_note="n is the length of nums.",
        instance_fn=_disappeared_instance,
        reference_fn=_disappeared_reference,
        sizes=QUAD,
        compare=lambda got, want: sorted(got or []) == want,
        brute_source='''
def solve(instance):
    nums = instance["nums"]
    out = []
    for candidate in range(1, len(nums) + 1):
        found = False
        for value in nums:
            if value == candidate:
                found = True
                break
        if not found:
            out.append(candidate)
    return out
''',
        optimal_source='''
def solve(instance):
    nums = instance["nums"]
    for value in nums:
        index = abs(value) - 1
        if nums[index] > 0:
            nums[index] = -nums[index]   # mark "seen" in place via the sign
    return [i + 1 for i, value in enumerate(nums) if value > 0]
''',
        approaches=[
            Approach("Search for each candidate", "O(n²)", "O(1)", "Scan the list once per candidate."),
            Approach("Hash set of present values", "O(n)", "O(n)", "Clear and fast, at the cost of linear space."),
            Approach(
                "Sign marking in place",
                "O(n)",
                "O(1) extra",
                "Values index their own positions, so the sign bit can record presence.",
                optimal=True,
            ),
        ],
    )
)


# ---------------------------------------------------------------------------
# 88. Merge Sorted Array
# ---------------------------------------------------------------------------


def _merge_instance(size: int, seed: int) -> dict[str, Any]:
    rng = random.Random(seed)
    n = max(4, size)
    m = n // 2
    first = sorted(rng.randint(-n, n) for _ in range(m))
    second = sorted(rng.randint(-n, n) for _ in range(n - m))
    return {"nums1": first + [0] * len(second), "m": m, "nums2": second, "n": len(second)}


def _merge_reference(instance: dict[str, Any]) -> list[int]:
    head = instance["nums1"][: instance["m"]]
    return sorted(head + list(instance["nums2"]))


register(
    Problem(
        id=88,
        slug="merge-sorted-array",
        title="Merge Sorted Array",
        difficulty="Easy",
        family="two-pointers",
        tags=("array", "two-pointers", "sorting"),
        statement=(
            "The first list holds m real values followed by n zero placeholders; the "
            "second holds n values. Both are already sorted. Merge them into the first "
            "list, in place, and return it."
        ),
        entry="merge",
        args=("nums1", "m", "nums2", "n"),
        signature="merge(self, nums1: List[int], m: int, nums2: List[int], n: int) -> List[int]",
        scale_note="n is the combined length.",
        instance_fn=_merge_instance,
        reference_fn=_merge_reference,
        sizes=QUAD,
        brute_source='''
def solve(instance):
    nums1, m = instance["nums1"], instance["m"]
    nums2, n = instance["nums2"], instance["n"]
    merged = nums1[:m]
    for value in nums2:
        # Insert into a list: shifts every larger element along.
        placed = False
        for i in range(len(merged)):
            if value < merged[i]:
                merged.insert(i, value)
                placed = True
                break
        if not placed:
            merged.append(value)
    for i in range(len(merged)):
        nums1[i] = merged[i]
    return nums1
''',
        optimal_source='''
def solve(instance):
    nums1, m = instance["nums1"], instance["m"]
    nums2, n = instance["nums2"], instance["n"]
    i, j, write = m - 1, n - 1, m + n - 1
    while j >= 0:
        if i >= 0 and nums1[i] > nums2[j]:
            nums1[write] = nums1[i]
            i -= 1
        else:
            nums1[write] = nums2[j]
            j -= 1
        write -= 1
    return nums1
''',
        approaches=[
            Approach("Insert each value in order", "O(m·n)", "O(m)", "Every insertion shifts the tail along."),
            Approach("Concatenate and sort", "O((m+n) log(m+n))", "O(m+n)", "Throws away the fact that both inputs are already sorted."),
            Approach(
                "Fill backwards from the end",
                "O(m+n)",
                "O(1)",
                "Writing from the back means never overwriting a value still to be read.",
                optimal=True,
            ),
        ],
        hints=("Merging forwards would clobber unread values. Which end is free?",),
    )
)

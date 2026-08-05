"""Two pointers and sliding window."""

from __future__ import annotations

import random
from typing import Any

from ..base import Approach, Problem, register

CUBIC = (40, 80, 160, 320)
STEEP = (150, 300, 600, 1200)
QUAD = (300, 600, 1200, 2400)
QUAD_HEAVY = (200, 400, 800, 1600)
LINEAR = (2000, 8000, 32000, 128000)


# ---------------------------------------------------------------------------
# 125. Valid Palindrome
# ---------------------------------------------------------------------------


def _palindrome_instance(size: int, seed: int) -> dict[str, Any]:
    rng = random.Random(seed)
    n = max(4, size)
    half = "".join(rng.choice("abcdefg ,.") for _ in range(n // 2))
    cleaned = [c for c in half if c.isalnum()]
    s = half + "".join(reversed(cleaned))
    if rng.random() < 0.4:
        index = rng.randrange(len(s))
        s = s[:index] + "z" + s[index + 1 :]
    return {"s": s}


def _palindrome_reference(instance: dict[str, Any]) -> bool:
    cleaned = [c.lower() for c in instance["s"] if c.isalnum()]
    return cleaned == cleaned[::-1]


register(
    Problem(
        id=125,
        slug="valid-palindrome",
        title="Valid Palindrome",
        difficulty="Easy",
        family="two-pointers",
        tags=("string", "two-pointers"),
        statement=(
            "Ignoring anything that is not a letter or digit, and treating upper and "
            "lower case as equal, decide whether the string reads the same forwards "
            "and backwards."
        ),
        entry="isPalindrome",
        args=("s",),
        signature="isPalindrome(self, s: str) -> bool",
        scale_note="n is the length of the string.",
        instance_fn=_palindrome_instance,
        reference_fn=_palindrome_reference,
        sizes=QUAD,
        brute_source='''
def solve(instance):
    s = instance["s"]
    cleaned = ""
    for ch in s:
        if ch.isalnum():
            cleaned = cleaned + ch.lower()   # quadratic: rebuilds the string each time
    reversed_text = ""
    for ch in cleaned:
        reversed_text = ch + reversed_text   # quadratic again
    return cleaned == reversed_text
''',
        optimal_source='''
def solve(instance):
    s = instance["s"]
    left, right = 0, len(s) - 1
    while left < right:
        while left < right and not s[left].isalnum():
            left += 1
        while left < right and not s[right].isalnum():
            right -= 1
        if s[left].lower() != s[right].lower():
            return False
        left += 1
        right -= 1
    return True
''',
        approaches=[
            Approach("Build a cleaned copy by concatenation", "O(n²)", "O(n)", "Immutable strings make += quadratic."),
            Approach("Filter, then compare with its reverse", "O(n)", "O(n)", "Clear, but allocates two extra strings."),
            Approach(
                "Two pointers walking inwards",
                "O(n)",
                "O(1)",
                "Skip non-alphanumeric characters in place; no copy is ever made.",
                optimal=True,
            ),
        ],
    )
)


# ---------------------------------------------------------------------------
# 167. Two Sum II — Input Array Is Sorted
# ---------------------------------------------------------------------------


def _two_sum_ii_instance(size: int, seed: int) -> dict[str, Any]:
    rng = random.Random(seed)
    n = max(4, size)
    numbers = sorted(rng.sample(range(-n * 4, n * 4), n))
    i = rng.randrange(n - 1)
    j = rng.randrange(i + 1, n)
    return {"numbers": numbers, "target": numbers[i] + numbers[j]}


def _two_sum_ii_reference(instance: dict[str, Any]) -> list[int]:
    numbers, target = instance["numbers"], instance["target"]
    left, right = 0, len(numbers) - 1
    while left < right:
        total = numbers[left] + numbers[right]
        if total == target:
            return [left + 1, right + 1]
        if total < target:
            left += 1
        else:
            right -= 1
    return []


def _two_sum_ii_compare(got: Any, want: Any) -> bool:
    """Any valid index pair is acceptable — several may sum to the target."""
    return bool(got) and len(got) == 2 and sorted(got) == sorted(want) or _pair_ok(got, want)


def _pair_ok(got: Any, want: Any) -> bool:
    return isinstance(got, (list, tuple)) and len(got) == 2 and sorted(got) == sorted(want)


register(
    Problem(
        id=167,
        slug="two-sum-ii",
        title="Two Sum II — Input Array Is Sorted",
        difficulty="Medium",
        family="two-pointers",
        tags=("array", "two-pointers", "binary-search"),
        statement=(
            "The list is sorted in ascending order. Return the 1-based indices of the "
            "two entries that sum to the target. Instances are generated with a unique "
            "answer, and only constant extra space should be used."
        ),
        entry="twoSum",
        args=("numbers", "target"),
        signature="twoSum(self, numbers: List[int], target: int) -> List[int]",
        scale_note="n is the length of numbers.",
        instance_fn=_two_sum_ii_instance,
        reference_fn=_two_sum_ii_reference,
        sizes=QUAD,
        compare=_pair_ok,
        brute_source='''
def solve(instance):
    numbers, target = instance["numbers"], instance["target"]
    for i in range(len(numbers)):
        for j in range(i + 1, len(numbers)):
            if numbers[i] + numbers[j] == target:
                return [i + 1, j + 1]
    return []
''',
        optimal_source='''
def solve(instance):
    numbers, target = instance["numbers"], instance["target"]
    left, right = 0, len(numbers) - 1
    while left < right:
        total = numbers[left] + numbers[right]
        if total == target:
            return [left + 1, right + 1]
        if total < target:
            left += 1
        else:
            right -= 1
    return []
''',
        approaches=[
            Approach("Every pair", "O(n²)", "O(1)", "Ignores the fact that the input is sorted."),
            Approach("Binary search for each complement", "O(n log n)", "O(1)", "Uses the ordering, but not fully."),
            Approach(
                "Two pointers from both ends",
                "O(n)",
                "O(1)",
                "Sortedness means each comparison rules out an entire row or column of the pair space.",
                optimal=True,
            ),
        ],
        hints=("If the current sum is too small, which pointer can possibly help?",),
    )
)


# ---------------------------------------------------------------------------
# 15. 3Sum
# ---------------------------------------------------------------------------


def _three_sum_instance(size: int, seed: int) -> dict[str, Any]:
    rng = random.Random(seed)
    n = max(6, size)
    span = max(6, n // 2)
    return {"nums": [rng.randint(-span, span) for _ in range(n)]}


def _three_sum_reference(instance: dict[str, Any]) -> list[list[int]]:
    nums = sorted(instance["nums"])
    n = len(nums)
    out: list[list[int]] = []
    for i in range(n - 2):
        if i and nums[i] == nums[i - 1]:
            continue
        left, right = i + 1, n - 1
        while left < right:
            total = nums[i] + nums[left] + nums[right]
            if total < 0:
                left += 1
            elif total > 0:
                right -= 1
            else:
                out.append([nums[i], nums[left], nums[right]])
                left += 1
                while left < right and nums[left] == nums[left - 1]:
                    left += 1
                right -= 1
    return sorted(out)


def _three_sum_compare(got: Any, want: Any) -> bool:
    if not isinstance(got, list):
        return False
    return sorted(sorted(triple) for triple in got) == want


register(
    Problem(
        id=15,
        slug="3sum",
        title="3Sum",
        difficulty="Medium",
        family="two-pointers",
        tags=("array", "two-pointers", "sorting"),
        statement=(
            "Return every distinct triple of values from the list that sums to zero. "
            "Two triples are the same if they contain the same multiset of values, and "
            "each may be reported only once. Order does not matter."
        ),
        entry="threeSum",
        args=("nums",),
        signature="threeSum(self, nums: List[int]) -> List[List[int]]",
        scale_note="n is the length of nums.",
        instance_fn=_three_sum_instance,
        reference_fn=_three_sum_reference,
        sizes=CUBIC,
        compare=_three_sum_compare,
        brute_source='''
def solve(instance):
    nums = instance["nums"]
    n = len(nums)
    found = set()
    for i in range(n):
        for j in range(i + 1, n):
            for k in range(j + 1, n):
                if nums[i] + nums[j] + nums[k] == 0:
                    found.add(tuple(sorted((nums[i], nums[j], nums[k]))))
    return [list(triple) for triple in found]
''',
        optimal_source='''
def solve(instance):
    nums = sorted(instance["nums"])
    n = len(nums)
    out = []
    for i in range(n - 2):
        if i and nums[i] == nums[i - 1]:
            continue                      # skip duplicate anchors
        left, right = i + 1, n - 1
        while left < right:
            total = nums[i] + nums[left] + nums[right]
            if total < 0:
                left += 1
            elif total > 0:
                right -= 1
            else:
                out.append([nums[i], nums[left], nums[right]])
                left += 1
                while left < right and nums[left] == nums[left - 1]:
                    left += 1
                right -= 1
    return out
''',
        approaches=[
            Approach("Three nested loops", "O(n³)", "O(1)", "Deduplication then needs a set of sorted triples."),
            Approach("Hash set for the third value", "O(n²)", "O(n)", "Fast, but deduplication gets fiddly."),
            Approach(
                "Sort, then two pointers per anchor",
                "O(n²)",
                "O(1) extra",
                "Sorting makes duplicates adjacent, so they can be skipped rather than filtered afterwards.",
                optimal=True,
            ),
        ],
        hints=("Once the array is sorted, 3Sum is just 2Sum run once per anchor element.",),
    )
)


# ---------------------------------------------------------------------------
# 11. Container With Most Water
# ---------------------------------------------------------------------------


def _container_instance(size: int, seed: int) -> dict[str, Any]:
    rng = random.Random(seed)
    n = max(4, size)
    return {"height": [rng.randint(0, n) for _ in range(n)]}


def _container_reference(instance: dict[str, Any]) -> int:
    height = instance["height"]
    left, right = 0, len(height) - 1
    best = 0
    while left < right:
        best = max(best, (right - left) * min(height[left], height[right]))
        if height[left] < height[right]:
            left += 1
        else:
            right -= 1
    return best


register(
    Problem(
        id=11,
        slug="container-with-most-water",
        title="Container With Most Water",
        difficulty="Medium",
        family="two-pointers",
        tags=("array", "two-pointers", "greedy"),
        statement=(
            "Each value is the height of a vertical line at that index. Choose two "
            "lines so that the rectangle they form with the x-axis holds the most "
            "water, and return that area."
        ),
        entry="maxArea",
        args=("height",),
        signature="maxArea(self, height: List[int]) -> int",
        scale_note="n is the number of lines.",
        instance_fn=_container_instance,
        reference_fn=_container_reference,
        sizes=QUAD,
        brute_source='''
def solve(instance):
    height = instance["height"]
    best = 0
    for i in range(len(height)):
        for j in range(i + 1, len(height)):
            area = (j - i) * min(height[i], height[j])
            if area > best:
                best = area
    return best
''',
        optimal_source='''
def solve(instance):
    height = instance["height"]
    left, right = 0, len(height) - 1
    best = 0
    while left < right:
        area = (right - left) * min(height[left], height[right])
        if area > best:
            best = area
        # Moving the taller line can only ever shrink the width and cap the
        # height, so the shorter line is the only one worth advancing.
        if height[left] < height[right]:
            left += 1
        else:
            right -= 1
    return best
''',
        approaches=[
            Approach("Every pair of lines", "O(n²)", "O(1)", "Correct and obvious."),
            Approach(
                "Two pointers, advance the shorter side",
                "O(n)",
                "O(1)",
                "Discarding the shorter line loses nothing: any pair using it is capped by its height and has less width.",
                optimal=True,
            ),
        ],
    )
)


# ---------------------------------------------------------------------------
# 42. Trapping Rain Water
# ---------------------------------------------------------------------------


def _trapping_instance(size: int, seed: int) -> dict[str, Any]:
    rng = random.Random(seed)
    n = max(4, size)
    return {"height": [rng.randint(0, 30) for _ in range(n)]}


def _trapping_reference(instance: dict[str, Any]) -> int:
    height = instance["height"]
    if not height:
        return 0
    left, right = 0, len(height) - 1
    left_max, right_max = height[left], height[right]
    total = 0
    while left < right:
        if left_max <= right_max:
            left += 1
            left_max = max(left_max, height[left])
            total += left_max - height[left]
        else:
            right -= 1
            right_max = max(right_max, height[right])
            total += right_max - height[right]
    return total


register(
    Problem(
        id=42,
        slug="trapping-rain-water",
        title="Trapping Rain Water",
        difficulty="Hard",
        family="two-pointers",
        tags=("array", "two-pointers", "stack", "dynamic-programming"),
        statement=(
            "Each value is the height of a bar of width one. After it rains, return "
            "the total volume of water trapped between the bars."
        ),
        entry="trap",
        args=("height",),
        signature="trap(self, height: List[int]) -> int",
        scale_note="n is the number of bars.",
        instance_fn=_trapping_instance,
        reference_fn=_trapping_reference,
        sizes=QUAD,
        brute_source='''
def solve(instance):
    height = instance["height"]
    total = 0
    for i in range(len(height)):
        left_max = 0
        for j in range(i + 1):
            if height[j] > left_max:
                left_max = height[j]
        right_max = 0
        for j in range(i, len(height)):
            if height[j] > right_max:
                right_max = height[j]
        total += min(left_max, right_max) - height[i]
    return total
''',
        optimal_source='''
def solve(instance):
    height = instance["height"]
    if not height:
        return 0
    left, right = 0, len(height) - 1
    left_max, right_max = height[left], height[right]
    total = 0
    while left < right:
        # Whichever side has the lower wall is the side whose water level is
        # already determined, so it is safe to settle that column now.
        if left_max <= right_max:
            left += 1
            if height[left] > left_max:
                left_max = height[left]
            total += left_max - height[left]
        else:
            right -= 1
            if height[right] > right_max:
                right_max = height[right]
            total += right_max - height[right]
    return total
''',
        approaches=[
            Approach("Rescan for each column's walls", "O(n²)", "O(1)", "Recomputes both maxima at every position."),
            Approach("Prefix and suffix maximum arrays", "O(n)", "O(n)", "Precompute the two walls once each."),
            Approach("Monotonic stack", "O(n)", "O(n)", "Settle water in horizontal layers as bars are popped."),
            Approach(
                "Two pointers with running maxima",
                "O(n)",
                "O(1)",
                "The lower of the two walls fixes the water level, so that side can advance safely.",
                optimal=True,
            ),
        ],
        hints=("Water above column i is min(tallest left, tallest right) − height[i].",),
    )
)


# ---------------------------------------------------------------------------
# 283. Move Zeroes
# ---------------------------------------------------------------------------


def _move_zeroes_instance(size: int, seed: int) -> dict[str, Any]:
    rng = random.Random(seed)
    n = max(4, size)
    return {"nums": [0 if rng.random() < 0.45 else rng.randint(1, 500) for _ in range(n)]}


def _move_zeroes_reference(instance: dict[str, Any]) -> list[int]:
    nums = instance["nums"]
    kept = [value for value in nums if value != 0]
    return kept + [0] * (len(nums) - len(kept))


register(
    Problem(
        id=283,
        slug="move-zeroes",
        title="Move Zeroes",
        difficulty="Easy",
        family="two-pointers",
        tags=("array", "two-pointers"),
        statement=(
            "Shift every zero to the end of the list while keeping the relative order "
            "of the non-zero values unchanged. Modify the list in place and return it."
        ),
        entry="moveZeroes",
        args=("nums",),
        signature="moveZeroes(self, nums: List[int]) -> List[int]",
        scale_note="n is the length of nums.",
        instance_fn=_move_zeroes_instance,
        reference_fn=_move_zeroes_reference,
        sizes=QUAD,
        brute_source='''
def solve(instance):
    nums = instance["nums"]
    count = 0
    i = 0
    while i < len(nums) - count:
        if nums[i] == 0:
            nums.pop(i)        # shifts everything after it along
            nums.append(0)
            count += 1
        else:
            i += 1
    return nums
''',
        optimal_source='''
def solve(instance):
    nums = instance["nums"]
    write = 0
    for read in range(len(nums)):
        if nums[read] != 0:
            nums[write], nums[read] = nums[read], nums[write]
            write += 1
    return nums
''',
        approaches=[
            Approach("Remove and append each zero", "O(n²)", "O(1)", "Every pop shifts the tail of the list."),
            Approach("Build a filtered copy", "O(n)", "O(n)", "Simple, but allocates a second list."),
            Approach(
                "Read and write pointers",
                "O(n)",
                "O(1)",
                "One pass; the write pointer marks where the next non-zero belongs.",
                optimal=True,
            ),
        ],
    )
)


# ---------------------------------------------------------------------------
# 26. Remove Duplicates from Sorted Array
# ---------------------------------------------------------------------------


def _remove_dupes_instance(size: int, seed: int) -> dict[str, Any]:
    rng = random.Random(seed)
    n = max(4, size)
    return {"nums": sorted(rng.randint(0, max(2, n // 3)) for _ in range(n))}


def _remove_dupes_reference(instance: dict[str, Any]) -> int:
    return len(set(instance["nums"]))


register(
    Problem(
        id=26,
        slug="remove-duplicates-from-sorted-array",
        title="Remove Duplicates from Sorted Array",
        difficulty="Easy",
        family="two-pointers",
        tags=("array", "two-pointers"),
        statement=(
            "The list is sorted. Remove repeated values in place so each value appears "
            "once, and return how many distinct values remain. What sits beyond that "
            "prefix does not matter."
        ),
        entry="removeDuplicates",
        args=("nums",),
        signature="removeDuplicates(self, nums: List[int]) -> int",
        scale_note="n is the length of nums.",
        instance_fn=_remove_dupes_instance,
        reference_fn=_remove_dupes_reference,
        sizes=QUAD,
        brute_source='''
def solve(instance):
    nums = instance["nums"]
    i = 1
    while i < len(nums):
        if nums[i] == nums[i - 1]:
            nums.pop(i)      # shifts the whole tail every time
        else:
            i += 1
    return len(nums)
''',
        optimal_source='''
def solve(instance):
    nums = instance["nums"]
    if not nums:
        return 0
    write = 1
    for read in range(1, len(nums)):
        if nums[read] != nums[write - 1]:
            nums[write] = nums[read]
            write += 1
    return write
''',
        approaches=[
            Approach("Pop duplicates as they are found", "O(n²)", "O(1)", "Each removal shifts everything after it."),
            Approach(
                "Read and write pointers",
                "O(n)",
                "O(1)",
                "Overwrite in place; the write index doubles as the running count.",
                optimal=True,
            ),
        ],
    )
)


# ---------------------------------------------------------------------------
# 3. Longest Substring Without Repeating Characters
# ---------------------------------------------------------------------------


def _longest_sub_instance(size: int, seed: int) -> dict[str, Any]:
    rng = random.Random(seed)
    n = max(4, size)
    return {"s": "".join(rng.choice("abcdefghij") for _ in range(n))}


def _longest_sub_reference(instance: dict[str, Any]) -> int:
    last: dict[str, int] = {}
    start = 0
    best = 0
    for index, char in enumerate(instance["s"]):
        if char in last and last[char] >= start:
            start = last[char] + 1
        last[char] = index
        best = max(best, index - start + 1)
    return best


register(
    Problem(
        id=3,
        slug="longest-substring-without-repeating",
        title="Longest Substring Without Repeating Characters",
        difficulty="Medium",
        family="sliding-window",
        tags=("string", "sliding-window", "hash-table"),
        statement=(
            "Return the length of the longest run of consecutive characters in which "
            "no character repeats."
        ),
        entry="lengthOfLongestSubstring",
        args=("s",),
        signature="lengthOfLongestSubstring(self, s: str) -> int",
        scale_note="n is the length of the string.",
        instance_fn=_longest_sub_instance,
        reference_fn=_longest_sub_reference,
        sizes=QUAD_HEAVY,
        brute_source='''
def solve(instance):
    s = instance["s"]
    best = 0
    for i in range(len(s)):
        seen = set()
        for j in range(i, len(s)):
            if s[j] in seen:
                break
            seen.add(s[j])
        if len(seen) > best:
            best = len(seen)
    return best
''',
        optimal_source='''
def solve(instance):
    s = instance["s"]
    last = {}
    start = 0
    best = 0
    for index, char in enumerate(s):
        if char in last and last[char] >= start:
            start = last[char] + 1     # jump the window straight past the repeat
        last[char] = index
        if index - start + 1 > best:
            best = index - start + 1
    return best
''',
        approaches=[
            Approach("Try every starting index", "O(n²)", "O(min(n, σ))", "Extend from each start until a repeat appears."),
            Approach("Sliding window, advance left one step at a time", "O(n)", "O(σ)", "Each character enters and leaves the window once."),
            Approach(
                "Sliding window with last-seen positions",
                "O(n)",
                "O(σ)",
                "On a repeat, jump the left edge straight past the previous occurrence instead of creeping.",
                optimal=True,
            ),
        ],
    )
)


# ---------------------------------------------------------------------------
# 209. Minimum Size Subarray Sum
# ---------------------------------------------------------------------------


def _min_subarray_instance(size: int, seed: int) -> dict[str, Any]:
    rng = random.Random(seed)
    n = max(4, size)
    nums = [rng.randint(1, 20) for _ in range(n)]
    # Scale the target with n so the answering window is a real fraction of the
    # array. A small fixed target makes every brute-force scan break after a
    # handful of steps, which hides its quadratic shape.
    return {"target": rng.randint(n, n * 2), "nums": nums}


def _min_subarray_reference(instance: dict[str, Any]) -> int:
    nums, target = instance["nums"], instance["target"]
    start = 0
    running = 0
    best = len(nums) + 1
    for end, value in enumerate(nums):
        running += value
        while running >= target:
            best = min(best, end - start + 1)
            running -= nums[start]
            start += 1
    return best if best <= len(nums) else 0


register(
    Problem(
        id=209,
        slug="minimum-size-subarray-sum",
        title="Minimum Size Subarray Sum",
        difficulty="Medium",
        family="sliding-window",
        tags=("array", "sliding-window", "prefix-sum", "binary-search"),
        statement=(
            "All values are positive. Return the length of the shortest contiguous "
            "subarray whose sum is at least the target, or 0 if none reaches it."
        ),
        entry="minSubArrayLen",
        args=("target", "nums"),
        signature="minSubArrayLen(self, target: int, nums: List[int]) -> int",
        scale_note="n is the length of nums.",
        instance_fn=_min_subarray_instance,
        reference_fn=_min_subarray_reference,
        sizes=QUAD,
        brute_source='''
def solve(instance):
    nums, target = instance["nums"], instance["target"]
    n = len(nums)
    best = n + 1
    for i in range(n):
        running = 0
        for j in range(i, n):
            running += nums[j]
            if running >= target:
                if j - i + 1 < best:
                    best = j - i + 1
                break
    return best if best <= n else 0
''',
        optimal_source='''
def solve(instance):
    nums, target = instance["nums"], instance["target"]
    start = 0
    running = 0
    best = len(nums) + 1
    for end, value in enumerate(nums):
        running += value
        while running >= target:
            if end - start + 1 < best:
                best = end - start + 1
            running -= nums[start]
            start += 1
    return best if best <= len(nums) else 0
''',
        approaches=[
            Approach("Every starting index", "O(n²)", "O(1)", "Extend until the target is met."),
            Approach("Prefix sums with binary search", "O(n log n)", "O(n)", "Works, and generalises to non-positive values less well than it looks."),
            Approach(
                "Sliding window",
                "O(n)",
                "O(1)",
                "Positive values mean the sum grows on the right and shrinks on the left — the window never needs to back up.",
                optimal=True,
            ),
        ],
        hints=("Why does the window trick require the values to be positive?",),
    )
)


# ---------------------------------------------------------------------------
# 424. Longest Repeating Character Replacement
# ---------------------------------------------------------------------------


def _replacement_instance(size: int, seed: int) -> dict[str, Any]:
    rng = random.Random(seed)
    n = max(4, size)
    return {
        "s": "".join(rng.choice("ABCD") for _ in range(n)),
        "k": rng.randint(1, max(2, n // 20)),
    }


def _replacement_reference(instance: dict[str, Any]) -> int:
    s, k = instance["s"], instance["k"]
    counts: dict[str, int] = {}
    start = 0
    best = 0
    most = 0
    for end, char in enumerate(s):
        counts[char] = counts.get(char, 0) + 1
        most = max(most, counts[char])
        while (end - start + 1) - most > k:
            counts[s[start]] -= 1
            start += 1
            most = max(counts.values()) if counts else 0
        best = max(best, end - start + 1)
    return best


register(
    Problem(
        id=424,
        slug="longest-repeating-character-replacement",
        title="Longest Repeating Character Replacement",
        difficulty="Medium",
        family="sliding-window",
        tags=("string", "sliding-window", "hash-table"),
        statement=(
            "You may change at most k characters to any other letter. Return the "
            "length of the longest run of identical characters obtainable this way."
        ),
        entry="characterReplacement",
        args=("s", "k"),
        signature="characterReplacement(self, s: str, k: int) -> int",
        scale_note="n is the length of the string.",
        instance_fn=_replacement_instance,
        reference_fn=_replacement_reference,
        sizes=QUAD_HEAVY,
        brute_source='''
def solve(instance):
    s, k = instance["s"], instance["k"]
    n = len(s)
    best = 0
    for i in range(n):
        counts = {}
        most = 0
        for j in range(i, n):
            counts[s[j]] = counts.get(s[j], 0) + 1
            if counts[s[j]] > most:
                most = counts[s[j]]
            if (j - i + 1) - most <= k:
                if j - i + 1 > best:
                    best = j - i + 1
            else:
                break
    return best
''',
        optimal_source='''
def solve(instance):
    s, k = instance["s"], instance["k"]
    counts = {}
    start = 0
    most = 0
    best = 0
    for end, char in enumerate(s):
        counts[char] = counts.get(char, 0) + 1
        if counts[char] > most:
            most = counts[char]
        # A window is valid when the characters that are not the majority one
        # can all be replaced within the budget k.
        while (end - start + 1) - most > k:
            counts[s[start]] -= 1
            start += 1
            most = max(counts.values()) if counts else 0
        if end - start + 1 > best:
            best = end - start + 1
    return best
''',
        approaches=[
            Approach("Every window", "O(n²)", "O(σ)", "Count inside each candidate window."),
            Approach(
                "Sliding window on (length − majority count)",
                "O(n)",
                "O(σ)",
                "That quantity is exactly the number of replacements the window would need.",
                optimal=True,
            ),
        ],
    )
)


# ---------------------------------------------------------------------------
# 643. Maximum Average Subarray I
# ---------------------------------------------------------------------------


def _max_average_instance(size: int, seed: int) -> dict[str, Any]:
    rng = random.Random(seed)
    n = max(8, size)
    return {"nums": [rng.randint(-100, 100) for _ in range(n)], "k": max(2, n // 4)}


def _max_average_reference(instance: dict[str, Any]) -> float:
    nums, k = instance["nums"], instance["k"]
    window = sum(nums[:k])
    best = window
    for index in range(k, len(nums)):
        window += nums[index] - nums[index - k]
        best = max(best, window)
    return round(best / k, 6)


register(
    Problem(
        id=643,
        slug="maximum-average-subarray",
        title="Maximum Average Subarray I",
        difficulty="Easy",
        family="sliding-window",
        tags=("array", "sliding-window"),
        statement=(
            "Return the largest average obtainable from any contiguous block of "
            "exactly k values. Round the result to six decimal places."
        ),
        entry="findMaxAverage",
        args=("nums", "k"),
        signature="findMaxAverage(self, nums: List[int], k: int) -> float",
        scale_note="n is the length of nums.",
        instance_fn=_max_average_instance,
        reference_fn=_max_average_reference,
        sizes=QUAD,
        compare=lambda got, want: abs(float(got) - float(want)) < 1e-5,
        brute_source='''
def solve(instance):
    nums, k = instance["nums"], instance["k"]
    best = None
    for i in range(len(nums) - k + 1):
        total = 0
        for j in range(i, i + k):
            total += nums[j]
        if best is None or total > best:
            best = total
    return round(best / k, 6)
''',
        optimal_source='''
def solve(instance):
    nums, k = instance["nums"], instance["k"]
    window = sum(nums[:k])
    best = window
    for index in range(k, len(nums)):
        window += nums[index] - nums[index - k]   # add one, drop one
        if window > best:
            best = window
    return round(best / k, 6)
''',
        approaches=[
            Approach("Sum each window from scratch", "O(n·k)", "O(1)", "Recomputes k additions per position."),
            Approach(
                "Rolling window sum",
                "O(n)",
                "O(1)",
                "Consecutive windows differ by one entering and one leaving value.",
                optimal=True,
            ),
        ],
    )
)


# ---------------------------------------------------------------------------
# 567. Permutation in String
# ---------------------------------------------------------------------------


def _permutation_instance(size: int, seed: int) -> dict[str, Any]:
    rng = random.Random(seed)
    n = max(32, size)
    # A wide alphabet and a long pattern together make an accidental match
    # vanishingly unlikely. Over five letters with a six-letter pattern, random
    # text contains a matching window within the first handful of positions
    # almost every time — which would make every instance trivially true and
    # let any scan return immediately.
    alphabet = "abcdefghijkl"
    length = 10
    pattern = "".join(rng.choice(alphabet) for _ in range(length))
    text = "".join(rng.choice(alphabet) for _ in range(n))
    if rng.random() < 0.5:
        letters = list(pattern)
        rng.shuffle(letters)
        # Hide the match in the final tenth, so a left-to-right scan has to
        # traverse almost the whole text to find it.
        at = rng.randrange(max(1, int(n * 0.9)), max(2, n - length))
        text = text[:at] + "".join(letters) + text[at + length :]
    return {"s1": pattern, "s2": text}


def _permutation_reference(instance: dict[str, Any]) -> bool:
    pattern, text = instance["s1"], instance["s2"]
    m = len(pattern)
    if m > len(text):
        return False
    target: dict[str, int] = {}
    for char in pattern:
        target[char] = target.get(char, 0) + 1
    window: dict[str, int] = {}
    for index, char in enumerate(text):
        window[char] = window.get(char, 0) + 1
        if index >= m:
            drop = text[index - m]
            window[drop] -= 1
            if window[drop] == 0:
                del window[drop]
        if window == target:
            return True
    return False


register(
    Problem(
        id=567,
        slug="permutation-in-string",
        title="Permutation in String",
        difficulty="Medium",
        family="sliding-window",
        tags=("string", "sliding-window", "hash-table", "two-pointers"),
        statement=(
            "Decide whether any rearrangement of the first string appears as a "
            "contiguous block inside the second."
        ),
        entry="checkInclusion",
        args=("s1", "s2"),
        signature="checkInclusion(self, s1: str, s2: str) -> bool",
        scale_note="n is the length of s2.",
        instance_fn=_permutation_instance,
        reference_fn=_permutation_reference,
        sizes=(2000, 8000, 32000, 128000),
        brute_source='''
def solve(instance):
    pattern, text = instance["s1"], instance["s2"]
    m = len(pattern)
    target = sorted(pattern)
    for i in range(len(text) - m + 1):
        if sorted(text[i:i + m]) == target:    # re-sorts every window
            return True
    return False
''',
        optimal_source='''
def solve(instance):
    pattern, text = instance["s1"], instance["s2"]
    m = len(pattern)
    if m > len(text):
        return False
    target = {}
    for char in pattern:
        target[char] = target.get(char, 0) + 1
    window = {}
    for index, char in enumerate(text):
        window[char] = window.get(char, 0) + 1
        if index >= m:
            drop = text[index - m]
            window[drop] -= 1
            if window[drop] == 0:
                del window[drop]
        if window == target:
            return True
    return False
''',
        approaches=[
            Approach("Sort every window", "O(n·m log m)", "O(m)", "Correct, and needlessly re-sorts overlapping windows."),
            Approach(
                "Fixed-width sliding window of counts",
                "O(n)",
                "O(σ)",
                "Consecutive windows differ by one character in and one out.",
                optimal=True,
            ),
        ],
    )
)


# ---------------------------------------------------------------------------
# 239. Sliding Window Maximum
# ---------------------------------------------------------------------------


def _window_max_instance(size: int, seed: int) -> dict[str, Any]:
    rng = random.Random(seed)
    n = max(8, size)
    return {"nums": [rng.randint(-1000, 1000) for _ in range(n)], "k": max(2, n // 8)}


def _window_max_reference(instance: dict[str, Any]) -> list[int]:
    from collections import deque

    nums, k = instance["nums"], instance["k"]
    window: deque[int] = deque()
    out: list[int] = []
    for index, value in enumerate(nums):
        while window and nums[window[-1]] <= value:
            window.pop()
        window.append(index)
        if window[0] <= index - k:
            window.popleft()
        if index >= k - 1:
            out.append(nums[window[0]])
    return out


register(
    Problem(
        id=239,
        slug="sliding-window-maximum",
        title="Sliding Window Maximum",
        difficulty="Hard",
        family="sliding-window",
        tags=("array", "sliding-window", "heap", "monotonic-queue"),
        statement=(
            "A window of width k slides from left to right. Return the maximum value "
            "inside the window at each of its positions."
        ),
        entry="maxSlidingWindow",
        args=("nums", "k"),
        signature="maxSlidingWindow(self, nums: List[int], k: int) -> List[int]",
        scale_note="n is the length of nums.",
        instance_fn=_window_max_instance,
        reference_fn=_window_max_reference,
        sizes=QUAD,
        brute_source='''
def solve(instance):
    nums, k = instance["nums"], instance["k"]
    out = []
    for i in range(len(nums) - k + 1):
        best = nums[i]
        for j in range(i, i + k):
            if nums[j] > best:
                best = nums[j]
        out.append(best)
    return out
''',
        optimal_source='''
from collections import deque


def solve(instance):
    nums, k = instance["nums"], instance["k"]
    window = deque()          # holds indices, values decreasing
    out = []
    for index, value in enumerate(nums):
        # Anything smaller than the incoming value can never be a maximum again.
        while window and nums[window[-1]] <= value:
            window.pop()
        window.append(index)
        if window[0] <= index - k:
            window.popleft()
        if index >= k - 1:
            out.append(nums[window[0]])
    return out
''',
        approaches=[
            Approach("Scan each window", "O(n·k)", "O(1)", "Fine for small k, hopeless for large."),
            Approach("Max-heap with lazy deletion", "O(n log n)", "O(n)", "Discard stale entries as they surface."),
            Approach(
                "Monotonic deque",
                "O(n)",
                "O(k)",
                "Each index is pushed and popped at most once, so the total work is linear.",
                optimal=True,
            ),
        ],
        hints=("If a smaller value sits to the left of a larger one, can it ever be the answer again?",),
    )
)

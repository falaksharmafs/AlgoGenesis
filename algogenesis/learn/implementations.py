"""Multi-language implementations.

Python, C++ and Java only — those are the three toolchains present, and every
implementation here is compiled and executed by ``tools/verify_impls.py``
before it ships. Languages we cannot run are not shown at all, because code
displayed as authoritative but never executed is exactly the kind of thing this
project refuses to do elsewhere.

Contract, so one harness can drive every entry:

    sorts     Python  def sort_array(a: list[int]) -> list[int]
              C++     std::vector<int> sortArray(std::vector<int> a)
              Java    static int[] sortArray(int[] a)

    searches  Python  def search(a: list[int], target: int) -> int
              C++     int search(std::vector<int>& a, int target)
              Java    static int search(int[] a, int target)
"""

from __future__ import annotations

LANGUAGES = ("python", "cpp", "java")

LANGUAGE_LABEL = {"python": "Python", "cpp": "C++", "java": "Java"}


# ===========================================================================
# Harnesses — used only for verification, never shown to the reader.
# ===========================================================================

HARNESS = {
    "python": {
        "sort": '''
{CODE}

if __name__ == "__main__":
    import random, sys
    rng = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 7)
    ok = True
    for trial in range(60):
        n = rng.randint(0, 40)
        data = [rng.randint(-50, 50) for _ in range(n)]
        got = sort_array(list(data))
        if list(got) != sorted(data):
            ok = False
            print("MISMATCH", data, got)
            break
    print("OK" if ok else "FAIL")
''',
        "search": '''
{CODE}

if __name__ == "__main__":
    import random, sys
    rng = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 7)
    ok = True
    for trial in range(60):
        n = rng.randint(1, 40)
        data = sorted(rng.sample(range(200), n))
        target = data[rng.randrange(n)] if rng.random() < 0.7 else 999
        got = search(list(data), target)
        want = data.index(target) if target in data else -1
        if got != want:
            ok = False
            print("MISMATCH", data, target, got, want)
            break
    print("OK" if ok else "FAIL")
''',
    },
    "cpp": {
        "sort": '''
#include <bits/stdc++.h>
using namespace std;

{CODE}

int main() {{
    mt19937 rng(7);
    bool ok = true;
    for (int trial = 0; trial < 60 && ok; ++trial) {{
        int n = rng() % 41;
        vector<int> data(n);
        for (int i = 0; i < n; ++i) data[i] = (int)(rng() % 101) - 50;
        vector<int> want = data;
        sort(want.begin(), want.end());
        vector<int> got = sortArray(data);
        if (got != want) {{ ok = false; cout << "MISMATCH" << endl; }}
    }}
    cout << (ok ? "OK" : "FAIL") << endl;
    return 0;
}}
''',
        "search": '''
#include <bits/stdc++.h>
using namespace std;

{CODE}

int main() {{
    mt19937 rng(7);
    bool ok = true;
    for (int trial = 0; trial < 60 && ok; ++trial) {{
        int n = (int)(rng() % 40) + 1;
        set<int> pool;
        while ((int)pool.size() < n) pool.insert((int)(rng() % 200));
        vector<int> data(pool.begin(), pool.end());
        int target = (rng() % 10 < 7) ? data[rng() % data.size()] : 999;
        int want = -1;
        for (int i = 0; i < (int)data.size(); ++i) if (data[i] == target) {{ want = i; break; }}
        int got = search(data, target);
        if (got != want) {{ ok = false; cout << "MISMATCH" << endl; }}
    }}
    cout << (ok ? "OK" : "FAIL") << endl;
    return 0;
}}
''',
    },
    "java": {
        "sort": '''
import java.util.*;

public class Main {{
{CODE}

    public static void main(String[] args) {{
        Random rng = new Random(7);
        boolean ok = true;
        for (int trial = 0; trial < 60 && ok; trial++) {{
            int n = rng.nextInt(41);
            int[] data = new int[n];
            for (int i = 0; i < n; i++) data[i] = rng.nextInt(101) - 50;
            int[] want = data.clone();
            Arrays.sort(want);
            int[] got = sortArray(data.clone());
            if (!Arrays.equals(got, want)) {{ ok = false; System.out.println("MISMATCH"); }}
        }}
        System.out.println(ok ? "OK" : "FAIL");
    }}
}}
''',
        "search": '''
import java.util.*;

public class Main {{
{CODE}

    public static void main(String[] args) {{
        Random rng = new Random(7);
        boolean ok = true;
        for (int trial = 0; trial < 60 && ok; trial++) {{
            int n = rng.nextInt(40) + 1;
            TreeSet<Integer> pool = new TreeSet<>();
            while (pool.size() < n) pool.add(rng.nextInt(200));
            int[] data = new int[pool.size()];
            int k = 0;
            for (int v : pool) data[k++] = v;
            int target = rng.nextInt(10) < 7 ? data[rng.nextInt(data.length)] : 999;
            int want = -1;
            for (int i = 0; i < data.length; i++) if (data[i] == target) {{ want = i; break; }}
            int got = search(data.clone(), target);
            if (got != want) {{ ok = false; System.out.println("MISMATCH"); }}
        }}
        System.out.println(ok ? "OK" : "FAIL");
    }}
}}
''',
    },
}


# ===========================================================================
# Implementations
# ===========================================================================

IMPL: dict[str, dict[str, str]] = {}

IMPL["bubble-sort"] = {
    "kind": "sort",
    "python": '''def sort_array(a):
    n = len(a)
    for end in range(n - 1, 0, -1):
        swapped = False
        for j in range(end):
            if a[j] > a[j + 1]:
                a[j], a[j + 1] = a[j + 1], a[j]
                swapped = True
        if not swapped:          # a clean pass means we are done
            break
    return a''',
    "cpp": '''vector<int> sortArray(vector<int> a) {
    int n = (int)a.size();
    for (int end = n - 1; end > 0; --end) {
        bool swapped = false;
        for (int j = 0; j < end; ++j) {
            if (a[j] > a[j + 1]) {
                swap(a[j], a[j + 1]);
                swapped = true;
            }
        }
        if (!swapped) break;     // a clean pass means we are done
    }
    return a;
}''',
    "java": '''    static int[] sortArray(int[] a) {
        int n = a.length;
        for (int end = n - 1; end > 0; end--) {
            boolean swapped = false;
            for (int j = 0; j < end; j++) {
                if (a[j] > a[j + 1]) {
                    int tmp = a[j]; a[j] = a[j + 1]; a[j + 1] = tmp;
                    swapped = true;
                }
            }
            if (!swapped) break;   // a clean pass means we are done
        }
        return a;
    }''',
}

IMPL["selection-sort"] = {
    "kind": "sort",
    "python": '''def sort_array(a):
    n = len(a)
    for i in range(n - 1):
        smallest = i
        for j in range(i + 1, n):
            if a[j] < a[smallest]:
                smallest = j
        if smallest != i:
            a[i], a[smallest] = a[smallest], a[i]
    return a''',
    "cpp": '''vector<int> sortArray(vector<int> a) {
    int n = (int)a.size();
    for (int i = 0; i + 1 < n; ++i) {
        int smallest = i;
        for (int j = i + 1; j < n; ++j)
            if (a[j] < a[smallest]) smallest = j;
        if (smallest != i) swap(a[i], a[smallest]);
    }
    return a;
}''',
    "java": '''    static int[] sortArray(int[] a) {
        int n = a.length;
        for (int i = 0; i + 1 < n; i++) {
            int smallest = i;
            for (int j = i + 1; j < n; j++)
                if (a[j] < a[smallest]) smallest = j;
            if (smallest != i) {
                int tmp = a[i]; a[i] = a[smallest]; a[smallest] = tmp;
            }
        }
        return a;
    }''',
}

IMPL["insertion-sort"] = {
    "kind": "sort",
    "python": '''def sort_array(a):
    for i in range(1, len(a)):
        value = a[i]
        j = i - 1
        # Shift larger elements right rather than swapping repeatedly.
        while j >= 0 and a[j] > value:
            a[j + 1] = a[j]
            j -= 1
        a[j + 1] = value
    return a''',
    "cpp": '''vector<int> sortArray(vector<int> a) {
    for (int i = 1; i < (int)a.size(); ++i) {
        int value = a[i];
        int j = i - 1;
        // Shift larger elements right rather than swapping repeatedly.
        while (j >= 0 && a[j] > value) {
            a[j + 1] = a[j];
            --j;
        }
        a[j + 1] = value;
    }
    return a;
}''',
    "java": '''    static int[] sortArray(int[] a) {
        for (int i = 1; i < a.length; i++) {
            int value = a[i];
            int j = i - 1;
            // Shift larger elements right rather than swapping repeatedly.
            while (j >= 0 && a[j] > value) {
                a[j + 1] = a[j];
                j--;
            }
            a[j + 1] = value;
        }
        return a;
    }''',
}

IMPL["merge-sort"] = {
    "kind": "sort",
    "python": '''def sort_array(a):
    if len(a) <= 1:
        return a

    def merge(left, right):
        out = []
        i = j = 0
        while i < len(left) and j < len(right):
            # `<=` is what makes this sort stable.
            if left[i] <= right[j]:
                out.append(left[i]); i += 1
            else:
                out.append(right[j]); j += 1
        out.extend(left[i:])
        out.extend(right[j:])
        return out

    mid = len(a) // 2
    return merge(sort_array(a[:mid]), sort_array(a[mid:]))''',
    "cpp": '''void mergeInto(vector<int>& a, int lo, int mid, int hi, vector<int>& buf) {
    int i = lo, j = mid, k = lo;
    while (i < mid && j < hi)
        buf[k++] = (a[i] <= a[j]) ? a[i++] : a[j++];   // <= keeps it stable
    while (i < mid) buf[k++] = a[i++];
    while (j < hi)  buf[k++] = a[j++];
    for (int x = lo; x < hi; ++x) a[x] = buf[x];
}

void mergeSort(vector<int>& a, int lo, int hi, vector<int>& buf) {
    if (hi - lo <= 1) return;
    int mid = lo + (hi - lo) / 2;        // never (lo + hi) / 2 — that overflows
    mergeSort(a, lo, mid, buf);
    mergeSort(a, mid, hi, buf);
    mergeInto(a, lo, mid, hi, buf);
}

vector<int> sortArray(vector<int> a) {
    vector<int> buf(a.size());
    mergeSort(a, 0, (int)a.size(), buf);
    return a;
}''',
    "java": '''    static void mergeInto(int[] a, int lo, int mid, int hi, int[] buf) {
        int i = lo, j = mid, k = lo;
        while (i < mid && j < hi)
            buf[k++] = (a[i] <= a[j]) ? a[i++] : a[j++];   // <= keeps it stable
        while (i < mid) buf[k++] = a[i++];
        while (j < hi)  buf[k++] = a[j++];
        System.arraycopy(buf, lo, a, lo, hi - lo);
    }

    static void mergeSort(int[] a, int lo, int hi, int[] buf) {
        if (hi - lo <= 1) return;
        int mid = lo + (hi - lo) / 2;      // never (lo + hi) / 2 — that overflows
        mergeSort(a, lo, mid, buf);
        mergeSort(a, mid, hi, buf);
        mergeInto(a, lo, mid, hi, buf);
    }

    static int[] sortArray(int[] a) {
        mergeSort(a, 0, a.length, new int[a.length]);
        return a;
    }''',
}

IMPL["quick-sort"] = {
    "kind": "sort",
    "python": '''def sort_array(a):
    def partition(lo, hi):
        # Median of three guards against the sorted-input worst case.
        mid = lo + (hi - lo) // 2
        if a[mid] < a[lo]:   a[mid], a[lo] = a[lo], a[mid]
        if a[hi] < a[lo]:    a[hi], a[lo] = a[lo], a[hi]
        if a[hi] < a[mid]:   a[hi], a[mid] = a[mid], a[hi]
        a[mid], a[hi] = a[hi], a[mid]
        pivot = a[hi]

        boundary = lo
        for j in range(lo, hi):
            if a[j] < pivot:
                a[boundary], a[j] = a[j], a[boundary]
                boundary += 1
        a[boundary], a[hi] = a[hi], a[boundary]
        return boundary

    def sort(lo, hi):
        while lo < hi:
            split = partition(lo, hi)
            # Recurse into the smaller side, loop on the larger: O(log n) stack.
            if split - lo < hi - split:
                sort(lo, split - 1)
                lo = split + 1
            else:
                sort(split + 1, hi)
                hi = split - 1

    sort(0, len(a) - 1)
    return a''',
    "cpp": '''int partitionRange(vector<int>& a, int lo, int hi) {
    int mid = lo + (hi - lo) / 2;              // median of three
    if (a[mid] < a[lo]) swap(a[mid], a[lo]);
    if (a[hi] < a[lo])  swap(a[hi], a[lo]);
    if (a[hi] < a[mid]) swap(a[hi], a[mid]);
    swap(a[mid], a[hi]);
    int pivot = a[hi], boundary = lo;
    for (int j = lo; j < hi; ++j)
        if (a[j] < pivot) swap(a[boundary++], a[j]);
    swap(a[boundary], a[hi]);
    return boundary;
}

void quickSort(vector<int>& a, int lo, int hi) {
    while (lo < hi) {
        int split = partitionRange(a, lo, hi);
        // Recurse into the smaller side, loop on the larger: O(log n) stack.
        if (split - lo < hi - split) { quickSort(a, lo, split - 1); lo = split + 1; }
        else                          { quickSort(a, split + 1, hi); hi = split - 1; }
    }
}

vector<int> sortArray(vector<int> a) {
    quickSort(a, 0, (int)a.size() - 1);
    return a;
}''',
    "java": '''    static void sw(int[] a, int i, int j) { int t = a[i]; a[i] = a[j]; a[j] = t; }

    static int partitionRange(int[] a, int lo, int hi) {
        int mid = lo + (hi - lo) / 2;             // median of three
        if (a[mid] < a[lo]) sw(a, mid, lo);
        if (a[hi] < a[lo])  sw(a, hi, lo);
        if (a[hi] < a[mid]) sw(a, hi, mid);
        sw(a, mid, hi);
        int pivot = a[hi], boundary = lo;
        for (int j = lo; j < hi; j++)
            if (a[j] < pivot) sw(a, boundary++, j);
        sw(a, boundary, hi);
        return boundary;
    }

    static void quickSort(int[] a, int lo, int hi) {
        while (lo < hi) {
            int split = partitionRange(a, lo, hi);
            // Recurse into the smaller side, loop on the larger: O(log n) stack.
            if (split - lo < hi - split) { quickSort(a, lo, split - 1); lo = split + 1; }
            else                          { quickSort(a, split + 1, hi); hi = split - 1; }
        }
    }

    static int[] sortArray(int[] a) {
        quickSort(a, 0, a.length - 1);
        return a;
    }''',
}

IMPL["heap-sort"] = {
    "kind": "sort",
    "python": '''def sort_array(a):
    n = len(a)

    def sift_down(root, end):
        while True:
            child = 2 * root + 1          # zero-based children: 2i+1, 2i+2
            if child > end:
                return
            if child + 1 <= end and a[child] < a[child + 1]:
                child += 1
            if a[root] < a[child]:
                a[root], a[child] = a[child], a[root]
                root = child
            else:
                return

    # Floyd's bottom-up build: O(n), not O(n log n).
    for start in range(n // 2 - 1, -1, -1):
        sift_down(start, n - 1)

    for end in range(n - 1, 0, -1):
        a[0], a[end] = a[end], a[0]
        sift_down(0, end - 1)
    return a''',
    "cpp": '''void siftDown(vector<int>& a, int root, int end) {
    while (true) {
        int child = 2 * root + 1;            // zero-based children: 2i+1, 2i+2
        if (child > end) return;
        if (child + 1 <= end && a[child] < a[child + 1]) ++child;
        if (a[root] < a[child]) { swap(a[root], a[child]); root = child; }
        else return;
    }
}

vector<int> sortArray(vector<int> a) {
    int n = (int)a.size();
    // Floyd's bottom-up build: O(n), not O(n log n).
    for (int start = n / 2 - 1; start >= 0; --start) siftDown(a, start, n - 1);
    for (int end = n - 1; end > 0; --end) {
        swap(a[0], a[end]);
        siftDown(a, 0, end - 1);
    }
    return a;
}''',
    "java": '''    static void siftDown(int[] a, int root, int end) {
        while (true) {
            int child = 2 * root + 1;        // zero-based children: 2i+1, 2i+2
            if (child > end) return;
            if (child + 1 <= end && a[child] < a[child + 1]) child++;
            if (a[root] < a[child]) {
                int t = a[root]; a[root] = a[child]; a[child] = t;
                root = child;
            } else return;
        }
    }

    static int[] sortArray(int[] a) {
        int n = a.length;
        // Floyd's bottom-up build: O(n), not O(n log n).
        for (int start = n / 2 - 1; start >= 0; start--) siftDown(a, start, n - 1);
        for (int end = n - 1; end > 0; end--) {
            int t = a[0]; a[0] = a[end]; a[end] = t;
            siftDown(a, 0, end - 1);
        }
        return a;
    }''',
}

IMPL["counting-sort"] = {
    "kind": "sort",
    "python": '''def sort_array(a):
    if not a:
        return a
    lowest, highest = min(a), max(a)
    counts = [0] * (highest - lowest + 1)   # offset by min so negatives work
    for value in a:
        counts[value - lowest] += 1

    write = 0
    for offset, count in enumerate(counts):
        for _ in range(count):
            a[write] = offset + lowest
            write += 1
    return a''',
    "cpp": '''vector<int> sortArray(vector<int> a) {
    if (a.empty()) return a;
    int lowest = *min_element(a.begin(), a.end());
    int highest = *max_element(a.begin(), a.end());
    vector<int> counts(highest - lowest + 1, 0);   // offset by min so negatives work
    for (int v : a) counts[v - lowest]++;

    int write = 0;
    for (int offset = 0; offset < (int)counts.size(); ++offset)
        for (int c = 0; c < counts[offset]; ++c)
            a[write++] = offset + lowest;
    return a;
}''',
    "java": '''    static int[] sortArray(int[] a) {
        if (a.length == 0) return a;
        int lowest = a[0], highest = a[0];
        for (int v : a) { lowest = Math.min(lowest, v); highest = Math.max(highest, v); }
        int[] counts = new int[highest - lowest + 1];   // offset by min so negatives work
        for (int v : a) counts[v - lowest]++;

        int write = 0;
        for (int offset = 0; offset < counts.length; offset++)
            for (int c = 0; c < counts[offset]; c++)
                a[write++] = offset + lowest;
        return a;
    }''',
}

IMPL["binary-search"] = {
    "kind": "search",
    "python": '''def search(a, target):
    lo, hi = 0, len(a) - 1
    while lo <= hi:
        mid = lo + (hi - lo) // 2      # never (lo + hi) // 2 — that overflows
        if a[mid] == target:
            return mid
        if a[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1''',
    "cpp": '''int search(vector<int>& a, int target) {
    int lo = 0, hi = (int)a.size() - 1;
    while (lo <= hi) {
        int mid = lo + (hi - lo) / 2;   // never (lo + hi) / 2 — that overflows
        if (a[mid] == target) return mid;
        if (a[mid] < target) lo = mid + 1;
        else                 hi = mid - 1;
    }
    return -1;
}''',
    "java": '''    static int search(int[] a, int target) {
        int lo = 0, hi = a.length - 1;
        while (lo <= hi) {
            int mid = lo + (hi - lo) / 2;   // never (lo + hi) / 2 — the JDK bug
            if (a[mid] == target) return mid;
            if (a[mid] < target) lo = mid + 1;
            else                 hi = mid - 1;
        }
        return -1;
    }''',
}

IMPL["linear-search"] = {
    "kind": "search",
    "python": '''def search(a, target):
    for i in range(len(a)):
        if a[i] == target:
            return i
    return -1''',
    "cpp": '''int search(vector<int>& a, int target) {
    for (int i = 0; i < (int)a.size(); ++i)
        if (a[i] == target) return i;
    return -1;
}''',
    "java": '''    static int search(int[] a, int target) {
        for (int i = 0; i < a.length; i++)
            if (a[i] == target) return i;
        return -1;
    }''',
}


def implementations_for(slug: str) -> dict[str, str]:
    """Display sources for one algorithm, keyed by language."""
    entry = IMPL.get(slug, {})
    return {lang: entry[lang] for lang in LANGUAGES if lang in entry}


def kind_of(slug: str) -> str:
    return IMPL.get(slug, {}).get("kind", "sort")

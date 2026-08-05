"""Infer the complexity a piece of code actually exhibits.

People are often wrong about what they wrote. A solution described as
"O(n log n)" that quietly calls ``list.index`` inside a loop is quadratic, and
no amount of reasoning about the source says so as plainly as the clock does.

Method: fit ``log(time)`` against ``log(n)`` by least squares. For any cost of
the form t = k·nᵖ that regression recovers p directly, and p is a single
interpretable number rather than a label. Each candidate curve's *expected*
slope is then computed over the same size range actually measured — so the
comparison adapts to the sweep instead of assuming an asymptotic limit the
data never reaches.

This is evidence, not proof, and it is labelled that way wherever it surfaces.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Callable, Optional, Sequence

#: Candidate growth curves, cheapest first.
CURVES: dict[str, Callable[[float], float]] = {
    "O(1)": lambda n: 1.0,
    "O(log n)": lambda n: math.log2(max(2.0, n)),
    "O(n)": lambda n: n,
    "O(n log n)": lambda n: n * math.log2(max(2.0, n)),
    "O(n^1.5)": lambda n: n**1.5,
    "O(n²)": lambda n: n * n,
    "O(n³)": lambda n: n * n * n,
}

ORDER = list(CURVES.keys())


@dataclass
class ComplexityFit:
    """What the measurements say about how this code grows."""

    best: str = "unknown"
    exponent: float = 0.0
    r_squared: float = 0.0
    runner_up: str = ""
    ambiguous_with: str = ""
    growth_ratio: float = 0.0
    size_ratio: float = 0.0
    confident: bool = False
    note: str = ""
    expected_slopes: dict[str, float] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {
            "best": self.best,
            "exponent": self.exponent,
            "r_squared": self.r_squared,
            "runner_up": self.runner_up,
            "ambiguous_with": self.ambiguous_with,
            "growth_ratio": self.growth_ratio,
            "size_ratio": self.size_ratio,
            "confident": self.confident,
            "note": self.note,
            "expected_slopes": self.expected_slopes,
        }

    @property
    def label(self) -> str:
        """How to present the reading, ambiguity included, cheapest class first."""
        if self.best == "unknown":
            return "unknown"
        if self.ambiguous_with:
            low, high = sorted([self.best, self.ambiguous_with], key=ORDER.index)
            return f"{low} – {high}"
        return self.best


def _expected_slope(curve: Callable[[float], float], lo: float, hi: float) -> float:
    """The log-log slope this curve would show over exactly this size range."""
    low, high = curve(lo), curve(hi)
    if low <= 0 or high <= 0 or hi <= lo:
        return 0.0
    return math.log(high / low) / math.log(hi / lo)


def _regress(xs: Sequence[float], ys: Sequence[float]) -> tuple[float, float]:
    """Ordinary least squares. Returns (slope, R²)."""
    n = len(xs)
    mean_x = sum(xs) / n
    mean_y = sum(ys) / n
    sxx = sum((x - mean_x) ** 2 for x in xs)
    if sxx <= 1e-12:
        return 0.0, 0.0
    sxy = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
    slope = sxy / sxx

    intercept = mean_y - slope * mean_x
    ss_total = sum((y - mean_y) ** 2 for y in ys)
    ss_residual = sum((y - (slope * x + intercept)) ** 2 for x, y in zip(xs, ys))
    if ss_total <= 1e-12:
        return slope, 1.0 if ss_residual <= 1e-12 else 0.0
    return slope, max(0.0, 1.0 - ss_residual / ss_total)


def fit_complexity(points: Sequence[dict[str, Any]], *, key: str = "candidate_ms") -> ComplexityFit:
    """Work out which growth curve the measurements are most consistent with."""
    usable = sorted(
        (float(p["size"]), float(p[key]))
        for p in points
        if p.get("size") and p.get(key) is not None and float(p[key]) > 0
    )
    fit = ComplexityFit()

    if len(usable) < 3:
        fit.note = "At least three measured sizes are needed to read a growth curve."
        return fit

    sizes = [n for n, _ in usable]
    times = [t for _, t in usable]
    fit.size_ratio = round(sizes[-1] / sizes[0], 2) if sizes[0] else 0.0
    fit.growth_ratio = round(times[-1] / times[0], 2) if times[0] else 0.0

    # Sub-millisecond timings are dominated by interpreter noise, not by the
    # algorithm, and will happily fit anything at all.
    if max(times) < 1.0:
        fit.note = (
            "Every measurement finished in under a millisecond, which is close to "
            "timing noise. No shape can be read from this reliably."
        )
        return fit

    slope, r_squared = _regress([math.log(n) for n in sizes], [math.log(t) for t in times])
    fit.exponent = round(slope, 3)
    fit.r_squared = round(r_squared, 4)

    lo, hi = sizes[0], sizes[-1]
    expected = {name: _expected_slope(curve, lo, hi) for name, curve in CURVES.items()}
    fit.expected_slopes = {name: round(value, 3) for name, value in expected.items()}

    ranked = sorted(expected.items(), key=lambda item: abs(item[1] - slope))
    fit.best = ranked[0][0]
    fit.runner_up = ranked[1][0] if len(ranked) > 1 else ""

    best_gap = abs(expected[fit.best] - slope)
    runner_gap = abs(expected[fit.runner_up] - slope) if fit.runner_up else 99.0

    # Adjacent curves are genuinely inseparable over a short sweep — O(n) and
    # O(n log n) differ by only ~0.14 in slope across a 16x range, which is
    # less than the overhead a real interpreter adds. Report the bracket rather
    # than inventing precision the measurement does not support.
    if runner_gap - best_gap < 0.12 and fit.runner_up:
        pair = sorted([fit.best, fit.runner_up], key=ORDER.index)
        fit.ambiguous_with = pair[1] if pair[0] == fit.best else pair[0]

    fit.confident = r_squared >= 0.95 and best_gap <= 0.28

    if not fit.confident:
        if r_squared < 0.95:
            fit.note = (
                f"The timings do not follow a clean power law (R² = {r_squared:.3f}), so "
                f"the growth rate cannot be read from them. Runtime here is probably "
                f"dominated by something other than input size."
            )
        else:
            fit.note = (
                f"Measured exponent {slope:.2f} does not sit close to any standard "
                f"complexity class over this range."
            )
        return fit

    shape = fit.label
    fit.note = (
        f"Runtime grew {fit.growth_ratio:.1f}× while n grew {fit.size_ratio:.0f}×. "
        f"The log-log slope is {slope:.2f}, which matches {shape} "
        f"(R² = {r_squared:.3f})."
    )
    if fit.ambiguous_with:
        fit.note += (
            f" These two are only {abs(expected[fit.best] - expected[fit.ambiguous_with]):.2f} "
            f"apart in slope over this range, so the sweep cannot separate them."
        )
    return fit


# ---------------------------------------------------------------------------
# Setting the measurement against what the code claims
# ---------------------------------------------------------------------------

_ALIASES = {
    "o(n^2)": "O(n²)",
    "o(n2)": "O(n²)",
    "o(n**2)": "O(n²)",
    "o(nlogn)": "O(n log n)",
    "o(n*logn)": "O(n log n)",
    "o(n*log(n))": "O(n log n)",
    "o(n^3)": "O(n³)",
    "o(n**3)": "O(n³)",
    "o(logn)": "O(log n)",
    "o(1)": "O(1)",
    "o(n)": "O(n)",
    "o(n^1.5)": "O(n^1.5)",
    "o(nsqrtn)": "O(n^1.5)",
}


def normalise_claim(claimed: str) -> str:
    key = (claimed or "").lower().replace(" ", "")
    if key in _ALIASES:
        return _ALIASES[key]
    for name in ORDER:
        if name.lower().replace(" ", "") == key:
            return name
    return claimed.strip()


def compare_to_claim(fit: ComplexityFit, claimed: Optional[str]) -> dict[str, Any]:
    """Set measured behaviour against the complexity the solution claims."""
    result: dict[str, Any] = {
        "agrees": None,
        "claimed": claimed or "",
        "measured": fit.label,
        "verdict": "",
        "severity": "info",
    }
    if not claimed:
        return result
    if not fit.confident:
        result["verdict"] = (
            "The measurements were not clean enough to check this claim against."
        )
        return result

    claim = normalise_claim(claimed)
    if claim not in ORDER:
        result["verdict"] = f"Measured {fit.label}; the stated bound was not recognised."
        return result

    claimed_rank = ORDER.index(claim)
    # When the reading is ambiguous, the claim agrees if it matches either end.
    candidates = {fit.best}
    if fit.ambiguous_with:
        candidates.add(fit.ambiguous_with)

    if claim in candidates:
        result["agrees"] = True
        result["severity"] = "good"
        result["verdict"] = f"The measurements agree with the stated {claim}."
        return result

    measured_rank = ORDER.index(fit.best)
    result["agrees"] = False
    if measured_rank > claimed_rank:
        result["severity"] = "bad"
        result["verdict"] = (
            f"This is described as {claim}, but on real input it behaves like "
            f"{fit.label}. Something in the implementation costs more than intended — "
            f"a linear-time operation inside a loop is the usual cause."
        )
    else:
        result["severity"] = "info"
        result["verdict"] = (
            f"This is described as {claim} but measures faster, like {fit.label}. "
            f"The stated bound is loose for these instances."
        )
    return result

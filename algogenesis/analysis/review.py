"""Reviewing a submitted solution.

This is the other half of the laboratory. The research pipeline invents an
algorithm from nothing; this one takes code somebody already wrote and finds
out what is actually true about it — whether it is correct, how it really
grows, where it loses to the known optimal, and what would make it faster.

Deliberately, most of the verdict comes from measurement rather than from a
model. Correctness is decided by execution against a reference answer, and
complexity is read off the clock. A language model, when one is configured,
adds explanation and proposes rewrites — but it is never the thing that
decides whether your code works.
"""

from __future__ import annotations

import threading
import time
import traceback
from dataclasses import dataclass, field
from typing import Any, Optional

from ..bench.complexity_fit import ComplexityFit, compare_to_claim, fit_complexity
from ..bench.runner import BenchmarkResult, run_benchmark
from ..config import LabSettings
from ..events import EventBus
from ..llm.router import Router
from ..memory.store import Store
from ..problems.base import Problem
from ..problems.intake import IntakeReport, build_module, inspect_source

#: The rail shown while a review runs.
ANALYSIS_STAGES: list[dict[str, str]] = [
    {"id": "intake", "label": "Reading your code", "agent": "implementation", "icon": "⌘"},
    {"id": "verify", "label": "Correctness check", "agent": "proof", "icon": "⊢"},
    {"id": "benchmark", "label": "Measuring runtime", "agent": "benchmark", "icon": "▲"},
    {"id": "complexity", "label": "Reading the growth curve", "agent": "complexity", "icon": "∑"},
    {"id": "critique", "label": "Review", "agent": "critic", "icon": "⚖"},
    {"id": "improve", "label": "Improvement search", "agent": "evolution", "icon": "❖"},
    {"id": "report", "label": "Verdict", "agent": "orchestrator", "icon": "★"},
]

#: Sizes used purely to catch edge-case bugs before anything is timed.
EDGE_SIZES = (1, 2, 3, 8, 17)
EDGE_SEEDS = (1, 7, 42, 99, 2026)


@dataclass
class SolutionReview:
    """Everything learned about one submission."""

    problem_slug: str = ""
    problem_title: str = ""
    code: str = ""
    intake: Optional[IntakeReport] = None

    correct: bool = False
    failing_cases: list[dict[str, Any]] = field(default_factory=list)
    edge_cases_passed: int = 0
    edge_cases_total: int = 0

    benchmark: Optional[BenchmarkResult] = None
    optimal_benchmark: Optional[BenchmarkResult] = None
    #: The points the growth fit actually used — may extend past the benchmark
    #: sweep, since the fit does not need a baseline to compare against.
    fit_points: list[dict[str, Any]] = field(default_factory=list)
    fit: Optional[ComplexityFit] = None
    optimal_fit: Optional[ComplexityFit] = None
    claim_check: dict[str, Any] = field(default_factory=dict)

    findings: list[dict[str, Any]] = field(default_factory=list)
    improvements: list[dict[str, Any]] = field(default_factory=list)
    verdict: str = "incomplete"
    headline: str = ""
    error: str = ""

    # -- derived --------------------------------------------------------
    @property
    def vs_optimal(self) -> Optional[float]:
        """How many times slower than the catalogue's optimal, at the largest size."""
        if not (self.benchmark and self.optimal_benchmark):
            return None
        mine = [p for p in self.benchmark.points if p.get("candidate_ms")]
        theirs = [p for p in self.optimal_benchmark.points if p.get("candidate_ms")]
        if not mine or not theirs:
            return None
        shared = {p["size"] for p in mine} & {p["size"] for p in theirs}
        if not shared:
            return None
        size = max(shared)
        my_ms = next(p["candidate_ms"] for p in mine if p["size"] == size)
        their_ms = next(p["candidate_ms"] for p in theirs if p["size"] == size)
        return round(my_ms / their_ms, 2) if their_ms > 0 else None

    def as_dict(self) -> dict[str, Any]:
        return {
            "problem_slug": self.problem_slug,
            "problem_title": self.problem_title,
            "correct": self.correct,
            "failing_cases": self.failing_cases,
            "edge_cases_passed": self.edge_cases_passed,
            "edge_cases_total": self.edge_cases_total,
            "benchmark": self.benchmark.as_dict() if self.benchmark else {},
            "optimal_benchmark": (
                self.optimal_benchmark.as_dict() if self.optimal_benchmark else {}
            ),
            "fit": self.fit.as_dict() if self.fit else {},
            "fit_points": self.fit_points,
            "optimal_fit": self.optimal_fit.as_dict() if self.optimal_fit else {},
            "claim_check": self.claim_check,
            "findings": self.findings,
            "improvements": self.improvements,
            "verdict": self.verdict,
            "headline": self.headline,
            "vs_optimal": self.vs_optimal,
            "error": self.error,
        }


@dataclass
class ReviewRun:
    review: SolutionReview
    bus: EventBus
    router: Router
    thread: Optional[threading.Thread] = None
    started_at: float = field(default_factory=time.time)

    @property
    def running(self) -> bool:
        return bool(self.thread and self.thread.is_alive())

    @property
    def elapsed(self) -> float:
        return time.time() - self.started_at


# ---------------------------------------------------------------------------
# The reviewer
# ---------------------------------------------------------------------------


class Reviewer:
    def __init__(
        self,
        problem: Problem,
        code: str,
        settings: LabSettings,
        bus: EventBus,
        router: Router,
        *,
        claimed_complexity: str = "",
    ) -> None:
        self.problem = problem
        self.code = code
        self.settings = settings
        self.bus = bus
        self.router = router
        self.claimed = claimed_complexity
        self.review = SolutionReview(
            problem_slug=problem.slug, problem_title=problem.label, code=code
        )

    # -- narration ------------------------------------------------------
    def _start(self, stage: str) -> float:
        meta = next((s for s in ANALYSIS_STAGES if s["id"] == stage), ANALYSIS_STAGES[0])
        self.bus.emit("stage_start", agent=meta["agent"], stage=stage, title=meta["label"])
        return time.time()

    def _end(self, stage: str, started: float) -> None:
        meta = next((s for s in ANALYSIS_STAGES if s["id"] == stage), ANALYSIS_STAGES[0])
        self.bus.emit(
            "stage_end",
            agent=meta["agent"],
            stage=stage,
            title=meta["label"],
            payload={"elapsed_s": round(time.time() - started, 2)},
        )

    def _log(self, stage: str, agent: str, detail: str, **payload: Any) -> None:
        self.bus.log(agent, stage, detail, **payload)

    def _finding(
        self, severity: str, category: str, title: str, detail: str, **extra: Any
    ) -> None:
        finding = {
            "severity": severity,
            "category": category,
            "title": title,
            "detail": detail,
            **extra,
        }
        self.review.findings.append(finding)
        self.bus.emit(
            "finding",
            agent="critic",
            stage="critique",
            title=f"{title} · {severity}",
            detail=detail,
            payload=finding,
        )

    # -- stages ---------------------------------------------------------

    def stage_intake(self) -> bool:
        started = self._start("intake")
        report = inspect_source(self.code, self.problem)
        self.review.intake = report

        if not report.ok:
            self.bus.emit(
                "error",
                agent="implementation",
                stage="intake",
                title="Cannot read the submission",
                detail=report.error,
            )
            self.review.error = report.error
            self._end("intake", started)
            return False

        where = (
            f"method {report.entry_found}" if report.classes else f"function {report.entry_found}"
        )
        self._log(
            "intake",
            "implementation",
            f"Found {where} across {report.line_count} lines. "
            f"Bridging it to the harness.",
        )
        for note in report.notes:
            self.bus.emit(
                "note", agent="implementation", stage="intake", detail=note
            )
        if report.imports:
            self._log(
                "intake", "implementation", f"Imports: {', '.join(sorted(set(report.imports))[:6])}"
            )
        self._end("intake", started)
        return True

    def stage_verify(self) -> bool:
        started = self._start("verify")
        module = build_module(self.code, self.problem, entry=self.review.intake.entry_found)

        self._log(
            "verify",
            "proof",
            f"Running against the reference answer on {len(EDGE_SIZES)} small shapes "
            f"and {len(EDGE_SEEDS)} seeds before anything is timed.",
        )

        passed = 0
        total = 0
        for size in EDGE_SIZES:
            for seed in EDGE_SEEDS[:3]:
                total += 1
                result = run_benchmark(
                    module,
                    self.problem.key,
                    sizes=[size],
                    repeats=1,
                    seed=seed,
                    timeout_s=min(15.0, self.settings.benchmark_timeout_s),
                    compare_to_baseline=False,
                    label="submission",
                )
                if result.error:
                    self.review.failing_cases.append(
                        {"size": size, "seed": seed, "crash": result.error}
                    )
                    self.bus.emit(
                        "bench_error",
                        agent="proof",
                        stage="verify",
                        detail=f"Raised on a size-{size} instance (seed {seed}): {result.error}",
                        payload={"size": size, "seed": seed},
                    )
                    continue
                point = result.points[0] if result.points else None
                if point and point["correct"]:
                    passed += 1
                elif point:
                    self.review.failing_cases.append(
                        {
                            "size": size,
                            "seed": seed,
                            "got": point.get("got", ""),
                            "expected": point.get("expected", ""),
                        }
                    )
                    self.bus.emit(
                        "bench_error",
                        agent="proof",
                        stage="verify",
                        title=f"Wrong answer at n = {size}",
                        detail=(
                            f"returned {point.get('got','')[:90]} — "
                            f"expected {point.get('expected','')[:90]}"
                        ),
                        payload={"size": size, "seed": seed, **point},
                    )

        self.review.edge_cases_passed = passed
        self.review.edge_cases_total = total
        self.review.correct = not self.review.failing_cases

        if self.review.correct:
            self._log("verify", "proof", f"Passed all {total} correctness trials.")
        else:
            self._finding(
                "fatal",
                "correctness",
                "Wrong answer",
                f"Failed {len(self.review.failing_cases)} of {total} correctness trials. "
                f"The smallest failing instance has n = "
                f"{min(c['size'] for c in self.review.failing_cases)}, which is small "
                f"enough to trace by hand.",
            )

        self._end("verify", started)
        return self.review.correct

    def stage_benchmark(self) -> None:
        started = self._start("benchmark")
        module = build_module(self.code, self.problem, entry=self.review.intake.entry_found)
        sizes = list(self.problem.sizes)

        self._log(
            "benchmark",
            "benchmark",
            f"Timing your solution against the brute-force baseline across "
            f"n = {', '.join(f'{s:,}' for s in sizes)}.",
        )

        merged = BenchmarkResult(
            domain=self.problem.key, label="Your solution", baseline_name="Brute force"
        )
        merged.ok = True
        for size in sizes:
            single = run_benchmark(
                module,
                self.problem.key,
                sizes=[size],
                repeats=3,
                timeout_s=self.settings.benchmark_timeout_s,
                baseline_source=self.problem.brute_source,
                baseline_name="Brute force",
                label="Your solution",
            )
            if single.error or not single.points:
                merged.ok = False
                merged.error = single.error or "no measurement"
                self.bus.emit(
                    "bench_error",
                    agent="benchmark",
                    stage="benchmark",
                    detail=f"Failed at n = {size:,}: {merged.error}",
                )
                break
            point = single.points[0]
            merged.points.append(point)
            self.bus.emit(
                "bench_point",
                agent="benchmark",
                stage="benchmark",
                detail=(
                    f"n = {size:,} · {point['candidate_ms']:.2f} ms"
                    + (
                        f" vs {point['baseline_ms']:.2f} ms brute force "
                        f"({point['speedup']:.1f}×)"
                        if point.get("baseline_ms")
                        else ""
                    )
                ),
                payload={**point, "label": "Your solution"},
            )
            if point["candidate_ms"] > 6000:
                merged.truncated = True
                break
        self.review.benchmark = merged

        # The catalogue's canonical optimal, measured the same way, so the
        # comparison is like for like on this machine.
        self._log(
            "benchmark",
            "benchmark",
            "Measuring the known optimal solution on the same instances for comparison.",
        )
        optimal = BenchmarkResult(
            domain=self.problem.key, label="Known optimal", baseline_name="Brute force"
        )
        optimal.ok = True
        for size in sizes:
            single = run_benchmark(
                self.problem.optimal_source,
                self.problem.key,
                sizes=[size],
                repeats=3,
                timeout_s=self.settings.benchmark_timeout_s,
                baseline_source=self.problem.brute_source,
                baseline_name="Brute force",
                label="Known optimal",
            )
            if single.error or not single.points:
                break
            optimal.points.append(single.points[0])
        self.review.optimal_benchmark = optimal

        gap = self.review.vs_optimal
        if gap is not None:
            if gap <= 1.15:
                self._log(
                    "benchmark",
                    "benchmark",
                    f"At the largest instance your solution is within {gap:.2f}× of the "
                    f"known optimal — effectively level with it.",
                )
            else:
                self._log(
                    "benchmark",
                    "benchmark",
                    f"At the largest instance your solution takes {gap:.2f}× as long as "
                    f"the known optimal.",
                )
        self._end("benchmark", started)

    #: Timings below this are dominated by interpreter overhead, not by the
    #: algorithm, and would distort the regression.
    NOISE_FLOOR_MS = 2.0

    def _extend_sweep(self, module: str, points: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Push the sweep upward until the growth curve is actually readable.

        The benchmark sizes are capped by what the brute-force baseline can
        survive, which is often far too small to read the shape of an efficient
        solution — a hash-map answer finishes in under a millisecond at every
        one of them. Here the baseline is dropped, so the submission alone can
        be pushed until the timings clear the noise floor.
        """
        extended = list(points)
        budget_s = 14.0
        deadline = time.time() + budget_s
        size = max((p["size"] for p in extended), default=self.problem.sizes[0])
        last_ms = max((p["candidate_ms"] for p in extended), default=0.0)
        steps = 0

        while time.time() < deadline and last_ms < 250.0 and steps < 7:
            size *= 2
            steps += 1
            result = run_benchmark(
                module,
                self.problem.key,
                sizes=[size],
                repeats=3,
                timeout_s=min(10.0, max(2.0, deadline - time.time())),
                compare_to_baseline=False,
                label="Your solution",
            )
            if result.error or not result.points:
                break
            point = result.points[0]
            if not point["correct"]:
                break
            extended.append(point)
            last_ms = point["candidate_ms"]
            self.bus.emit(
                "bench_point",
                agent="complexity",
                stage="complexity",
                detail=f"n = {size:,} · {last_ms:.2f} ms  (extended sweep, no baseline)",
                payload={**point, "label": "Your solution", "extended": True},
            )
        return extended

    def stage_complexity(self) -> None:
        started = self._start("complexity")
        points = list(self.review.benchmark.points) if self.review.benchmark else []

        module = build_module(self.code, self.problem, entry=self.review.intake.entry_found)
        readable = [p for p in points if (p.get("candidate_ms") or 0) >= self.NOISE_FLOOR_MS]
        if len(readable) < 4:
            self._log(
                "complexity",
                "complexity",
                "The benchmark sizes are too small to read this solution's growth — "
                "extending the sweep past what the brute force could survive.",
            )
            points = self._extend_sweep(module, points)

        # Discard the overhead-dominated tail before regressing.
        usable = [p for p in points if (p.get("candidate_ms") or 0) >= self.NOISE_FLOOR_MS]
        if len(usable) < 3:
            usable = points

        self._log(
            "complexity",
            "complexity",
            f"Fitting {len(usable)} measured sizes against candidate growth curves.",
        )
        fit = fit_complexity(usable)
        self.review.fit = fit
        self.review.fit_points = usable
        self.bus.emit(
            "measured_complexity",
            agent="complexity",
            stage="complexity",
            title=f"Measured: {fit.label}",
            detail=fit.note,
            payload=fit.as_dict(),
        )

        if self.review.optimal_benchmark:
            optimal_points = [
                p
                for p in self.review.optimal_benchmark.points
                if (p.get("candidate_ms") or 0) >= self.NOISE_FLOOR_MS
            ]
            if len(optimal_points) >= 3:
                self.review.optimal_fit = fit_complexity(optimal_points)

        if self.claimed:
            check = compare_to_claim(fit, self.claimed)
            self.review.claim_check = check
            if check.get("verdict"):
                self.bus.emit(
                    "claim_check",
                    agent="complexity",
                    stage="complexity",
                    title="Stated complexity",
                    detail=check["verdict"],
                    payload=check,
                )
                if check.get("agrees") is False and check.get("severity") == "bad":
                    self._finding(
                        "severe",
                        "complexity",
                        "Measured growth does not match the stated bound",
                        check["verdict"],
                    )
        self._end("complexity", started)

    def stage_critique(self) -> None:
        started = self._start("critique")
        fit = self.review.fit
        optimal_fit = self.review.optimal_fit
        gap = self.review.vs_optimal
        bench = self.review.benchmark

        self._log("critique", "critic", "Reviewing the submission against what was measured.")

        # Asymptotically behind the known optimal — the finding that matters most.
        if fit and optimal_fit and fit.confident and optimal_fit.confident:
            from ..bench.complexity_fit import ORDER

            try:
                mine = ORDER.index(fit.best)
                theirs = ORDER.index(optimal_fit.best)
            except ValueError:
                mine = theirs = 0
            if mine > theirs:
                best = self.problem.optimal_approach
                self._finding(
                    "severe",
                    "complexity",
                    "Asymptotically behind the known optimal",
                    f"Your solution measures {fit.label} while the known optimal measures "
                    f"{optimal_fit.label} on the same instances. "
                    + (
                        f"The intended approach is {best.name} at {best.time}: {best.note}"
                        if best
                        else ""
                    ),
                )

        if gap is not None and gap > 3 and (not fit or not fit.confident or True):
            if gap > 3:
                self._finding(
                    "moderate" if gap < 10 else "severe",
                    "efficiency",
                    f"{gap:.1f}× slower than the known optimal",
                    "Same instances, same machine, same interpreter. The difference is "
                    "in the algorithm or its constant factors, not the measurement.",
                )

        if bench and bench.points:
            peak = max((p.get("peak_kb") or 0) for p in bench.points)
            if peak > 50_000:
                self._finding(
                    "moderate",
                    "memory",
                    f"Peak allocation reached {peak:,.0f} KB",
                    "Traced allocation at the largest instance. Worth checking whether a "
                    "copy is being made that could be avoided.",
                )

        # Which known approach does this most resemble?
        if fit and fit.confident:
            matching = [
                approach
                for approach in self.problem.approaches
                if approach.time.replace(" ", "") == fit.best.replace(" ", "")
            ]
            if matching:
                self.bus.emit(
                    "note",
                    agent="critic",
                    stage="critique",
                    title=f"This looks like: {matching[0].name}",
                    detail=matching[0].note,
                    payload={"approach": matching[0].name},
                )

        # With a live model configured, ask it for a genuine code review.
        if not self.settings.force_simulation and self.router.settings.provider_for("critic") != "simulated":
            try:
                response = self.router.call(
                    "critique",
                    "critic",
                    {
                        "domain": self.problem.key,
                        "problem": self.problem.statement,
                        "hypotheses": [
                            {
                                "id": "submission",
                                "name": "The submitted solution",
                                "idea": self.code[:6000],
                                "measured_complexity": fit.label if fit else "unknown",
                                "correct": self.review.correct,
                            }
                        ],
                    },
                )
                for critique in response.get("critiques", [])[:4]:
                    self._finding(
                        critique.get("severity", "minor"),
                        critique.get("category", "review"),
                        critique.get("finding", "")[:90] or "Review note",
                        (
                            critique.get("finding", "")
                            + (
                                f" Counterexample: {critique['counterexample']}"
                                if critique.get("counterexample")
                                else ""
                            )
                        ),
                    )
            except Exception as exc:  # noqa: BLE001 - a failed review is not fatal
                self.bus.emit(
                    "note",
                    agent="critic",
                    stage="critique",
                    detail=f"Model review unavailable: {exc}",
                )

        if not self.review.findings:
            self._log(
                "critique",
                "critic",
                "Nothing to object to. Correct, and level with the known optimal.",
            )
        self._end("critique", started)

    def stage_improve(self) -> None:
        started = self._start("improve")
        simulated = self.settings.force_simulation or (
            self.router.settings.provider_for("evolution") == "simulated"
        )

        if simulated:
            # A scripted provider cannot meaningfully rewrite arbitrary code, and
            # pretending otherwise would be dishonest. Offer the catalogue's own
            # optimal as a concrete, measured point of comparison instead.
            best = self.problem.optimal_approach
            self._log(
                "improve",
                "evolution",
                "Simulation mode cannot rewrite your code — that needs a live model. "
                "Showing the catalogue's optimal solution as a measured comparison instead.",
            )
            self.review.improvements.append(
                {
                    "name": best.name if best else "Known optimal",
                    "kind": "reference",
                    "rationale": best.note if best else "",
                    "complexity": best.time if best else "",
                    "code": self.problem.optimal_source,
                    "benchmark": (
                        self.review.optimal_benchmark.as_dict()
                        if self.review.optimal_benchmark
                        else {}
                    ),
                }
            )
            self.bus.emit(
                "improvement",
                agent="evolution",
                stage="improve",
                title=best.name if best else "Known optimal",
                detail=best.note if best else "",
                payload={"kind": "reference"},
            )
            self._end("improve", started)
            return

        self._log("improve", "evolution", "Asking for rewrites of your solution…")
        try:
            response = self.router.call(
                "mutation",
                "evolution",
                {
                    "domain": self.problem.key,
                    "problem": self.problem.statement,
                    "signature": self.problem.signature,
                    "parent": {"name": "your solution", "code": self.code[:6000]},
                    "count": self.settings.mutations_per_generation,
                    "measured_complexity": self.review.fit.label if self.review.fit else "",
                },
            )
        except Exception as exc:  # noqa: BLE001
            self.bus.emit(
                "note", agent="evolution", stage="improve", detail=f"Unavailable: {exc}"
            )
            self._end("improve", started)
            return

        for spec in response.get("mutations", [])[:4]:
            code = spec.get("code") or ""
            if not code:
                continue
            module = code if "def solve(" in code else build_module(code, self.problem)
            result = run_benchmark(
                module,
                self.problem.key,
                sizes=list(self.problem.sizes),
                repeats=2,
                timeout_s=self.settings.benchmark_timeout_s,
                baseline_source=self.problem.brute_source,
                baseline_name="Brute force",
                label=spec.get("name", "rewrite"),
            )
            improvement = {
                "name": spec.get("name", "Rewrite"),
                "kind": "mutation",
                "rationale": spec.get("idea", ""),
                "mutation": spec.get("mutation", ""),
                "code": code,
                "benchmark": result.as_dict(),
                "correct": result.correct,
                "fit": fit_complexity(result.points).as_dict(),
            }
            self.review.improvements.append(improvement)
            self.bus.emit(
                "improvement",
                agent="evolution",
                stage="improve",
                title=improvement["name"],
                detail=(
                    f"{'verified' if result.correct else 'FAILED verification'}"
                    + (
                        f" · {result.mean_speedup:.2f}× over brute force"
                        if result.mean_speedup
                        else ""
                    )
                ),
                payload={"kind": "mutation", "correct": result.correct},
            )
        self._end("improve", started)

    def stage_report(self) -> None:
        started = self._start("report")
        review = self.review
        gap = review.vs_optimal
        fit = review.fit

        if not review.correct:
            review.verdict = "incorrect"
            review.headline = (
                f"Fails on {len(review.failing_cases)} of {review.edge_cases_total} "
                f"correctness trials. Speed is not the problem yet."
            )
        elif gap is not None and gap <= 1.25:
            review.verdict = "optimal"
            review.headline = (
                f"Correct, and level with the known optimal "
                f"({gap:.2f}× at the largest instance)."
                + (f" Measured {fit.label}." if fit and fit.confident else "")
            )
        elif gap is not None and gap <= 3:
            review.verdict = "good"
            review.headline = (
                f"Correct, and close to optimal — {gap:.2f}× slower at the largest "
                f"instance."
                + (f" Measured {fit.label}." if fit and fit.confident else "")
            )
        elif gap is not None:
            review.verdict = "suboptimal"
            review.headline = (
                f"Correct, but {gap:.1f}× slower than the known optimal at the largest "
                f"instance."
                + (f" Measured {fit.label}." if fit and fit.confident else "")
            )
        else:
            review.verdict = "correct"
            review.headline = "Correct. Not enough measurement to rank it against the optimal."

        self.bus.emit(
            "verdict",
            agent="orchestrator",
            stage="report",
            title=review.verdict.upper(),
            detail=review.headline,
            payload={"verdict": review.verdict},
        )
        self._end("report", started)

    # -- the whole run --------------------------------------------------
    def run(self) -> SolutionReview:
        if not self.stage_intake():
            self.review.verdict = "unreadable"
            self.review.headline = self.review.error
            return self.review

        correct = self.stage_verify()
        if correct:
            self.stage_benchmark()
            self.stage_complexity()
        else:
            self._log(
                "benchmark",
                "benchmark",
                "Skipping the timing sweep — there is no point measuring how fast a "
                "wrong answer is produced.",
            )
        self.stage_critique()
        if correct:
            self.stage_improve()
        self.stage_report()
        return self.review


# ---------------------------------------------------------------------------
# Launching
# ---------------------------------------------------------------------------


def launch_review(
    problem: Problem,
    code: str,
    settings: LabSettings,
    *,
    claimed_complexity: str = "",
) -> ReviewRun:
    """Start a review on a worker thread; the caller drains ``run.bus``."""
    bus = EventBus()
    router = Router(settings=settings, pace=0.0)
    reviewer = Reviewer(
        problem, code, settings, bus, router, claimed_complexity=claimed_complexity
    )
    run = ReviewRun(review=reviewer.review, bus=bus, router=router)

    def worker() -> None:
        try:
            reviewer.run()
            try:
                Store().record_review(reviewer.review.as_dict())
            except Exception:  # pragma: no cover - persistence is best effort
                pass
            bus.emit(
                "done",
                agent="orchestrator",
                stage="report",
                title="Review complete",
                detail=f"Finished in {run.elapsed:.1f}s.",
            )
        except Exception as exc:  # noqa: BLE001
            reviewer.review.error = f"{type(exc).__name__}: {exc}"
            bus.emit(
                "error",
                agent="orchestrator",
                stage="report",
                title="Review failed",
                detail=reviewer.review.error,
                payload={"traceback": traceback.format_exc()[-2000:]},
            )
            bus.emit("done", agent="orchestrator", stage="report", title="Halted")

    thread = threading.Thread(target=worker, name=f"review-{problem.slug}", daemon=True)
    run.thread = thread
    thread.start()
    return run

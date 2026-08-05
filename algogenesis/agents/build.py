"""The Implementation and Benchmark agents — where claims meet the clock."""

from __future__ import annotations

import time
from typing import Any, Optional

from ..bench.baselines import baseline_for
from ..bench.datasets import describe_domain
from ..bench.runner import BenchmarkResult, run_benchmark
from ..state import get_hypothesis
from .base import Agent

LANGUAGES = [
    ("python", "Python"),
    ("cpp", "C++"),
    ("rust", "Rust"),
    ("java", "Java"),
    ("pseudocode", "Pseudocode"),
]


class ImplementationAgent(Agent):
    key = "implementation"
    stage = "implementation"

    def run(self, state: dict[str, Any]) -> dict[str, Any]:
        champ = get_hypothesis(state, state.get("champion_id", ""))
        if champ is None:
            self.log("No surviving design to implement.")
            return {"code": {}}

        spec = describe_domain(state["domain"])
        self.log(f"Writing a benchmark-ready implementation of {champ['name']}…")
        self.think(f"Target interface — {spec.signature.splitlines()[0]}")

        code = self.call(
            "implementation",
            {
                "domain": state["domain"],
                "key": champ.get("key", ""),
                "hypothesis": champ,
                "signature": spec.signature,
                "proof": state.get("proof", {}),
            },
        )

        for field, label in LANGUAGES:
            body = code.get(field, "")
            if not body:
                continue
            self.emit(
                "code",
                title=label,
                detail=f"{label} implementation — {len(body.splitlines())} lines",
                payload={"language": field, "label": label, "code": body},
            )
            time.sleep(0.09)

        if not code.get("python"):
            self.emit(
                "error",
                detail="No executable Python was produced, so nothing can be benchmarked.",
            )

        self.artifact(f"Implementation of {champ['name']}", code)

        hypotheses = []
        for hyp in state.get("hypotheses", []):
            hyp = dict(hyp)
            if hyp["id"] == champ["id"]:
                hyp["code"] = code
            hypotheses.append(hyp)

        return {"code": code, "hypotheses": hypotheses}


class BenchmarkAgent(Agent):
    key = "benchmark"
    stage = "benchmark"

    # -- reusable measurement, also used by the Evolution Agent -------------
    def measure(
        self,
        code: str,
        domain: str,
        *,
        label: str,
        stream: bool = True,
    ) -> BenchmarkResult:
        """Run one size at a time so the charts fill in while the work happens."""
        spec = describe_domain(domain)
        sizes = list(self.ctx.settings.benchmark_sizes or spec.default_sizes)
        # Respect the domain's own ceiling — a quadratic baseline cannot be
        # asked for a 100k instance.
        sizes = [min(s, max(spec.default_sizes)) for s in sizes] or list(spec.default_sizes)

        merged = BenchmarkResult(
            domain=domain, label=label, baseline_name=baseline_for(domain)["name"]
        )
        merged.ok = True

        for size in sizes:
            if stream:
                self.emit(
                    "bench_start",
                    detail=f"{label} · n = {size:,}",
                    payload={"size": size, "label": label},
                )
            single = run_benchmark(
                code,
                domain,
                sizes=[size],
                repeats=3,
                timeout_s=self.ctx.settings.benchmark_timeout_s,
                label=label,
            )

            if not single.ok or single.error:
                merged.ok = False
                merged.error = single.error or "run failed"
                merged.traceback = single.traceback
                self.emit(
                    "bench_error",
                    detail=f"{label} failed at n = {size:,}: {merged.error}",
                    payload={"size": size, "error": merged.error},
                )
                break

            merged.points.extend(single.points)
            merged.wall_ms += single.wall_ms
            point = single.points[0] if single.points else None
            if point and stream:
                self.emit(
                    "bench_point",
                    detail=(
                        f"n = {size:,} · {point['candidate_ms']:.2f} ms"
                        + (
                            f" vs {point['baseline_ms']:.2f} ms baseline "
                            f"({point['speedup']:.2f}x)"
                            if point.get("baseline_ms")
                            else ""
                        )
                        + ("" if point["correct"] else "  ✗ WRONG ANSWER")
                    ),
                    payload={**point, "label": label},
                )
            if point and not point["correct"]:
                self.emit(
                    "bench_error",
                    detail=f"{label} disagreed with the reference answer at n = {size:,}.",
                    payload={"size": size},
                )
                break
            if single.truncated:
                merged.truncated = True
                break

        return merged

    # -- pipeline stage -----------------------------------------------------
    def run(self, state: dict[str, Any]) -> dict[str, Any]:
        champ = get_hypothesis(state, state.get("champion_id", ""))
        if champ is None:
            return {"benchmarks": state.get("benchmarks", [])}

        code = (champ.get("code") or {}).get("python", "")
        if not code:
            self.emit("bench_error", detail="Nothing executable to benchmark.")
            return {"benchmarks": state.get("benchmarks", [])}

        baseline = baseline_for(state["domain"])
        self.log(
            f"Executing {champ['name']} against {baseline['name']} "
            f"({baseline['complexity']}) on seeded instances…"
        )

        result = self.measure(code, state["domain"], label=champ["name"])

        hypotheses = []
        for hyp in state.get("hypotheses", []):
            hyp = dict(hyp)
            if hyp["id"] == champ["id"]:
                hyp["benchmark"] = result.as_dict()
                hyp["fitness"] = result.fitness
            hypotheses.append(hyp)

        if result.correct:
            self.log(
                f"Verified correct on every instance. "
                f"Mean speedup {result.mean_speedup or 1:.2f}x."
            )
        else:
            self.log("Did not match the reference answer — this is not a discovery.")

        self.artifact(f"Benchmark of {champ['name']}", result.as_dict())

        return {
            "hypotheses": hypotheses,
            "benchmarks": [*state.get("benchmarks", []), result.as_dict()],
        }

    # -- performance analysis stage ----------------------------------------
    def analyse(self, state: dict[str, Any]) -> dict[str, Any]:
        stage = "analysis"
        champ = get_hypothesis(state, state.get("champion_id", ""))
        bench = (champ or {}).get("benchmark") or {}

        self.log("Interpreting the measurements…", stage=stage)
        analysis = self.call(
            "analysis",
            {
                "domain": state["domain"],
                "points": bench.get("points", []),
                "correct": bench.get("correct", False),
                "baseline_name": bench.get("baseline_name", ""),
            },
        )

        self.emit(
            "verdict",
            stage=stage,
            title=analysis.get("verdict", "inconclusive").upper(),
            detail=analysis.get("headline", ""),
            payload=analysis,
        )
        for observation in analysis.get("observations", []):
            self.think(observation, stage=stage)
            time.sleep(0.06)

        return {"analysis": analysis}

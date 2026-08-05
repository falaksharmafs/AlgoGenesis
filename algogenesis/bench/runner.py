"""Execute candidate algorithms for real and measure what happens.

Generated code runs in a separate interpreter with a hard wall-clock timeout,
so a runaway loop or a syntax error costs the laboratory one subprocess rather
than the session. Candidate and incumbent run back to back inside that same
process, on the same instances, so the comparison is apples to apples.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any

from ..config import ROOT
from .baselines import baseline_for
from .datasets import describe_domain

RESULT_SENTINEL = "__ALGOGENESIS_RESULT__"

HARNESS = r'''
import copy
import importlib.util
import json
import sys
import time
import tracemalloc

SENTINEL = "__ALGOGENESIS_RESULT__"

root = sys.argv[1]
config_path = sys.argv[2]
sys.path.insert(0, root)

with open(config_path, "r", encoding="utf-8") as fh:
    cfg = json.load(fh)

from algogenesis.bench.datasets import make_instance, reference_answer, answers_match


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if not hasattr(module, "solve"):
        raise AttributeError(name + " does not define solve(instance)")
    return module


def fresh(instance):
    """Defensive copy so an in-place solver cannot poison later repeats.

    Called outside the timer, so the cost never lands in a measurement. Flat
    lists take the cheap path; only nested structures pay for a deep copy.
    """
    clone = {}
    for key, value in instance.items():
        if isinstance(value, list):
            if value and isinstance(value[0], (list, tuple, dict, set)):
                clone[key] = copy.deepcopy(value)
            else:
                clone[key] = list(value)
        elif isinstance(value, (dict, set)):
            clone[key] = copy.deepcopy(value)
        else:
            clone[key] = value
    return clone


def time_call(fn, instance, repeats):
    best = float("inf")
    answer = None
    for _ in range(repeats):
        payload = fresh(instance)
        start = time.perf_counter()
        answer = fn(payload)
        elapsed = (time.perf_counter() - start) * 1000.0
        best = min(best, elapsed)
    return best, answer


def peak_kb(fn, instance):
    tracemalloc.start()
    try:
        fn(fresh(instance))
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return peak / 1024.0


result = {"ok": False, "points": [], "error": None, "traceback": None}

try:
    candidate = load(cfg["candidate_path"], "candidate_impl")
    baseline = load(cfg["baseline_path"], "baseline_impl") if cfg.get("baseline_path") else None

    domain = cfg["domain"]
    repeats = int(cfg.get("repeats", 3))
    ceiling_ms = float(cfg.get("size_ceiling_ms", 6000.0))

    for size in cfg["sizes"]:
        instance = make_instance(domain, size, cfg.get("seed", 7))
        expected = reference_answer(domain, fresh(instance))

        cand_ms, cand_answer = time_call(candidate.solve, instance, repeats)
        correct = answers_match(domain, cand_answer, expected)

        base_ms = None
        if baseline is not None:
            base_ms, base_answer = time_call(baseline.solve, instance, repeats)
            if not answers_match(domain, base_answer, expected):
                base_ms = None  # never compare against a broken incumbent

        point = {
            "size": size,
            "candidate_ms": round(cand_ms, 4),
            "baseline_ms": round(base_ms, 4) if base_ms is not None else None,
            "speedup": round(base_ms / cand_ms, 3) if base_ms and cand_ms > 0 else None,
            "correct": bool(correct),
            "peak_kb": round(peak_kb(candidate.solve, instance), 1),
        }
        if not correct:
            # Capture the disagreement so the interface can show the user
            # exactly what their code returned instead.
            point["got"] = repr(cand_answer)[:400]
            point["expected"] = repr(expected)[:400]
            point["seed"] = cfg.get("seed", 7)
        result["points"].append(point)

        if not correct:
            break
        if cand_ms > ceiling_ms or (base_ms or 0) > ceiling_ms:
            result["truncated"] = True
            break

    result["ok"] = True
except BaseException as exc:  # noqa: BLE001 - report anything the candidate throws
    import traceback

    result["error"] = "{}: {}".format(type(exc).__name__, exc)
    result["traceback"] = traceback.format_exc()[-3000:]

print(SENTINEL)
print(json.dumps(result))
'''


@dataclass
class BenchmarkResult:
    ok: bool = False
    domain: str = "generic"
    label: str = ""
    points: list[dict[str, Any]] = field(default_factory=list)
    error: str | None = None
    traceback: str | None = None
    truncated: bool = False
    baseline_name: str = ""
    wall_ms: float = 0.0

    # -- derived signals the interface and the Evolution Agent care about ----
    @property
    def correct(self) -> bool:
        return bool(self.points) and all(p["correct"] for p in self.points)

    @property
    def mean_speedup(self) -> float | None:
        vals = [p["speedup"] for p in self.points if p.get("speedup")]
        return round(sum(vals) / len(vals), 3) if vals else None

    @property
    def largest_speedup(self) -> float | None:
        vals = [p["speedup"] for p in self.points if p.get("speedup")]
        return max(vals) if vals else None

    @property
    def peak_kb(self) -> float:
        return max((p.get("peak_kb") or 0.0) for p in self.points) if self.points else 0.0

    @property
    def fitness(self) -> float:
        """A single number the Evolution Agent can select on.

        Correctness is a gate, not a term: a wrong algorithm scores zero no
        matter how fast it is.
        """
        if not self.ok or not self.correct:
            return 0.0
        speedup = self.mean_speedup or 1.0
        memory_penalty = min(0.25, self.peak_kb / 400_000.0)
        return round(max(0.0, speedup - memory_penalty), 4)

    def as_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data.update(
            correct=self.correct,
            mean_speedup=self.mean_speedup,
            peak_kb=self.peak_kb,
            fitness=self.fitness,
        )
        return data


def run_benchmark(
    code: str,
    domain: str,
    sizes: tuple[int, ...] | list[int] | None = None,
    *,
    repeats: int = 3,
    seed: int = 7,
    timeout_s: float = 30.0,
    compare_to_baseline: bool = True,
    label: str = "",
    baseline_source: str | None = None,
    baseline_name: str | None = None,
) -> BenchmarkResult:
    """Run ``code`` (which must define ``solve(instance)``) against the incumbent.

    ``baseline_source`` overrides the domain's classical baseline, which is how
    a catalogued problem supplies its own brute-force comparison.
    """
    spec = describe_domain(domain)
    sizes = list(sizes or spec.default_sizes)
    baseline = dict(baseline_for(domain))
    if baseline_source:
        baseline = {"name": baseline_name or "Brute force", "source": baseline_source}
    result = BenchmarkResult(domain=domain, label=label, baseline_name=baseline["name"])

    with tempfile.TemporaryDirectory(prefix="algogenesis-bench-") as tmp:
        tmpdir = Path(tmp)
        candidate_path = tmpdir / "candidate_impl.py"
        candidate_path.write_text(code, encoding="utf-8")

        baseline_path = None
        if compare_to_baseline:
            baseline_path = tmpdir / "baseline_impl.py"
            baseline_path.write_text(baseline["source"], encoding="utf-8")

        config_path = tmpdir / "config.json"
        config_path.write_text(
            json.dumps(
                {
                    "candidate_path": str(candidate_path),
                    "baseline_path": str(baseline_path) if baseline_path else None,
                    "domain": domain,
                    "sizes": sizes,
                    "repeats": repeats,
                    "seed": seed,
                    "size_ceiling_ms": 6000.0,
                }
            ),
            encoding="utf-8",
        )

        harness_path = tmpdir / "harness.py"
        harness_path.write_text(HARNESS, encoding="utf-8")

        import time as _time

        started = _time.perf_counter()
        try:
            proc = subprocess.run(
                [sys.executable, str(harness_path), str(ROOT), str(config_path)],
                capture_output=True,
                text=True,
                timeout=timeout_s,
            )
        except subprocess.TimeoutExpired:
            result.error = f"execution exceeded {timeout_s:.0f}s wall clock"
            result.wall_ms = timeout_s * 1000
            return result
        result.wall_ms = (_time.perf_counter() - started) * 1000

        stdout = proc.stdout or ""
        if RESULT_SENTINEL not in stdout:
            result.error = "harness produced no result"
            result.traceback = ((proc.stderr or "") + stdout)[-3000:]
            return result

        payload = stdout.split(RESULT_SENTINEL, 1)[1].strip()
        try:
            data = json.loads(payload)
        except json.JSONDecodeError:
            result.error = "harness result was not valid JSON"
            result.traceback = payload[-3000:]
            return result

    result.ok = bool(data.get("ok"))
    result.points = data.get("points", [])
    result.error = data.get("error")
    result.traceback = data.get("traceback")
    result.truncated = bool(data.get("truncated"))
    return result

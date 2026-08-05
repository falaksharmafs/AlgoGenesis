"""Cross-check every catalogued problem before it can be trusted.

For each problem, at several sizes and seeds:

  * the brute-force baseline must agree with the reference solution
  * the canonical optimal must agree with the reference solution
  * the intake adapter must produce a runnable module
  * the brute force should actually be slower at the largest size

Nothing ships unverified — the whole product rests on the claim that these
measurements mean something.

    python tools/verify_catalogue.py [--quick] [--slug two-sum]
"""

from __future__ import annotations

import argparse
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from algogenesis.problems import all_problems, get  # noqa: E402
from algogenesis.problems.intake import build_module, inspect_source  # noqa: E402

SEEDS = (1, 7, 42, 1234)


def _load(source: str, name: str):
    namespace: dict = {}
    exec(compile(source, name, "exec"), namespace)
    if "solve" not in namespace:
        raise AttributeError(f"{name} does not define solve(instance)")
    return namespace["solve"]


def _fresh(instance):
    import copy

    clone = {}
    for key, value in instance.items():
        if isinstance(value, list):
            clone[key] = (
                copy.deepcopy(value)
                if value and isinstance(value[0], (list, tuple, dict, set))
                else list(value)
            )
        elif isinstance(value, (dict, set)):
            clone[key] = copy.deepcopy(value)
        else:
            clone[key] = value
    return clone


def check(problem, *, quick: bool = False) -> list[str]:
    failures: list[str] = []
    sizes = problem.sizes[:2] if quick else problem.sizes
    seeds = SEEDS[:2] if quick else SEEDS

    try:
        brute = _load(problem.brute_source, f"{problem.slug}-brute")
    except Exception as exc:
        return [f"brute force will not load: {type(exc).__name__}: {exc}"]
    try:
        optimal = _load(problem.optimal_source, f"{problem.slug}-optimal")
    except Exception as exc:
        return [f"optimal will not load: {type(exc).__name__}: {exc}"]

    for size in sizes:
        for seed in seeds:
            instance = problem.instance_fn(size, seed)
            try:
                expected = problem.reference_fn(_fresh(instance))
            except Exception as exc:
                failures.append(f"reference raised at n={size} seed={seed}: {exc}")
                continue

            for label, fn in (("brute", brute), ("optimal", optimal)):
                try:
                    got = fn(_fresh(instance))
                except Exception as exc:
                    failures.append(
                        f"{label} raised at n={size} seed={seed}: {type(exc).__name__}: {exc}"
                    )
                    continue
                if not problem.matches(got, expected):
                    failures.append(
                        f"{label} disagrees at n={size} seed={seed}: "
                        f"got={str(got)[:90]} want={str(expected)[:90]}"
                    )
        if failures:
            break

    # The intake adapter must accept a solution written in judge form.
    sample = (
        f"class Solution:\n"
        f"    def {problem.entry}(self, {', '.join(problem.args)}):\n"
        f"        return None\n"
    )
    report = inspect_source(sample, problem)
    if not report.ok:
        failures.append(f"intake rejected a well-formed submission: {report.error}")
    else:
        try:
            _load(build_module(sample, problem), f"{problem.slug}-adapter")
        except Exception as exc:
            failures.append(f"adapter module will not load: {type(exc).__name__}: {exc}")

    return failures


def timing(problem) -> tuple[float, float]:
    size = problem.sizes[-1]
    instance = problem.instance_fn(size, 7)
    brute = _load(problem.brute_source, "b")
    optimal = _load(problem.optimal_source, "o")

    start = time.perf_counter()
    brute(_fresh(instance))
    brute_ms = (time.perf_counter() - start) * 1000

    start = time.perf_counter()
    optimal(_fresh(instance))
    optimal_ms = (time.perf_counter() - start) * 1000
    return brute_ms, optimal_ms


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", action="store_true", help="fewer sizes and seeds")
    parser.add_argument("--slug", help="check one problem only")
    parser.add_argument("--no-timing", action="store_true")
    args = parser.parse_args()

    problems = [get(args.slug)] if args.slug else all_problems()
    problems = [p for p in problems if p is not None]
    if not problems:
        print("no problems matched")
        return 1

    bad = 0
    slow_enough = 0
    print(f"Verifying {len(problems)} problem(s)\n")

    for problem in problems:
        try:
            failures = check(problem, quick=args.quick)
        except Exception:
            failures = ["verifier crashed:\n" + traceback.format_exc()[-600:]]

        if failures:
            bad += 1
            print(f"  FAIL  {problem.id:>4}. {problem.title}")
            for failure in failures[:4]:
                print(f"        - {failure}")
            continue

        note = ""
        if not args.no_timing:
            try:
                brute_ms, optimal_ms = timing(problem)
                ratio = brute_ms / max(optimal_ms, 1e-6)
                slow_enough += int(ratio >= 2.0)
                note = f"brute {brute_ms:8.1f}ms  optimal {optimal_ms:7.2f}ms  ({ratio:5.1f}x)"
                if ratio < 2.0:
                    note += "   << weak separation"
            except Exception as exc:
                note = f"timing failed: {exc}"
        print(f"  ok    {problem.id:>4}. {problem.title:<44} {note}")

    print()
    if bad:
        print(f"{bad} of {len(problems)} problem(s) FAILED")
        return 1
    print(f"All {len(problems)} problem(s) verified.")
    if not args.no_timing:
        print(f"{slow_enough}/{len(problems)} have a >=2x brute-vs-optimal separation.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

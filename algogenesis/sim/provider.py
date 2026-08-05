"""The Simulation provider.

It satisfies the same contract as a hosted model, but answers from the curated
corpus in :mod:`recipes` instead of sampling tokens. Two things keep it honest:
the citations it returns are real, and the code it emits is genuinely executed
and measured downstream. What it cannot do is discover anything new — it is a
rehearsal of the research process, not the process itself.
"""

from __future__ import annotations

import random
import time
from typing import Any

from .recipes import Recipe, recipe_for


class SimulatedProvider:
    key = "simulated"
    model = "algogenesis-sim-1"

    def __init__(self, pace: float = 1.0, seed: int | None = None) -> None:
        #: Multiplier on the artificial deliberation delay. The pauses exist so
        #: the interface has something to narrate; set to 0 for headless runs.
        self.pace = pace
        self._rng = random.Random(seed if seed is not None else 20260727)

    # -- internal -----------------------------------------------------------
    def _think(self, low: float = 0.18, high: float = 0.5) -> None:
        if self.pace <= 0:
            return
        time.sleep(self._rng.uniform(low, high) * self.pace)

    # -- public contract ----------------------------------------------------
    def answer(self, task: str, context: dict[str, Any]) -> dict[str, Any]:
        recipe = recipe_for(context.get("domain", "generic"))
        handler = getattr(self, f"_{task}", None)
        if handler is None:
            raise ValueError(f"simulation has no script for task '{task}'")
        self._think()
        return handler(recipe, context)

    @staticmethod
    def _code_for(recipe: Recipe, key: str) -> str:
        """Find the executable body for a hypothesis or a mutation key."""
        for spec in recipe.hypotheses:
            if spec["key"] == key and spec.get("code"):
                return spec["code"]
        for spec in recipe.mutations:
            if spec["key"] == key and spec.get("code"):
                return spec["code"]
        return ""

    # -- task handlers ------------------------------------------------------

    def _framing(self, recipe: Recipe, ctx: dict[str, Any]) -> dict[str, Any]:
        framing = dict(recipe.framing)
        framing["problem"] = ctx.get("problem", "")
        framing["domain"] = recipe.domain
        framing["domain_label"] = recipe.label
        return framing

    def _research(self, recipe: Recipe, ctx: dict[str, Any]) -> dict[str, Any]:
        return {
            "summary": recipe.research["summary"],
            "existing": recipe.research["existing"],
            "references": recipe.research["references"],
            "open_questions": recipe.research["open_questions"],
        }

    def _concepts(self, recipe: Recipe, ctx: dict[str, Any]) -> dict[str, Any]:
        return {
            "concepts": recipe.concepts,
            "edges": [list(edge) for edge in recipe.edges],
        }

    def _invention(self, recipe: Recipe, ctx: dict[str, Any]) -> dict[str, Any]:
        wanted = int(ctx.get("count", 3))
        proposals = []
        for spec in recipe.hypotheses[:wanted]:
            proposals.append(
                {
                    "key": spec["key"],
                    "name": spec["name"],
                    "idea": spec["idea"],
                    "motivation": spec["motivation"],
                    "expected_improvement": spec["expected_improvement"],
                    "possible_weakness": spec["possible_weakness"],
                    "ingredients": spec["ingredients"],
                    "confidence": spec["confidence"],
                }
            )
        return {"hypotheses": proposals}

    def _critique(self, recipe: Recipe, ctx: dict[str, Any]) -> dict[str, Any]:
        out = []
        for hyp in ctx.get("hypotheses", []):
            template = recipe.critiques.get(hyp.get("key", ""))
            if template is None:
                # Nothing scripted for this one: a mild, generic reservation.
                out.append(
                    {
                        "hypothesis_id": hyp["id"],
                        "severity": "minor",
                        "category": "evidence",
                        "finding": (
                            "No specific structural objection, but the improvement claim "
                            "rests on argument rather than measurement so far."
                        ),
                        "counterexample": "",
                        "suggested_fix": "Send it to benchmarking before believing it.",
                        "verdict": "accept",
                    }
                )
                continue
            out.append({**template, "hypothesis_id": hyp["id"]})
        return {"critiques": out}

    def _revision(self, recipe: Recipe, ctx: dict[str, Any]) -> dict[str, Any]:
        hyp = ctx["hypothesis"]
        critique = ctx.get("critique", {})
        fix = critique.get("suggested_fix", "Tighten the stated guarantees.")
        return {
            "name": hyp["name"],
            "idea": hyp["idea"],
            "revision_note": (
                f"Revised in response to the Critic: {fix} The objection is now "
                f"addressed in the design rather than left to the implementation."
            ),
            "expected_improvement": hyp.get("expected_improvement", ""),
            "possible_weakness": (
                critique.get("counterexample")
                and f"Acknowledged and bounded: {critique['counterexample']}"
                or hyp.get("possible_weakness", "")
            ),
            "confidence": min(0.97, float(hyp.get("confidence", 0.5)) + 0.1),
        }

    def _complexity(self, recipe: Recipe, ctx: dict[str, Any]) -> dict[str, Any]:
        key = ctx.get("key", "")
        table = recipe.complexity.get(key)
        if table is None:
            # Mutations inherit their parent family's analysis.
            table = next(iter(recipe.complexity.values()))
        return dict(table)

    def _proof(self, recipe: Recipe, ctx: dict[str, Any]) -> dict[str, Any]:
        return dict(recipe.proof)

    def _implementation(self, recipe: Recipe, ctx: dict[str, Any]) -> dict[str, Any]:
        code = ctx.get("python") or self._code_for(recipe, ctx.get("key", ""))
        ports = dict(recipe.ports)
        return {
            "python": code,
            "cpp": ports.get("cpp", ""),
            "rust": ports.get("rust", ""),
            "java": ports.get("java", ""),
            "pseudocode": ports.get("pseudocode", ""),
            "notes": (
                "The Python implementation is the one the Benchmark Agent executes. The "
                "other three are faithful ports of the same algorithm, provided for "
                "inspection — they are not compiled or measured here."
            ),
        }

    def _analysis(self, recipe: Recipe, ctx: dict[str, Any]) -> dict[str, Any]:
        points = ctx.get("points", [])
        speedups = [p["speedup"] for p in points if p.get("speedup")]
        correct = ctx.get("correct", False)
        baseline = ctx.get("baseline_name", "the incumbent")

        if not correct:
            verdict = "rejected"
            headline = "The candidate disagreed with the reference answer. Speed is irrelevant until that is fixed."
        elif not speedups:
            verdict = "inconclusive"
            headline = "Ran correctly, but produced no comparable timing against the incumbent."
        else:
            mean = sum(speedups) / len(speedups)
            trend = speedups[-1] - speedups[0] if len(speedups) > 1 else 0.0
            if mean >= 1.15:
                verdict = "confirmed"
                headline = (
                    f"Beat {baseline} by {mean:.2f}x on average across the size sweep"
                    + (", and the advantage widens with input size." if trend > 0.1 else ".")
                )
            elif mean >= 0.95:
                verdict = "neutral"
                headline = f"Statistically indistinguishable from {baseline} ({mean:.2f}x)."
            else:
                verdict = "regression"
                headline = f"Slower than {baseline} ({mean:.2f}x). The idea did not survive contact with the clock."

        observations = []
        if speedups and len(speedups) > 1:
            observations.append(
                f"Speedup moved from {speedups[0]:.2f}x at the smallest size to "
                f"{speedups[-1]:.2f}x at the largest, which is the signature of "
                + ("an asymptotic gain." if speedups[-1] > speedups[0] * 1.2 else "a constant-factor gain.")
            )
        if points:
            peak = max(p.get("peak_kb") or 0 for p in points)
            observations.append(f"Peak traced allocation was {peak:,.0f} KB at the largest instance.")
        if correct:
            observations.append("Every trial matched the reference answer exactly.")

        return {"verdict": verdict, "headline": headline, "observations": observations}

    def _mutation(self, recipe: Recipe, ctx: dict[str, Any]) -> dict[str, Any]:
        wanted = int(ctx.get("count", 3))
        exclude = set(ctx.get("exclude_keys") or [])
        available = [m for m in recipe.mutations if m["key"] not in exclude]
        mutations = []
        for spec in available[:wanted]:
            mutations.append(
                {
                    "key": spec["key"],
                    "name": spec["name"],
                    "mutation": spec["mutation"],
                    "idea": spec["idea"],
                    "expected_improvement": spec["expected_improvement"],
                    "code": spec["code"],
                }
            )
        return {"mutations": mutations}

    def _report(self, recipe: Recipe, ctx: dict[str, Any]) -> dict[str, Any]:
        champion = ctx.get("champion", {})
        analysis = ctx.get("analysis", {})
        speedup = ctx.get("mean_speedup")
        generations = ctx.get("generations", 0)
        rejected = ctx.get("rejected", 0)

        verdict = analysis.get("verdict", "inconclusive")
        if verdict == "confirmed":
            abstract = (
                f"Starting from the standard treatment of {recipe.label.lower()}, the "
                f"laboratory proposed and stress-tested several candidate designs, "
                f"discarded {rejected} of them under criticism, and carried the survivor "
                f"through {generations} generation(s) of mutation. The resulting algorithm, "
                f"{champion.get('name', 'the champion')}, is measurably faster than the "
                f"classical incumbent"
                + (f" by {speedup:.2f}x on average" if speedup else "")
                + " while agreeing with the reference answer on every trial."
            )
        else:
            abstract = (
                f"The laboratory explored {recipe.label.lower()} and produced a correct "
                f"implementation, but the measured evidence did not support a clear "
                f"improvement over the classical incumbent. Recorded so the next "
                f"experiment starts from this result rather than repeating it."
            )

        return {
            "title": f"{champion.get('name', 'Untitled discovery')} — {recipe.label}",
            "abstract": abstract,
            "findings": [
                analysis.get("headline", ""),
                *analysis.get("observations", []),
            ],
            "next_steps": recipe.research["open_questions"],
            "limitations": (
                "Measurements come from a single machine under an interpreted runtime, at "
                "modest input sizes, on synthetic instances. They establish a relative "
                "ordering between these implementations, not a portable performance claim."
            ),
        }

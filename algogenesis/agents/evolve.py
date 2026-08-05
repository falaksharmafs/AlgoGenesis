"""The Evolution, Memory and Reporting agents — the end of one experiment and
the beginning of the laboratory's memory of it.
"""

from __future__ import annotations

import time
from typing import Any

from ..state import Hypothesis, get_hypothesis
from .base import Agent
from .build import BenchmarkAgent


class EvolutionAgent(Agent):
    key = "evolution"
    stage = "evolution"

    def run(self, state: dict[str, Any]) -> dict[str, Any]:
        parent = get_hypothesis(state, state.get("champion_id", ""))
        if parent is None:
            return {"generation": state.get("generation", 0)}

        parent_bench = parent.get("benchmark") or {}
        if not parent_bench.get("correct"):
            self.log("The parent never passed verification. Nothing worth breeding from.")
            return {"generation": state.get("generation", 0)}

        benchmarker = BenchmarkAgent(self.ctx)
        hypotheses = [dict(h) for h in state.get("hypotheses", [])]
        lineage = list(state.get("lineage", []))
        generation = state.get("generation", 0)
        champion_id = parent["id"]
        best_fitness = float(parent.get("fitness") or 0.0)
        # Never re-apply a mutation this experiment has already bred and measured.
        applied: set[str] = set()

        for gen in range(1, self.ctx.settings.generations + 1):
            current_parent = get_hypothesis({"hypotheses": hypotheses}, champion_id)
            if current_parent is None:
                break

            self.log(
                f"Generation {gen}: mutating {current_parent['name']} "
                f"(fitness {best_fitness:.3f})…"
            )

            response = self.call(
                "mutation",
                {
                    "domain": state["domain"],
                    "key": current_parent.get("key", ""),
                    "parent": current_parent,
                    "count": self.ctx.settings.mutations_per_generation,
                    "generation": gen,
                    "exclude_keys": sorted(applied),
                },
            )

            proposed = [
                m for m in response.get("mutations", []) if m.get("key", "") not in applied
            ]
            if not proposed:
                self.emit(
                    "selection",
                    title=f"Generation {gen}: no new variants",
                    detail=(
                        "Every mutation available for this family has already been bred and "
                        "measured. Evolution stops here rather than re-testing duplicates."
                    ),
                    payload={"generation": gen},
                )
                break
            response = {"mutations": proposed}

            offspring: list[dict[str, Any]] = []
            for spec in response.get("mutations", []):
                child = Hypothesis(
                    name=spec.get("name", "Unnamed mutation"),
                    idea=spec.get("idea", ""),
                    motivation=f"Mutation of {current_parent['name']}",
                    expected_improvement=spec.get("expected_improvement", ""),
                    ingredients=current_parent.get("ingredients", []),
                    confidence=float(current_parent.get("confidence", 0.5)),
                    generation=gen,
                    parent_id=current_parent["id"],
                    mutation=spec.get("mutation", ""),
                    status="mutant",
                ).as_dict()
                child["key"] = spec.get("key", "")
                applied.add(child["key"])

                code = spec.get("code") or ""
                if not code:
                    self.emit(
                        "mutation",
                        detail=f"{child['name']} produced no runnable code — discarded.",
                        payload=child,
                    )
                    continue

                child["code"] = {"python": code}
                self.emit(
                    "mutation",
                    title=child["name"],
                    detail=f"{child['mutation']} — {child['idea']}",
                    payload=child,
                )
                time.sleep(0.1)

                result = benchmarker.measure(code, state["domain"], label=child["name"])
                child["benchmark"] = result.as_dict()
                child["fitness"] = result.fitness

                verdict = (
                    f"fitness {result.fitness:.3f}"
                    if result.correct
                    else "failed verification"
                )
                self.emit(
                    "mutation_result",
                    title=child["name"],
                    detail=(
                        f"{verdict}"
                        + (
                            f" · {result.mean_speedup:.2f}x vs baseline"
                            if result.mean_speedup
                            else ""
                        )
                    ),
                    payload={
                        "id": child["id"],
                        "name": child["name"],
                        "fitness": child["fitness"],
                        "parent_id": child["parent_id"],
                        "generation": gen,
                        "correct": result.correct,
                        "mean_speedup": result.mean_speedup,
                    },
                )

                offspring.append(child)
                lineage.append(
                    {
                        "id": child["id"],
                        "name": child["name"],
                        "parent_id": child["parent_id"],
                        "generation": gen,
                        "fitness": child["fitness"],
                        "mutation": child["mutation"],
                        "correct": result.correct,
                        "mean_speedup": result.mean_speedup,
                    }
                )

            hypotheses.extend(offspring)
            generation = gen

            survivors = [c for c in offspring if (c.get("fitness") or 0) > best_fitness]
            if survivors:
                winner = max(survivors, key=lambda c: c["fitness"])
                improvement = winner["fitness"] - best_fitness
                best_fitness = winner["fitness"]
                champion_id = winner["id"]
                self.emit(
                    "selection",
                    title=f"Generation {gen} winner: {winner['name']}",
                    detail=(
                        f"Fitness improved by {improvement:+.3f} to {best_fitness:.3f}. "
                        f"It becomes the new parent."
                    ),
                    payload=winner,
                )
            else:
                self.emit(
                    "selection",
                    title=f"Generation {gen}: parent survives",
                    detail=(
                        "No mutation beat its parent. The incumbent stays champion — "
                        "a negative result, and still a result."
                    ),
                    payload={"generation": gen},
                )
                break

        # Re-crown whichever algorithm actually won.
        updated = []
        for hyp in hypotheses:
            hyp = dict(hyp)
            if hyp["id"] == champion_id:
                hyp["status"] = "champion"
            elif hyp.get("status") == "champion":
                hyp["status"] = "superseded"
            updated.append(hyp)

        return {
            "hypotheses": updated,
            "champion_id": champion_id,
            "generation": generation,
            "lineage": lineage,
        }


class MemoryAgent(Agent):
    key = "memory"
    stage = "memory"

    def run(self, state: dict[str, Any]) -> dict[str, Any]:
        store = self.ctx.store
        self.log("Committing the experiment to long-term memory…")

        recorded = 0
        for hyp in state.get("hypotheses", []):
            if not hyp.get("benchmark") and hyp.get("status") not in {"rejected", "champion"}:
                continue
            store.save_algorithm(state["id"], hyp)
            recorded += 1

        champ = get_hypothesis(state, state.get("champion_id", ""))
        if champ:
            self.ctx.semantic.add(
                key=f"exp:{state['id']}",
                kind="experiment",
                ref_id=state["id"],
                text=" ".join(
                    [
                        state["problem"],
                        champ.get("name", ""),
                        champ.get("idea", ""),
                        state.get("research", {}).get("summary", "")[:1200],
                    ]
                ),
            )
            self.ctx.semantic.add(
                key=f"alg:{champ['id']}",
                kind="algorithm",
                ref_id=champ["id"],
                text=f"{champ.get('name','')} {champ.get('idea','')} {champ.get('mutation','')}",
            )

        self.emit(
            "stored",
            title="Experiment archived",
            detail=(
                f"{recorded} algorithm record(s), "
                f"{len(state.get('references', []))} reference(s), and the full event log "
                f"are now permanent. Future experiments in this domain start from here."
            ),
            payload={"algorithms": recorded},
        )
        self.log(f"Stored {recorded} algorithm record(s).")
        # LangGraph requires every node to write at least one state key.
        return {"status": "archived"}


class ReporterAgent(Agent):
    key = "orchestrator"
    stage = "report"

    def run(self, state: dict[str, Any]) -> dict[str, Any]:
        champ = get_hypothesis(state, state.get("champion_id", ""))
        bench = (champ or {}).get("benchmark") or {}

        self.log("Writing up the result…")
        report = self.call(
            "report",
            {
                "domain": state["domain"],
                "problem": state["problem"],
                "champion": champ or {},
                "analysis": state.get("analysis", {}),
                "mean_speedup": bench.get("mean_speedup"),
                "generations": state.get("generation", 0),
                "rejected": sum(
                    1 for h in state.get("hypotheses", []) if h.get("status") == "rejected"
                ),
            },
        )

        self.emit(
            "report",
            title=report.get("title", "Final report"),
            detail=report.get("abstract", ""),
            payload=report,
        )
        return {"report": report, "status": "complete"}

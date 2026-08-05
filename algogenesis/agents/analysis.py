"""The Complexity and Proof agents — bounding cost, then arguing correctness."""

from __future__ import annotations

import time
from typing import Any

from ..state import get_hypothesis
from .base import Agent


class ComplexityAgent(Agent):
    key = "complexity"
    stage = "complexity"

    def run(self, state: dict[str, Any]) -> dict[str, Any]:
        champ = get_hypothesis(state, state.get("champion_id", ""))
        if champ is None:
            self.log("No surviving design to analyse.")
            return {"complexity": {}}

        self.log(f"Bounding the cost of {champ['name']}…")
        analysis = self.call(
            "complexity",
            {
                "domain": state["domain"],
                "key": champ.get("key", ""),
                "hypothesis": champ,
            },
        )

        for label in ("best", "average", "worst", "space"):
            if analysis.get(label):
                self.think(f"{label.capitalize()} case: {analysis[label]}")
                time.sleep(0.07)

        if analysis.get("parallelism"):
            self.think(f"Parallelism: {analysis['parallelism']}")

        self.artifact(f"Complexity of {champ['name']}", analysis)

        hypotheses = []
        for hyp in state.get("hypotheses", []):
            hyp = dict(hyp)
            if hyp["id"] == champ["id"]:
                hyp["complexity"] = analysis
            hypotheses.append(hyp)

        return {"complexity": analysis, "hypotheses": hypotheses}


class ProofAgent(Agent):
    key = "proof"
    stage = "proof"

    def run(self, state: dict[str, Any]) -> dict[str, Any]:
        champ = get_hypothesis(state, state.get("champion_id", ""))
        if champ is None:
            self.log("No surviving design to verify.")
            return {"proof": {}}

        self.log(f"Attempting a correctness argument for {champ['name']}…")
        proof = self.call(
            "proof",
            {
                "domain": state["domain"],
                "key": champ.get("key", ""),
                "hypothesis": champ,
                "complexity": state.get("complexity", {}),
            },
        )

        if proof.get("claim"):
            self.think(f"Claim: {proof['claim']}")
        for assumption in proof.get("assumptions", []):
            self.think(f"Assumption: {assumption}")
            time.sleep(0.05)
        for step in proof.get("steps", []):
            self.emit(
                "proof_step",
                title=step.get("step", "Step"),
                detail=step.get("argument", ""),
                payload=step,
            )
            time.sleep(0.1)

        confidence = float(proof.get("confidence", 0.5))
        if proof.get("uncertainty"):
            self.emit(
                "uncertainty",
                title="Stated limits of this argument",
                detail=proof["uncertainty"],
                payload={"confidence": confidence},
            )

        self.log(
            f"Argument complete at {confidence:.0%} confidence — "
            f"reasoned, not machine-checked."
        )
        self.artifact(f"Correctness argument for {champ['name']}", proof)

        hypotheses = []
        for hyp in state.get("hypotheses", []):
            hyp = dict(hyp)
            if hyp["id"] == champ["id"]:
                hyp["proof"] = proof
            hypotheses.append(hyp)

        return {"proof": proof, "hypotheses": hypotheses}

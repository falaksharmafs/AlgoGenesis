"""The Inventor and the Critic — the pair that makes the laboratory interesting.

The Inventor proposes; the Critic tries to destroy. Nothing reaches
implementation without surviving that exchange, and the exchange is the part
the user actually watches.
"""

from __future__ import annotations

import time
from typing import Any

from ..state import Hypothesis
from .base import Agent


class InventorAgent(Agent):
    key = "inventor"
    stage = "invention"

    def run(self, state: dict[str, Any]) -> dict[str, Any]:
        wanted = self.ctx.settings.hypotheses_per_round
        self.log(f"Composing {wanted} candidate designs from the retrieved concepts…")

        response = self.call(
            "invention",
            {
                "domain": state["domain"],
                "problem": state["problem"],
                "count": wanted,
                "concepts": state.get("concepts", []),
                "existing": state.get("research", {}).get("existing", []),
            },
        )

        hypotheses: list[dict[str, Any]] = []
        for spec in response.get("hypotheses", []):
            hyp = Hypothesis(
                name=spec.get("name", "Unnamed approach"),
                idea=spec.get("idea", ""),
                motivation=spec.get("motivation", ""),
                expected_improvement=spec.get("expected_improvement", ""),
                possible_weakness=spec.get("possible_weakness", ""),
                ingredients=spec.get("ingredients", []),
                confidence=float(spec.get("confidence", 0.5)),
            ).as_dict()
            hyp["key"] = spec.get("key", "")
            hypotheses.append(hyp)

            self.emit(
                "hypothesis",
                title=hyp["name"],
                detail=hyp["idea"],
                payload=hyp,
            )
            self.think(
                f"{hyp['name']} — combining {', '.join(hyp['ingredients'][:3])} "
                f"(confidence {hyp['confidence']:.0%})"
            )
            time.sleep(0.12)

        self.log(f"{len(hypotheses)} hypotheses on the table. Handing them to the Critic.")
        return {"hypotheses": hypotheses}

    # -- the revision half of the debate loop -------------------------------
    def revise(self, state: dict[str, Any]) -> dict[str, Any]:
        critiques = {c["hypothesis_id"]: c for c in state.get("critiques", [])}
        hypotheses = [dict(h) for h in state.get("hypotheses", [])]
        revised_count = 0

        for hyp in hypotheses:
            if hyp.get("status") != "needs_revision":
                continue
            critique = critiques.get(hyp["id"], {})
            self.log(f"Reworking {hyp['name']} in light of the Critic's objection…")

            response = self.call(
                "revision",
                {"domain": state["domain"], "hypothesis": hyp, "critique": critique},
            )

            # Kept so the interface can show a before/after diff of the design.
            hyp["idea_before"] = hyp["idea"]
            hyp["idea"] = response.get("idea", hyp["idea"])
            hyp["expected_improvement"] = response.get(
                "expected_improvement", hyp["expected_improvement"]
            )
            hyp["possible_weakness"] = response.get(
                "possible_weakness", hyp["possible_weakness"]
            )
            hyp["confidence"] = float(response.get("confidence", hyp["confidence"]))
            hyp["revision"] = hyp.get("revision", 0) + 1
            hyp["status"] = "revised"
            hyp["revision_note"] = response.get("revision_note", "")
            revised_count += 1

            self.emit(
                "revision",
                title=hyp["name"],
                detail=hyp["revision_note"],
                payload=hyp,
            )
            time.sleep(0.1)

        self.log(f"Revised {revised_count} proposal(s). Back to the Critic.")
        return {"hypotheses": hypotheses, "debate_round": state.get("debate_round", 0) + 1}


class CriticAgent(Agent):
    key = "critic"
    stage = "debate"

    def run(self, state: dict[str, Any]) -> dict[str, Any]:
        hypotheses = [dict(h) for h in state.get("hypotheses", [])]
        live = [h for h in hypotheses if h.get("status") in {"proposed", "revised"}]

        self.log(f"Attacking {len(live)} proposal(s). Looking for the fatal one first.")

        response = self.call(
            "critique",
            {"domain": state["domain"], "problem": state["problem"], "hypotheses": live},
        )
        critiques = response.get("critiques", [])

        by_id = {h["id"]: h for h in hypotheses}
        accepted: list[str] = []

        for critique in critiques:
            hyp = by_id.get(critique.get("hypothesis_id", ""))
            if hyp is None:
                continue

            verdict = critique.get("verdict", "revise")
            severity = critique.get("severity", "moderate")
            hyp.setdefault("critiques", []).append(critique)

            if verdict == "reject":
                hyp["status"] = "rejected"
                detail = f"REJECTED — {critique.get('finding','')}"
            elif verdict == "accept":
                hyp["status"] = "accepted"
                accepted.append(hyp["id"])
                detail = f"Accepted — {critique.get('finding','')}"
            else:
                # A proposal already revised once and only lightly criticised
                # has earned its way through; endless loops help nobody.
                if hyp.get("revision", 0) >= 1 and severity in {"minor", "moderate"}:
                    hyp["status"] = "accepted"
                    accepted.append(hyp["id"])
                    detail = (
                        f"Objection addressed in revision — accepted with the caveat on record: "
                        f"{critique.get('finding','')}"
                    )
                else:
                    hyp["status"] = "needs_revision"
                    detail = f"Needs revision — {critique.get('finding','')}"

            self.emit(
                "critique",
                title=f"{hyp['name']} · {severity}",
                detail=detail,
                payload={**critique, "hypothesis_name": hyp["name"]},
            )
            if critique.get("counterexample"):
                self.think(f"Counterexample: {critique['counterexample']}")
            time.sleep(0.14)

        rejected = sum(1 for h in hypotheses if h.get("status") == "rejected")
        pending = sum(1 for h in hypotheses if h.get("status") == "needs_revision")
        self.log(
            f"{len(accepted)} accepted, {rejected} rejected, {pending} sent back for revision."
        )

        return {
            "hypotheses": hypotheses,
            "critiques": [*state.get("critiques", []), *critiques],
            "accepted_ids": accepted,
        }


def select_champion(state: dict[str, Any]) -> dict[str, Any]:
    """Design stage: pick the proposal that goes forward to analysis."""
    candidates = [
        h
        for h in state.get("hypotheses", [])
        if h.get("status") in {"accepted", "revised"} and h.get("key") != ""
    ]
    if not candidates:
        candidates = [h for h in state.get("hypotheses", []) if h.get("status") != "rejected"]
    if not candidates:
        return {"champion_id": ""}

    best = max(candidates, key=lambda h: float(h.get("confidence", 0)))
    updated = []
    for hyp in state.get("hypotheses", []):
        hyp = dict(hyp)
        if hyp["id"] == best["id"]:
            hyp["status"] = "champion"
        updated.append(hyp)
    return {"champion_id": best["id"], "hypotheses": updated}

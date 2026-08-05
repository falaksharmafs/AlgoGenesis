"""Shared experiment state — the single object every agent reads and enriches."""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field, asdict
from typing import Any, Optional, TypedDict


def _new_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:8]}"


# ---------------------------------------------------------------------------
# Artifacts produced along the way
# ---------------------------------------------------------------------------


@dataclass
class Reference:
    title: str
    authors: str = ""
    year: str = ""
    venue: str = ""
    kind: str = "paper"  # paper | repository | documentation | textbook
    note: str = ""
    url: str = ""


@dataclass
class Hypothesis:
    """A candidate algorithm proposed by the Inventor."""

    id: str = field(default_factory=lambda: _new_id("hyp"))
    name: str = ""
    idea: str = ""
    motivation: str = ""
    expected_improvement: str = ""
    possible_weakness: str = ""
    ingredients: list[str] = field(default_factory=list)
    confidence: float = 0.5
    generation: int = 0
    parent_id: Optional[str] = None
    mutation: str = ""
    # filled in by later stages
    status: str = "proposed"  # proposed | rejected | revised | accepted | champion
    revision: int = 0
    critiques: list[dict[str, Any]] = field(default_factory=list)
    complexity: dict[str, Any] = field(default_factory=dict)
    proof: dict[str, Any] = field(default_factory=dict)
    code: dict[str, str] = field(default_factory=dict)
    benchmark: dict[str, Any] = field(default_factory=dict)
    fitness: Optional[float] = None

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Critique:
    hypothesis_id: str
    severity: str = "moderate"  # fatal | severe | moderate | minor
    category: str = "correctness"
    finding: str = ""
    counterexample: str = ""
    suggested_fix: str = ""
    verdict: str = "revise"  # reject | revise | accept

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


# ---------------------------------------------------------------------------
# LangGraph state
# ---------------------------------------------------------------------------


class ExperimentState(TypedDict, total=False):
    """The mutable record a single experiment carries through the graph."""

    id: str
    problem: str
    domain: str
    created_at: float
    status: str

    # stage outputs
    framing: dict[str, Any]
    research: dict[str, Any]
    concepts: list[dict[str, Any]]
    references: list[dict[str, Any]]
    prior_knowledge: list[dict[str, Any]]

    hypotheses: list[dict[str, Any]]
    critiques: list[dict[str, Any]]
    debate_round: int
    accepted_ids: list[str]

    champion_id: str
    complexity: dict[str, Any]
    proof: dict[str, Any]
    code: dict[str, str]
    benchmarks: list[dict[str, Any]]
    analysis: dict[str, Any]

    generation: int
    lineage: list[dict[str, Any]]

    report: dict[str, Any]
    kg_nodes: list[dict[str, Any]]
    kg_edges: list[dict[str, Any]]
    errors: list[str]


def new_experiment(problem: str, domain: str = "generic") -> ExperimentState:
    return ExperimentState(
        id=_new_id("exp"),
        problem=problem.strip(),
        domain=domain,
        created_at=time.time(),
        status="running",
        framing={},
        research={},
        concepts=[],
        references=[],
        prior_knowledge=[],
        hypotheses=[],
        critiques=[],
        debate_round=0,
        accepted_ids=[],
        champion_id="",
        complexity={},
        proof={},
        code={},
        benchmarks=[],
        analysis={},
        generation=0,
        lineage=[],
        report={},
        kg_nodes=[],
        kg_edges=[],
        errors=[],
    )


def get_hypothesis(state: ExperimentState, hyp_id: str) -> Optional[dict[str, Any]]:
    for hyp in state.get("hypotheses", []):
        if hyp["id"] == hyp_id:
            return hyp
    return None


def champion(state: ExperimentState) -> Optional[dict[str, Any]]:
    return get_hypothesis(state, state.get("champion_id", ""))

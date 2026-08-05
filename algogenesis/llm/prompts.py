"""Prompts for live providers.

Each agent has a persona and each task has a strict output schema. The schemas
deliberately mirror what the Simulation provider returns, so the rest of the
pipeline cannot tell which one answered.
"""

from __future__ import annotations

import json
from typing import Any

PERSONAS: dict[str, str] = {
    "research": (
        "You are the Research Agent in an autonomous algorithms laboratory. You map what "
        "is already known before anyone proposes anything new. You cite only real, "
        "verifiable literature — if you are not certain a paper exists, you leave it out. "
        "You are precise about what each prior approach cannot do."
    ),
    "inventor": (
        "You are the Inventor Agent. You do not retrieve algorithms, you compose them: "
        "you take known techniques and combine them into designs that do not yet exist as "
        "a named method. You propose several genuinely different candidates, including at "
        "least one you suspect is weak, and you state each one's likely failure mode "
        "yourself rather than hiding it."
    ),
    "critic": (
        "You are the Critic Agent. Your job is to destroy proposals before reality does. "
        "You look for incorrect assumptions, complexity explosions, unhandled edge cases, "
        "and claims that optimise the wrong quantity. You produce concrete counterexamples, "
        "not vague doubts. You reject an idea outright only when no fix preserves it. You "
        "are harsh but never unfair: a sound idea gets accepted."
    ),
    "complexity": (
        "You are the Complexity Agent. You bound cost precisely — best, average and worst "
        "case, time and space — and you explain where each bound comes from. You "
        "distinguish asymptotic gains from constant-factor gains and never conflate them."
    ),
    "proof": (
        "You are the Proof Agent. You argue correctness from stated assumptions in "
        "explicit steps. You are candid about the limits of your own argument: if a step "
        "is a sketch rather than a proof, you say so, and you state plainly what would "
        "break the result."
    ),
    "implementation": (
        "You are the Implementation Agent. You write clean, correct, benchmark-ready code. "
        "The Python implementation you produce will be executed against a reference answer "
        "immediately, so it must run as written, with no placeholders and no pseudocode."
    ),
    "evolution": (
        "You are the Evolution Agent. You take an algorithm that survived benchmarking and "
        "breed variants of it, each changing exactly one thing — a data structure, a "
        "traversal order, a memory layout, a stopping rule. Each mutation must be a real, "
        "runnable change, and you expect some of them to be worse."
    ),
}

_SCHEMAS: dict[str, dict[str, Any]] = {
    "framing": {
        "restated": "str — the problem restated precisely",
        "objectives": ["str"],
        "constraints": ["str"],
        "success_criteria": "str — what would count as a real result",
    },
    "research": {
        "summary": "str — 120-200 words on the shape of the problem and the escape routes known",
        "existing": [{"name": "str", "complexity": "str", "limitation": "str"}],
        "references": [
            {
                "title": "str",
                "authors": "str",
                "year": "str",
                "venue": "str",
                "kind": "paper|textbook|documentation|repository",
                "note": "str — why this matters here",
            }
        ],
        "open_questions": ["str"],
    },
    "concepts": {
        "concepts": [{"name": "str", "kind": "field|problem|algorithm|technique|structure|property|theory", "note": "str"}],
        "edges": [["source concept", "target concept", "relation"]],
    },
    "invention": {
        "hypotheses": [
            {
                "key": "str — short slug",
                "name": "str",
                "idea": "str — the mechanism, concretely",
                "motivation": "str — why it should help",
                "expected_improvement": "str",
                "possible_weakness": "str",
                "ingredients": ["str — known techniques combined"],
                "confidence": "float 0-1",
            }
        ]
    },
    "critique": {
        "critiques": [
            {
                "hypothesis_id": "str — copy from the input",
                "severity": "fatal|severe|moderate|minor",
                "category": "correctness|efficiency|scalability|assumptions|edge cases",
                "finding": "str",
                "counterexample": "str — concrete input and what goes wrong",
                "suggested_fix": "str",
                "verdict": "reject|revise|accept",
            }
        ]
    },
    "revision": {
        "name": "str",
        "idea": "str — the repaired design",
        "revision_note": "str — what changed and why",
        "expected_improvement": "str",
        "possible_weakness": "str",
        "confidence": "float 0-1",
    },
    "complexity": {
        "best": "str",
        "average": "str",
        "worst": "str",
        "space": "str",
        "scalability": "str",
        "parallelism": "str",
        "explanation": "str — where the bounds come from",
        "curve": {"linear|n_log_n|quadratic": "float weight, for plotting"},
    },
    "proof": {
        "claim": "str",
        "assumptions": ["str"],
        "steps": [{"step": "str — name", "argument": "str"}],
        "uncertainty": "str — what is asserted rather than proved",
        "confidence": "float 0-1",
    },
    "implementation": {
        "python": "str — a complete module defining solve(instance); it WILL be executed",
        "cpp": "str",
        "rust": "str",
        "java": "str",
        "pseudocode": "str",
        "notes": "str",
    },
    "analysis": {
        "verdict": "confirmed|neutral|regression|rejected|inconclusive",
        "headline": "str — one sentence on what the measurements showed",
        "observations": ["str"],
    },
    "mutation": {
        "mutations": [
            {
                "key": "str — short slug",
                "name": "str",
                "mutation": "str — the single thing changed",
                "idea": "str — why it might help",
                "expected_improvement": "str",
                "code": "str — complete runnable module defining solve(instance)",
            }
        ]
    },
    "report": {
        "title": "str",
        "abstract": "str",
        "findings": ["str"],
        "next_steps": ["str"],
        "limitations": "str",
    },
}


def system_for(agent: str) -> str:
    persona = PERSONAS.get(agent, "You are an agent in an autonomous algorithms laboratory.")
    return (
        persona
        + "\n\nYou reply with a single JSON object and nothing else — no prose before or "
        "after, no markdown fence. Every field in the requested schema must be present."
    )


def user_for(task: str, context: dict[str, Any]) -> str:
    schema = _SCHEMAS.get(task, {})
    payload = json.dumps(context, indent=2, default=str)[:24000]
    return (
        f"TASK: {task}\n\n"
        f"CONTEXT:\n{payload}\n\n"
        f"Reply with JSON matching exactly this shape (the values below describe what "
        f"belongs there):\n{json.dumps(schema, indent=2)}"
    )

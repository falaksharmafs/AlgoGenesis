"""The Research Agent — reads before anyone invents."""

from __future__ import annotations

import time
from typing import Any

from ..bench.datasets import describe_domain
from .base import Agent


class ResearchAgent(Agent):
    key = "research"
    stage = "research"

    def run(self, state: dict[str, Any]) -> dict[str, Any]:
        problem = state["problem"]
        domain = state["domain"]
        spec = describe_domain(domain)

        # 1. Has this laboratory been here before?
        self.log("Querying semantic memory for related prior work…")
        recalled = self.ctx.semantic.search(problem, limit=4, kind="experiment")
        prior = self.ctx.store.prior_work(domain, limit=5)

        if recalled or prior:
            for item in prior:
                self.think(
                    f"Recalled from long-term memory: {item['name']} "
                    f"({item['mean_speedup']:.2f}x on “{item['problem'][:60]}”)"
                    if item.get("mean_speedup")
                    else f"Recalled from long-term memory: {item['name']}"
                )
        else:
            self.think("No prior experiments in this domain. Starting from the literature.")

        # 2. Survey the field.
        self.log(f"Classified as: {spec.label}. Surveying existing approaches…")
        research = self.call(
            "research",
            {"domain": domain, "problem": problem, "prior_work": prior},
        )

        for existing in research.get("existing", []):
            self.think(
                f"{existing['name']} — {existing['complexity']} · "
                f"limitation: {existing['limitation']}"
            )
            time.sleep(0.04)

        # 3. Pull the literature.
        references = research.get("references", [])
        self.log(f"Retrieved {len(references)} references.")
        for ref in references:
            self.ctx.store.record_reference(ref)
            self.emit(
                "reference",
                detail=f"{ref.get('authors','')} ({ref.get('year','')}) — {ref.get('title','')}",
                payload=ref,
            )
            time.sleep(0.03)

        self.artifact(
            "Research Summary",
            {
                "summary": research.get("summary", ""),
                "existing": research.get("existing", []),
                "references": references,
                "open_questions": research.get("open_questions", []),
            },
        )

        for question in research.get("open_questions", []):
            self.think(f"Open question: {question}")

        return {
            "research": research,
            "references": references,
            "prior_knowledge": prior,
        }

    # -- second stage owned by the same agent -------------------------------
    def map_concepts(self, state: dict[str, Any]) -> dict[str, Any]:
        stage = "concepts"
        self.log("Building the concept map…", stage=stage)

        mapping = self.call("concepts", {"domain": state["domain"], "problem": state["problem"]})
        concepts = mapping.get("concepts", [])
        edges = mapping.get("edges", [])

        new_nodes = 0
        for concept in concepts:
            is_new = self.ctx.store.upsert_node(
                concept["name"], concept.get("kind", "concept"), concept.get("note", "")
            )
            new_nodes += int(is_new)
            self.emit(
                "kg_node",
                stage=stage,
                detail=("New concept: " if is_new else "Reinforced: ") + concept["name"],
                payload={**concept, "is_new": is_new},
            )
            time.sleep(0.05)

        new_edges = 0
        for edge in edges:
            source, target, relation = edge[0], edge[1], edge[2]
            is_new = self.ctx.store.upsert_edge(source, target, relation)
            new_edges += int(is_new)
            self.emit(
                "kg_edge",
                stage=stage,
                detail=f"{source} —{relation}→ {target}",
                payload={
                    "source": source,
                    "target": target,
                    "relation": relation,
                    "is_new": is_new,
                },
            )
            time.sleep(0.04)

        self.log(
            f"Knowledge graph grew by {new_nodes} concept(s) and {new_edges} connection(s).",
            stage=stage,
        )

        return {
            "concepts": concepts,
            "kg_nodes": concepts,
            "kg_edges": [
                {"source": e[0], "target": e[1], "relation": e[2]} for e in edges
            ],
        }

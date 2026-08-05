"""The Knowledge Graph — the laboratory's spatial memory."""

from __future__ import annotations

import streamlit as st

from ...memory.knowledge_graph import bridges_between_domains, graph_stats, load_graph
from ...memory.semantic import SemanticIndex
from ...memory.store import Store
from .. import components as C
from ..graph_component import spatial_graph


def render(store: Store) -> None:
    payload = store.knowledge_graph()
    graph = load_graph(payload)
    stats = graph_stats(graph)

    C.page_header(
        "Knowledge Graph",
        "Everything the laboratory has connected. Hover a node to isolate its lineage; "
        "drag the timeline to watch the graph grow.",
        eyebrow="Spatial memory",
    )

    if not payload["nodes"]:
        C.empty_state(
            "The graph is empty.",
            "Concepts are added by the Research Agent during an experiment.",
            "◎",
        )
        return

    C.stat_row(
        [
            C.stat_tile("Concepts", stats["nodes"], "distinct ideas"),
            C.stat_tile("Connections", stats["edges"], "typed relations"),
            C.stat_tile("Avg. degree", stats["avg_degree"], "connections per concept"),
            C.stat_tile("Density", f"{stats['density']:.3f}", "of all possible links"),
            C.stat_tile("Clusters", stats["components"], "disconnected regions"),
            C.stat_tile("References", len(store.references()), "papers retained"),
        ]
    )

    st.write("")
    spatial_graph(payload["nodes"], payload["edges"], height=580)

    st.write("")
    left, right = st.columns([0.44, 0.56], gap="large")

    with left:
        C.section("Most connected concepts")
        rows = [
            (C.esc(hub["name"]), str(hub["degree"]))
            for hub in stats["hubs"]
        ]
        C.render(C.table(["Concept", "Degree"], rows, numeric=(1,)))

        bridges = bridges_between_domains(graph)
        if bridges:
            C.section("Load-bearing connections")
            C.render(
                '<div class="ag-card ag-card-static"><div class="ag-card-body">'
                "Removing any one of these would split the graph — they are the only "
                "path between two regions of the laboratory's knowledge."
                "</div></div>"
            )
            for source, target in bridges[:8]:
                C.render(
                    f'<div style="font-size:.8rem;color:#4B5563;padding:.28rem 0">'
                    f"{C.esc(source)} <span style='color:#9CA3AF'>—</span> {C.esc(target)}</div>"
                )

    with right:
        C.section("Semantic recall")
        query = st.text_input(
            "Search memory",
            placeholder="Ask what the laboratory already knows…",
            label_visibility="collapsed",
        )
        if query:
            hits = SemanticIndex().search(query, limit=6)
            if hits:
                for hit in hits:
                    C.render(
                        C.card(
                            f"{hit['kind']} · similarity {hit['score']:.2f}",
                            C.esc(hit["text"][:400]),
                        )
                    )
            else:
                C.empty_state("Nothing in memory resembles that yet.")

        C.section("Literature retained")
        for ref in store.references(limit=24):
            C.render(C.reference_row(ref))

"""The Evolution Tree — git history crossed with descent by modification."""

from __future__ import annotations

import streamlit as st

from ...memory.store import Store
from .. import components as C
from .. import viz
from ..theme import PLOTLY_CONFIG


def render(store: Store) -> None:
    lineage = store.lineage(limit=300)

    C.page_header(
        "Evolution",
        "Every algorithm has ancestors. Travel back through generations, compare "
        "mutations, and see which ones the clock rejected.",
        eyebrow="Descent with modification",
    )

    if not lineage:
        C.empty_state(
            "Nothing has been bred yet.",
            "Run an experiment; the Evolution Agent mutates whatever survives benchmarking.",
            "❖",
        )
        return

    experiments = sorted({record["experiment_id"] for record in lineage})
    labels = {}
    for experiment_id in experiments:
        matching = next(r for r in lineage if r["experiment_id"] == experiment_id)
        labels[f"{matching['problem'][:56]}"] = experiment_id

    picked = st.selectbox("Experiment", list(labels.keys()), label_visibility="collapsed")
    experiment_id = labels[picked]
    records = [r for r in lineage if r["experiment_id"] == experiment_id]

    verified = [r for r in records if r.get("correct")]
    improved = [r for r in verified if (r.get("mean_speedup") or 0) > 1]
    best = max(records, key=lambda r: r.get("fitness") or 0)

    C.stat_row(
        [
            C.stat_tile("Algorithms", len(records), "in this lineage"),
            C.stat_tile("Verified", len(verified), "matched the reference"),
            C.stat_tile("Improvements", len(improved), "beat the incumbent", tone="accent"),
            C.stat_tile(
                "Best fitness",
                f"{best.get('fitness') or 0:.3f}",
                C.esc(best.get("name", ""))[:26],
                tone="good",
            ),
            C.stat_tile(
                "Generations",
                max((r.get("generation") or 0) for r in records),
                "of selection",
            ),
        ]
    )

    st.write("")
    st.plotly_chart(
        viz.evolution_tree(records, height=430), use_container_width=True, config=PLOTLY_CONFIG
    )

    C.section("Every branch")
    rows = []
    for record in sorted(records, key=lambda r: -(r.get("fitness") or 0)):
        speedup = record.get("mean_speedup")
        rows.append(
            (
                C.esc(record.get("name", "")[:40]),
                C.pill(f"gen {record.get('generation', 0)}", "neutral"),
                C.esc((record.get("mutation") or "—")[:46]),
                f"{speedup:.2f}×" if speedup else "—",
                f"{record.get('fitness') or 0:.3f}",
                C.pill("verified", "positive")
                if record.get("correct")
                else C.pill("failed", "danger"),
            )
        )
    C.render(
        C.table(
            ["Algorithm", "Gen", "Mutation", "Speedup", "Fitness", "Correctness"],
            rows,
            numeric=(3, 4),
        )
    )

    with_code = [r for r in records if (r.get("code") or {}).get("python")]
    if len(with_code) >= 2:
        C.section("Compare two branches")
        names = [r["name"] for r in with_code]
        left, right = st.columns(2)
        with left:
            a = st.selectbox("Branch A", names, index=0, key="evo_a")
        with right:
            b = st.selectbox("Branch B", names, index=min(1, len(names) - 1), key="evo_b")
        ra = next(r for r in with_code if r["name"] == a)
        rb = next(r for r in with_code if r["name"] == b)
        C.render(
            C.diff_pane(
                ra["code"]["python"], rb["code"]["python"], old_label=a, new_label=b
            )
        )

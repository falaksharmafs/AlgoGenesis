"""The Benchmark Arena and the Complexity Visualiser.

Comparing algorithms should be enjoyable, and complexity should be shown rather
than asserted. No plain tables where a curve teaches more.
"""

from __future__ import annotations

import streamlit as st

from ...bench.baselines import BASELINES
from ...memory.store import Store
from .. import components as C
from .. import viz
from ..theme import PLOTLY_CONFIG


def _arena(store: Store) -> None:
    board = store.leaderboard(limit=40)
    if not board:
        C.empty_state(
            "No algorithms have been measured yet.",
            "Run an experiment in the Lab — every candidate is executed for real.",
            "▲",
        )
        return

    names = {f"{entry['name']} · {entry['mean_speedup']:.2f}×": entry for entry in board}
    picked = st.multiselect(
        "Algorithms to compare",
        list(names.keys()),
        default=list(names.keys())[: min(3, len(names))],
        label_visibility="collapsed",
    )
    if not picked:
        C.banner("Select at least one algorithm to compare.", "info")
        return

    chosen = [names[label] for label in picked]
    detailed = []
    for entry in chosen:
        record = next(
            (a for a in store.algorithms_for(entry["experiment_id"]) if a["id"] == entry["id"]),
            None,
        )
        if record and record.get("benchmark", {}).get("points"):
            detailed.append(record)

    if not detailed:
        C.empty_state("No measurement detail was stored for that selection.")
        return

    controls = st.columns([0.26, 0.26, 0.48])
    with controls[0]:
        log_scale = st.checkbox("Logarithmic axes", value=False)
    with controls[1]:
        show_baseline = st.checkbox("Show baseline", value=True)

    C.section("Runtime against input size")
    figure = viz.runtime_chart(
        detailed[0]["benchmark"]["points"],
        label=detailed[0]["name"],
        baseline_name=detailed[0]["benchmark"].get("baseline_name", "Baseline"),
        show_baseline=show_baseline,
        log_scale=log_scale,
        height=380,
    )
    palette = ["#8B5CF6", "#0E7C5A", "#B45309", "#06B6D4", "#EC4899"]
    for index, record in enumerate(detailed[1:]):
        points = record["benchmark"]["points"]
        figure.add_scatter(
            x=[p["size"] for p in points],
            y=[p["candidate_ms"] for p in points],
            name=record["name"],
            mode="lines+markers",
            line={
                "color": palette[index % len(palette)],
                "width": 2.4,
                "shape": "spline",
                "smoothing": 0.9,
            },
            marker={
                "size": 7,
                "color": "#FFFFFF",
                "line": {"color": palette[index % len(palette)], "width": 2},
            },
        )
    st.plotly_chart(figure, use_container_width=True, config=PLOTLY_CONFIG)

    # -- the race ----------------------------------------------------------
    largest = max(
        (p["size"] for record in detailed for p in record["benchmark"]["points"]), default=0
    )
    sizes = sorted({p["size"] for record in detailed for p in record["benchmark"]["points"]})
    if len(sizes) > 1:
        C.section("Algorithm race")
        chosen_size = st.select_slider(
            "Instance size", options=sizes, value=largest, key="race_size"
        )
        entries = []
        for record in detailed:
            match = next(
                (p for p in record["benchmark"]["points"] if p["size"] == chosen_size), None
            )
            if match:
                entries.append({"name": record["name"][:38], "ms": match["candidate_ms"]})
            baseline_ms = next(
                (
                    p.get("baseline_ms")
                    for p in record["benchmark"]["points"]
                    if p["size"] == chosen_size and p.get("baseline_ms")
                ),
                None,
            )
            if baseline_ms and not any(e["name"].startswith("baseline") for e in entries):
                entries.append(
                    {
                        "name": f"baseline · {record['benchmark'].get('baseline_name','')}"[:38],
                        "ms": baseline_ms,
                    }
                )
        if entries:
            st.plotly_chart(
                viz.race_chart(entries), use_container_width=True, config=PLOTLY_CONFIG
            )

    C.section("Measurements")
    rows = []
    for record in detailed:
        bench = record["benchmark"]
        rows.append(
            (
                C.esc(record["name"][:38]),
                C.esc(bench.get("baseline_name", "")[:26]),
                f"{bench.get('mean_speedup') or 0:.2f}×",
                f"{bench.get('peak_kb') or 0:,.0f}",
                f"{record.get('fitness') or 0:.3f}",
                C.pill("verified", "positive")
                if bench.get("correct")
                else C.pill("failed", "danger"),
            )
        )
    C.render(
        C.table(
            ["Algorithm", "Measured against", "Speedup", "Peak KB", "Fitness", "Correctness"],
            rows,
            numeric=(2, 3, 4),
        )
    )

    C.banner(
        "Every number here came from executing the code on this machine, in a separate "
        "interpreter, against a seeded instance and a trusted reference answer. They "
        "establish a relative ordering between these implementations — not a portable "
        "performance claim.",
        "info",
    )


def _complexity_lab() -> None:
    C.render(
        '<div class="ag-card ag-card-static"><div class="ag-card-body">'
        "Drag the input size. Watch the curves separate. This is what the notation "
        "actually means — the point at which one algorithm stops being a reasonable "
        "choice is a place on this chart, not a symbol."
        "</div></div>"
    )
    st.write("")

    left, right = st.columns([0.66, 0.34], gap="large")
    with right:
        selected = st.multiselect(
            "Curves",
            list(viz.COMPLEXITY_FUNCTIONS.keys()),
            default=["O(n)", "O(n log n)", "O(n²)"],
        )
        highlight = st.selectbox("Highlight", ["none", *selected])
        log_scale = st.checkbox("Logarithmic y-axis", value=False)
        n_max = st.slider("Input size (n)", min_value=10, max_value=5000, value=1000, step=10)

        if len(selected) >= 2:
            import math

            costs = {
                name: viz.COMPLEXITY_FUNCTIONS[name]([n_max])[0] for name in selected
            }
            cheapest = min(costs, key=costs.get)
            dearest = max(costs, key=costs.get)
            ratio = costs[dearest] / max(1e-9, costs[cheapest])
            C.render(
                C.card(
                    f"At n = {n_max:,}",
                    f"{C.esc(dearest)} does <strong>{ratio:,.0f}×</strong> the work of "
                    f"{C.esc(cheapest)}.",
                )
            )

    with left:
        st.plotly_chart(
            viz.complexity_chart(
                selected,
                n_max,
                highlight=None if highlight == "none" else highlight,
                log_scale=log_scale,
                height=430,
            ),
            use_container_width=True,
            config=PLOTLY_CONFIG,
        )

    C.section("The incumbents this laboratory measures against")
    rows = [
        (
            C.esc(key),
            C.esc(value["name"]),
            f'<span class="ag-mono">{C.esc(value["complexity"])}</span>',
        )
        for key, value in BASELINES.items()
    ]
    C.render(C.table(["Domain", "Baseline algorithm", "Cost"], rows))


def render(store: Store) -> None:
    C.page_header(
        "Benchmark Arena",
        "Compare what the laboratory has built, and see what complexity classes "
        "actually cost.",
        eyebrow="Proving grounds",
    )
    arena_tab, complexity_tab = st.tabs(["Arena", "Complexity visualiser"])
    with arena_tab:
        st.write("")
        _arena(store)
    with complexity_tab:
        st.write("")
        _complexity_lab()

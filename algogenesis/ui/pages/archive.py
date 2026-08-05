"""The Archive — every experiment, permanently inspectable."""

from __future__ import annotations

import time

import streamlit as st

from ...memory.store import Store
from .. import components as C


def _ago(timestamp: float | None) -> str:
    if not timestamp:
        return "—"
    delta = max(0, time.time() - float(timestamp))
    for unit, seconds in (("d", 86400), ("h", 3600), ("m", 60)):
        if delta >= seconds:
            return f"{int(delta // seconds)}{unit} ago"
    return "just now"


def render(store: Store) -> None:
    experiments = store.list_experiments(limit=200)

    C.page_header(
        "Archive",
        "Nothing is forgotten. Every experiment keeps its reasoning, its rejected "
        "ideas, its measurements and its full event log.",
        eyebrow="Long-term memory",
    )

    if not experiments:
        C.empty_state("The archive is empty.", "Run an experiment in the Lab.", "◫")
        return

    labels = {
        f"{record['problem'][:64]}  ·  {_ago(record.get('created_at'))}": record["id"]
        for record in experiments
    }
    picked = st.selectbox("Experiment", list(labels.keys()), label_visibility="collapsed")
    record = store.get_experiment(labels[picked])
    if not record:
        C.empty_state("That experiment could not be loaded.")
        return

    state = record.get("state", {})
    report = record.get("report", {})

    C.stat_row(
        [
            C.stat_tile("Status", record.get("status", "—"), C.esc(record.get("domain", ""))),
            C.stat_tile(
                "Champion", (record.get("champion_name") or "—")[:22], "selected by measurement"
            ),
            C.stat_tile(
                "Speedup",
                f"{record['mean_speedup']:.2f}×" if record.get("mean_speedup") else "—",
                "over the incumbent",
                tone="accent",
            ),
            C.stat_tile("Verdict", record.get("verdict") or "—", "from the measurements"),
            C.stat_tile(
                "Duration",
                f"{record.get('duration_s') or 0:.0f}s",
                f"{record.get('generations', 0)} generation(s)",
            ),
        ]
    )

    st.write("")
    overview, artifacts, log = st.tabs(["Overview", "Artifacts", "Full event log"])

    with overview:
        st.write("")
        if report:
            C.render(
                f"""
                <div class="ag-panel">
                  <div style="font-size:1.1rem;font-weight:640;letter-spacing:-.022em">
                    {C.esc(report.get('title',''))}
                  </div>
                  <div style="font-size:.875rem;color:#4B5563;line-height:1.72;margin-top:.65rem">
                    {C.esc(report.get('abstract',''))}
                  </div>
                </div>
                """
            )
        algorithms = store.algorithms_for(record["id"])
        if algorithms:
            C.section("Algorithms produced")
            rows = [
                (
                    C.esc(a["name"][:40]),
                    C.pill(a.get("status", ""), "neutral"),
                    f"gen {a.get('generation', 0)}",
                    f"{a['mean_speedup']:.2f}×" if a.get("mean_speedup") else "—",
                    C.pill("verified", "positive")
                    if a.get("correct")
                    else C.pill("unverified", "neutral"),
                )
                for a in algorithms
            ]
            C.render(
                C.table(["Algorithm", "Status", "Gen", "Speedup", "Correctness"], rows, numeric=(3,))
            )

    with artifacts:
        st.write("")
        if not state:
            C.empty_state("No stored state for this experiment.")
        else:
            for label, key in [
                ("Problem framing", "framing"),
                ("Research summary", "research"),
                ("Complexity analysis", "complexity"),
                ("Correctness argument", "proof"),
                ("Performance analysis", "analysis"),
            ]:
                payload = state.get(key)
                if payload:
                    with st.expander(label):
                        st.json(payload, expanded=False)

            champ = next(
                (h for h in state.get("hypotheses", []) if h["id"] == state.get("champion_id")),
                None,
            )
            if champ and (champ.get("code") or {}).get("python"):
                C.section("Champion implementation")
                C.render(
                    C.code_pane(
                        champ["code"]["python"],
                        title=f"Python · {champ['name']}",
                        subtitle="executed and measured",
                    )
                )

    with log:
        st.write("")
        events = store.events_for(record["id"], limit=3000)
        if not events:
            C.empty_state("No events were recorded.")
        else:
            kinds = sorted({e["kind"] for e in events})
            picked_kinds = st.multiselect("Filter", kinds, default=kinds, key="log_filter")
            filtered = [e for e in events if e["kind"] in picked_kinds]
            origin = filtered[0]["ts"] if filtered else 0
            C.render(C.feed(filtered, origin=origin, limit=1200))

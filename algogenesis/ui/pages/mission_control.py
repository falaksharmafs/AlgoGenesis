"""Mission Control — not a homepage. The state of an active research facility."""

from __future__ import annotations

import time
from typing import Any

import streamlit as st

from ...memory.store import Store
from .. import components as C
from .. import viz
from ..theme import PLOTLY_CONFIG

BADGES = [
    ("◈", "First Discovery", "one verified improvement", lambda s: s["discoveries"] >= 1),
    ("▲", "Benchmark Champion", "a 10× result", lambda s: (s["best_speedup"] or 0) >= 10),
    ("❖", "Selective Pressure", "20 algorithms bred", lambda s: s["algorithms"] >= 20),
    ("◍", "Well Read", "25 references retained", lambda s: s["papers"] >= 25),
    ("◎", "Cartographer", "60 concepts mapped", lambda s: s["concepts"] >= 60),
    ("★", "Level 4 Researcher", "10 experiments run", lambda s: s["experiments"] >= 10),
]


def _ago(timestamp: float | None) -> str:
    if not timestamp:
        return "—"
    delta = max(0, time.time() - float(timestamp))
    for unit, seconds in (("d", 86400), ("h", 3600), ("m", 60)):
        if delta >= seconds:
            return f"{int(delta // seconds)}{unit} ago"
    return "just now"


def render(store: Store) -> None:
    stats = store.stats()
    experiments = store.list_experiments(limit=8)

    C.page_header(
        "Mission Control",
        "Everything the laboratory is doing, has done, and has learned.",
        eyebrow="Live",
    )

    C.stat_row(
        [
            C.stat_tile("Experiments", stats["experiments"], f"{stats['running']} running"),
            C.stat_tile("Algorithms bred", stats["algorithms"], f"{stats['verified']} verified"),
            C.stat_tile(
                "Discoveries",
                stats["discoveries"],
                "verified and faster than the incumbent",
                tone="accent",
            ),
            C.stat_tile(
                "Best speedup",
                f"{stats['best_speedup']:.2f}×" if stats["best_speedup"] else "—",
                "over a textbook baseline",
                tone="good",
            ),
            C.stat_tile("Concepts mapped", stats["concepts"], f"{stats['connections']} connections"),
            C.stat_tile("Measurements", stats["benchmark_runs"], "real executions on this machine"),
        ]
    )

    if not stats["experiments"]:
        st.write("")
        C.empty_state(
            "The laboratory has never been run.",
            "Open the Lab and give it a problem. Everything on this page fills in from real work.",
            "◈",
        )
        return

    st.write("")
    left, right = st.columns([0.58, 0.42], gap="large")

    with left:
        C.section("Recent experiments")
        rows = []
        for record in experiments:
            status = record.get("status", "")
            tone = {"complete": "positive", "running": "accent", "failed": "danger"}.get(
                status, "neutral"
            )
            speedup = record.get("mean_speedup")
            rows.append(
                (
                    C.esc(record["problem"][:58]),
                    C.pill(record.get("domain", ""), "neutral"),
                    C.pill(status, tone),
                    f"{speedup:.2f}×" if speedup else "—",
                    _ago(record.get("created_at")),
                )
            )
        C.render(C.table(["Problem", "Domain", "Status", "Speedup", "When"], rows, numeric=(3,)))

        C.section("Knowledge growth")
        series = store.growth_series()
        if series:
            st.plotly_chart(
                viz.growth_chart(series), use_container_width=True, config=PLOTLY_CONFIG
            )
        else:
            C.empty_state("Nothing recorded yet.")

    with right:
        C.section("Leaderboard")
        board = store.leaderboard(limit=8)
        if board:
            rows = [
                (
                    f"{index + 1}",
                    C.esc(entry["name"][:34]),
                    f"{entry['mean_speedup']:.2f}×",
                    C.pill(f"gen {entry.get('generation', 0)}", "neutral"),
                )
                for index, entry in enumerate(board)
            ]
            C.render(C.table(["", "Algorithm", "Speedup", ""], rows, numeric=(2,)))
        else:
            C.empty_state("No verified algorithms yet.")

        C.section("Milestones")
        badge_html = "".join(
            C.badge(glyph, title, sub, unlocked=test(stats))
            for glyph, title, sub, test in BADGES
        )
        C.render(f'<div style="display:flex;flex-wrap:wrap;gap:.45rem">{badge_html}</div>')

        C.section("Research activity")
        activity = store.recent_activity(limit=18)
        if activity:
            C.render(C.feed(activity))
        else:
            C.empty_state("No activity recorded.")

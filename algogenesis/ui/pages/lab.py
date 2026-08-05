"""The Lab — where an experiment is incited, and then watched.

The choreography follows the design spec:

  Phase 1  The Incitation   a single large input on an otherwise blank canvas
  Phase 2  The Awakening    the agent roster wakes, telemetry flashes inside it
  Phase 3  The Forge        canvas splits: workflow tree left, code pane right
  Phase 4  The Crucible     the Critic flags a node; the design is patched, diffed
  Phase 5  The Proving      the benchmark arena draws itself as results arrive

The user is never shown a spinner. They are shown work.
"""

from __future__ import annotations

import time
from typing import Any

import streamlit as st

from ...bench.datasets import DOMAINS, describe_domain, detect_domain
from ...config import LabSettings, available_providers, has_live_provider
from ...events import AGENTS, STAGES
from ...graph.pipeline import launch_experiment
from .. import components as C
from ..theme import PLOTLY_CONFIG
from .. import viz

EXAMPLES = [
    "Design a faster shortest path algorithm for sparse graphs",
    "Invent a sorting algorithm that exploits partially ordered data",
    "Find a substring search method that skips more of the text",
    "Optimise a single pass over a numeric sequence",
]


# ---------------------------------------------------------------------------
# Phase 1 — The Incitation
# ---------------------------------------------------------------------------


def _incitation() -> None:
    st.write("")
    left, right = st.columns([0.62, 0.38], gap="large")

    with left:
        C.render(
            """
            <div style="padding-top:1.2rem">
              <div class="ag-eyebrow">Autonomous research laboratory</div>
              <div style="font-size:2.5rem;font-weight:660;letter-spacing:-.04em;line-height:1.08">
                What should the<br/>laboratory investigate?
              </div>
              <div class="ag-subtitle">
                State a problem in computer science. Nine agents will retrieve the
                literature, propose designs, attack them, prove what survives,
                implement it, and measure it against the textbook incumbent.
              </div>
            </div>
            """
        )
        st.write("")

        st.markdown('<div class="ag-hero-input">', unsafe_allow_html=True)
        problem = st.text_area(
            "Research problem",
            value=st.session_state.get("draft_problem", ""),
            height=132,
            placeholder="Design a faster shortest path algorithm for sparse graphs…",
            label_visibility="collapsed",
            key="problem_input",
        )
        st.markdown("</div>", unsafe_allow_html=True)

        detected = detect_domain(problem) if problem.strip() else None
        if detected:
            spec = describe_domain(detected)
            C.render(
                f"""
                <div style="margin:.55rem 0 .2rem 0;display:flex;gap:.45rem;align-items:center">
                  {C.pill("routed to", "neutral")}{C.pill(spec.label, "accent")}
                  <span style="font-size:.755rem;color:#9CA3AF">
                    benchmarked against {spec.summary[:1].lower() + spec.summary[1:]}
                  </span>
                </div>
                """
            )

        st.write("")
        go, clear = st.columns([0.24, 0.76])
        with go:
            launch = st.button("Begin research  →", type="primary", use_container_width=True)
        with clear:
            C.render(
                '<div style="font-size:.755rem;color:#9CA3AF;padding-top:.62rem">'
                "Every stage is inspectable. Nothing is skipped.</div>"
            )

        if launch and problem.strip():
            st.session_state.pending_problem = problem.strip()
            st.rerun()
        elif launch:
            C.banner("Enter a problem statement first.", "warn")

    with right:
        C.render('<div class="ag-section" style="margin-top:1.6rem">Try one of these</div>')
        for index, example in enumerate(EXAMPLES):
            if st.button(example, key=f"ex_{index}", use_container_width=True):
                st.session_state.draft_problem = example
                st.rerun()

        C.render('<div class="ag-section">The roster</div>')
        for key, meta in list(AGENTS.items())[1:]:
            C.render(
                f"""
                <div style="display:flex;gap:.6rem;align-items:flex-start;padding:.34rem .1rem">
                  <div class="ag-agent-glyph" style="background:{meta['colour']};width:22px;height:22px;
                       flex:0 0 22px;border-radius:6px;font-size:11px">{meta['glyph']}</div>
                  <div>
                    <div style="font-size:.775rem;font-weight:600">{C.esc(meta['name'])}</div>
                    <div style="font-size:.715rem;color:#9CA3AF;line-height:1.45">{C.esc(meta['role'])}</div>
                  </div>
                </div>
                """
            )


# ---------------------------------------------------------------------------
# Phases 2-5 — the live run
# ---------------------------------------------------------------------------


def _telemetry_text(event: Any) -> str:
    detail = (event.title + " " if event.title else "") + (event.detail or "")
    return detail.strip()[:74]


def _run_live(problem: str, settings: LabSettings) -> None:
    """Stream one experiment. The script blocks here and paints as work lands."""
    run = launch_experiment(problem, settings, pace=1.0 if settings.force_simulation else 0.0)
    st.session_state.active_run = run

    # The input has become the session title.
    C.page_header(problem, eyebrow="Experiment in progress")

    agents_slot = st.empty()
    st.write("")
    left, right = st.columns([0.34, 0.66], gap="large")
    with left:
        C.render('<div class="ag-section">Workflow</div>')
        rail_slot = st.empty()
        focus_slot = st.empty()
    with right:
        C.render('<div class="ag-section">Live telemetry</div>')
        feed_slot = st.empty()
    canvas_slot = st.container()

    statuses: dict[str, str] = {k: "idle" for k in AGENTS}
    telemetry: dict[str, str] = {}
    timings: dict[str, float] = {}
    done_stages: list[str] = []
    flagged: list[str] = []
    current: str | None = None
    events: list[Any] = []
    origin = time.time()

    bench_series: dict[str, list[dict[str, Any]]] = {}
    hypotheses: dict[str, dict[str, Any]] = {}
    last_paint = 0.0

    def paint(force: bool = False) -> None:
        nonlocal last_paint
        now = time.time()
        if not force and now - last_paint < 0.12:
            return
        last_paint = now
        with agents_slot:
            C.agent_grid(statuses, telemetry)
        rail_slot.markdown(
            C.workflow_rail(done_stages, current, timings, flagged), unsafe_allow_html=True
        )
        feed_slot.markdown(C.feed(events, origin=origin), unsafe_allow_html=True)

    paint(force=True)

    for event in run.bus.stream(poll=0.05):
        events.append(event)

        if event.kind == "stage_start":
            current = event.stage
            for key in statuses:
                if statuses[key] == "active":
                    statuses[key] = "done"
            statuses[event.agent] = "active"
            telemetry[event.agent] = event.title or ""
        elif event.kind == "stage_end":
            timings[event.stage] = event.payload.get("elapsed_s", 0.0)
            if event.stage not in done_stages:
                done_stages.append(event.stage)
        elif event.kind in {"log", "thought", "call_start", "bench_start"}:
            telemetry[event.agent] = _telemetry_text(event)
        elif event.kind == "critique":
            telemetry[event.agent] = _telemetry_text(event)
            if event.payload.get("verdict") == "reject" and "debate" not in flagged:
                flagged.append("debate")
        elif event.kind == "hypothesis":
            hypotheses[event.payload["id"]] = event.payload
        elif event.kind in {"bench_point"}:
            label = event.payload.get("label", "candidate")
            bench_series.setdefault(label, []).append(event.payload)
            telemetry[event.agent] = _telemetry_text(event)
        elif event.kind == "bench_error":
            flagged.append("benchmark")
            telemetry[event.agent] = _telemetry_text(event)
        elif event.kind == "error":
            flagged.append(event.stage)

        paint()

        # Phase 5 — the arena draws itself while the benchmark is still running.
        if event.kind == "bench_point":
            primary = next(iter(bench_series))
            points = bench_series[primary]
            if len(points) >= 2:
                with focus_slot.container():
                    st.plotly_chart(
                        viz.runtime_chart(points, label=primary, height=210),
                        use_container_width=True,
                        config=PLOTLY_CONFIG,
                    )

    for key in statuses:
        statuses[key] = "done" if statuses[key] == "active" else statuses[key]
    current = None
    paint(force=True)

    run.thread.join(timeout=15)
    st.session_state.active_run = None
    st.session_state.last_result = run.final_state
    st.session_state.last_error = run.error
    st.session_state.pending_problem = None

    if run.error:
        C.banner(f"The experiment halted: {C.esc(run.error)}", "bad")
        if st.button("Return to the lab"):
            st.rerun()
        return

    st.session_state.result_events = [e.as_dict() for e in run.bus.history]
    st.rerun()


# ---------------------------------------------------------------------------
# The finished experiment
# ---------------------------------------------------------------------------


def _result_view(state: dict[str, Any]) -> None:
    champ = next(
        (h for h in state.get("hypotheses", []) if h["id"] == state.get("champion_id")), None
    )
    bench = (champ or {}).get("benchmark") or {}
    analysis = state.get("analysis", {})
    report = state.get("report", {})

    C.page_header(state["problem"], eyebrow="Experiment complete")

    verdict = analysis.get("verdict", "inconclusive")
    tone = {
        "confirmed": "good",
        "neutral": "info",
        "regression": "warn",
        "rejected": "bad",
    }.get(verdict, "info")
    C.banner(f"<strong>{verdict.upper()}</strong> — {C.esc(analysis.get('headline',''))}", tone)
    st.write("")

    C.stat_row(
        [
            C.stat_tile("Champion", (champ or {}).get("name", "—")[:22], "selected by measurement"),
            C.stat_tile(
                "Speedup",
                f"{bench.get('mean_speedup', 0):.2f}×" if bench.get("mean_speedup") else "—",
                f"vs {bench.get('baseline_name','baseline')}",
                tone="accent",
            ),
            C.stat_tile(
                "Correctness",
                "verified" if bench.get("correct") else "failed",
                "against reference answer",
                tone="good" if bench.get("correct") else "",
            ),
            C.stat_tile("Generations", state.get("generation", 0), "of mutation and selection"),
            C.stat_tile(
                "Rejected",
                sum(1 for h in state.get("hypotheses", []) if h.get("status") == "rejected"),
                "killed by the Critic",
            ),
        ]
    )

    tabs = st.tabs(
        ["Report", "Research", "Debate", "Analysis", "Implementation", "Arena", "Lineage"]
    )

    with tabs[0]:
        st.write("")
        C.render(
            f"""
            <div class="ag-panel">
              <div style="font-size:1.15rem;font-weight:640;letter-spacing:-.022em">
                {C.esc(report.get('title',''))}
              </div>
              <div style="font-size:.885rem;color:#4B5563;line-height:1.72;margin-top:.7rem">
                {C.esc(report.get('abstract',''))}
              </div>
            </div>
            """
        )
        C.section("Findings")
        for finding in report.get("findings", []):
            if finding:
                C.render(
                    f'<div style="font-size:.855rem;color:#4B5563;line-height:1.6;'
                    f'padding:.3rem 0 .3rem .9rem;border-left:2px solid #E5E7EB;margin-bottom:.35rem">'
                    f"{C.esc(finding)}</div>"
                )
        if report.get("limitations"):
            C.section("Limitations")
            C.banner(C.esc(report["limitations"]), "warn")
        if report.get("next_steps"):
            C.section("Open questions")
            for step in report["next_steps"]:
                C.render(
                    f'<div style="font-size:.83rem;color:#9CA3AF;padding:.22rem 0">→ {C.esc(step)}</div>'
                )

    with tabs[1]:
        st.write("")
        research = state.get("research", {})
        C.render(
            f'<div class="ag-card ag-card-static"><div class="ag-card-body">'
            f'{C.esc(research.get("summary",""))}</div></div>'
        )
        left, right = st.columns([0.52, 0.48], gap="large")
        with left:
            C.section("Prior art and its limits")
            rows = [
                (
                    C.esc(item.get("name", "")),
                    f'<span class="ag-mono">{C.esc(item.get("complexity",""))}</span>',
                    C.esc(item.get("limitation", "")),
                )
                for item in research.get("existing", [])
            ]
            C.render(C.table(["Approach", "Cost", "Limitation"], rows))
        with right:
            C.section("Literature retrieved")
            for ref in state.get("references", []):
                C.render(C.reference_row(ref))

    with tabs[2]:
        st.write("")
        C.section("Proposals")
        for hyp in state.get("hypotheses", []):
            if hyp.get("generation", 0) == 0:
                C.render(C.hypothesis_card(hyp))

        C.section("The Critic's attacks")
        for critique in state.get("critiques", []):
            named = dict(critique)
            match = next(
                (
                    h
                    for h in state.get("hypotheses", [])
                    if h["id"] == critique.get("hypothesis_id")
                ),
                None,
            )
            named["hypothesis_name"] = (match or {}).get("name", "Proposal")
            C.render(C.critique_card(named))

        revised = [h for h in state.get("hypotheses", []) if h.get("idea_before")]
        if revised:
            C.section("How the design changed under criticism")
            for hyp in revised:
                st.markdown(f"**{hyp['name']}**")
                C.render(
                    C.diff_pane(
                        hyp["idea_before"],
                        hyp["idea"],
                        old_label="Original proposal",
                        new_label="After the Critic",
                    )
                )
                if hyp.get("revision_note"):
                    C.render(
                        f'<div style="font-size:.8rem;color:#9CA3AF;margin:.5rem 0 1rem 0;'
                        f'font-style:italic">{C.esc(hyp["revision_note"])}</div>'
                    )

    with tabs[3]:
        st.write("")
        complexity = state.get("complexity", {})
        proof = state.get("proof", {})
        left, right = st.columns(2, gap="large")
        with left:
            C.section("Complexity")
            rows = [
                (label, f'<span class="ag-mono">{C.esc(complexity.get(key, "—"))}</span>')
                for label, key in [
                    ("Best case", "best"),
                    ("Average case", "average"),
                    ("Worst case", "worst"),
                    ("Space", "space"),
                ]
            ]
            C.render(C.table(["Case", "Bound"], rows))
            if complexity.get("explanation"):
                C.render(
                    f'<div class="ag-card ag-card-static" style="margin-top:.7rem">'
                    f'<div class="ag-card-body">{C.esc(complexity["explanation"])}</div></div>'
                )
            for label, key in [("Scalability", "scalability"), ("Parallelism", "parallelism")]:
                if complexity.get(key):
                    C.render(C.card(label, C.esc(complexity[key])))
        with right:
            C.section("Correctness argument")
            if proof.get("claim"):
                C.render(
                    f'<div class="ag-card ag-card-static"><div class="ag-card-title">Claim</div>'
                    f'<div class="ag-card-body">{C.esc(proof["claim"])}</div></div>'
                )
            if proof.get("assumptions"):
                C.render(
                    '<div style="margin-top:.6rem"><div class="ag-hyp-meta-label">Assumptions</div>'
                    + "".join(
                        f'<div style="font-size:.8rem;color:#4B5563;padding:.2rem 0">· {C.esc(a)}</div>'
                        for a in proof["assumptions"]
                    )
                    + "</div>"
                )
            for step in proof.get("steps", []):
                with st.expander(step.get("step", "Step")):
                    st.write(step.get("argument", ""))
            if proof.get("uncertainty"):
                C.banner(
                    f"<strong>Stated limits of this argument.</strong> {C.esc(proof['uncertainty'])}",
                    "warn",
                )

    with tabs[4]:
        st.write("")
        code = (champ or {}).get("code") or state.get("code", {})
        languages = [
            ("python", "Python"),
            ("cpp", "C++"),
            ("rust", "Rust"),
            ("java", "Java"),
            ("pseudocode", "Pseudocode"),
        ]
        available = [(key, label) for key, label in languages if code.get(key)]
        if not available:
            C.empty_state("No implementation was produced.")
        else:
            picked = st.radio(
                "Language",
                [label for _, label in available],
                horizontal=True,
                label_visibility="collapsed",
            )
            key = next(k for k, label in available if label == picked)
            C.render(
                C.code_pane(
                    code[key],
                    title=f"{picked} · {(champ or {}).get('name','')}",
                    subtitle="executed and measured" if key == "python" else "for inspection",
                )
            )
            if code.get("notes"):
                C.render(
                    f'<div style="font-size:.79rem;color:#9CA3AF;margin-top:.6rem;line-height:1.6">'
                    f'{C.esc(code["notes"])}</div>'
                )

    with tabs[5]:
        st.write("")
        points = bench.get("points", [])
        if not points:
            C.empty_state("Nothing was measured.")
        else:
            controls = st.columns([0.28, 0.28, 0.44])
            with controls[0]:
                show_baseline = st.checkbox("Show baseline curve", value=True)
            with controls[1]:
                log_scale = st.checkbox("Logarithmic axes", value=False)
            st.plotly_chart(
                viz.runtime_chart(
                    points,
                    label=(champ or {}).get("name", "Candidate"),
                    baseline_name=bench.get("baseline_name", "Baseline"),
                    show_baseline=show_baseline,
                    log_scale=log_scale,
                ),
                use_container_width=True,
                config=PLOTLY_CONFIG,
            )
            left, right = st.columns(2, gap="large")
            with left:
                C.section("Advantage by scale")
                st.plotly_chart(
                    viz.speedup_chart(points), use_container_width=True, config=PLOTLY_CONFIG
                )
            with right:
                C.section("Peak memory")
                st.plotly_chart(
                    viz.memory_chart(points), use_container_width=True, config=PLOTLY_CONFIG
                )

            C.section("Every measurement")
            rows = [
                (
                    f"{p['size']:,}",
                    f"{p['candidate_ms']:.3f}",
                    f"{p['baseline_ms']:.3f}" if p.get("baseline_ms") else "—",
                    f"{p['speedup']:.2f}×" if p.get("speedup") else "—",
                    f"{p.get('peak_kb',0):,.0f}",
                    C.pill("correct", "positive") if p["correct"] else C.pill("wrong", "danger"),
                )
                for p in points
            ]
            C.render(
                C.table(
                    ["n", "candidate (ms)", "baseline (ms)", "speedup", "peak KB", "verified"],
                    rows,
                    numeric=(0, 1, 2, 3, 4),
                )
            )

    with tabs[6]:
        st.write("")
        lineage = state.get("lineage", [])
        mutants = [h for h in state.get("hypotheses", []) if h.get("generation", 0) > 0]
        if not lineage:
            C.empty_state(
                "No descendants were bred.",
                "Evolution only runs when the parent passes verification.",
            )
        else:
            records = [
                {
                    "id": (champ or {}).get("parent_id") or "root",
                    "name": "Parent design",
                    "generation": 0,
                    "fitness": 0,
                    "correct": True,
                    "parent_id": None,
                }
            ]
            root_id = records[0]["id"]
            for entry in lineage:
                records.append({**entry, "parent_id": entry.get("parent_id") or root_id})
            st.plotly_chart(
                viz.evolution_tree(records), use_container_width=True, config=PLOTLY_CONFIG
            )

            C.section("Mutations, and what the clock said")
            for mutant in sorted(mutants, key=lambda m: -(m.get("fitness") or 0)):
                C.render(C.hypothesis_card(mutant))

            if len(mutants) >= 2:
                C.section("Compare any two branches")
                names = [m["name"] for m in mutants]
                left, right = st.columns(2)
                with left:
                    a = st.selectbox("Branch A", names, index=0)
                with right:
                    b = st.selectbox("Branch B", names, index=min(1, len(names) - 1))
                ma = next(m for m in mutants if m["name"] == a)
                mb = next(m for m in mutants if m["name"] == b)
                C.render(
                    C.diff_pane(
                        (ma.get("code") or {}).get("python", ""),
                        (mb.get("code") or {}).get("python", ""),
                        old_label=a,
                        new_label=b,
                    )
                )

    st.write("")
    if st.button("Run another experiment", type="primary"):
        st.session_state.last_result = None
        st.session_state.draft_problem = ""
        st.rerun()


# ---------------------------------------------------------------------------
# entry point
# ---------------------------------------------------------------------------


def render(settings: LabSettings) -> None:
    if st.session_state.get("pending_problem"):
        _run_live(st.session_state.pending_problem, settings)
        return

    if st.session_state.get("last_result"):
        _result_view(st.session_state.last_result)
        return

    if not has_live_provider():
        C.banner(
            "<strong>Simulation mode.</strong> No model API keys are configured, so the "
            "agents reason from a curated offline corpus — real citations, scripted "
            "argument. The benchmarks are still executed for real, so the measurements "
            "on this page are genuine. Add a key in Settings to have live models reason "
            "from scratch.",
            "info",
        )
    _incitation()

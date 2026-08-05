"""Practice — bring your own solution and find out what is true about it.

The laboratory's other mode. Instead of inventing an algorithm from nothing,
this takes code you already wrote, executes it against a reference answer,
reads its growth curve off the clock, and measures it against the known
optimal on the same machine.

Deliberately, the known approaches and hints stay hidden until you submit.
Being told the answer before you try is not practice.
"""

from __future__ import annotations

import time
from typing import Any, Optional

import streamlit as st

from ...analysis.review import ANALYSIS_STAGES, launch_review
from ...config import LabSettings, has_live_provider
from ...memory.store import Store
from ...problems import DIFFICULTIES, FAMILIES, all_problems, get, search, stats
from .. import components as C
from .. import viz
from ..theme import PLOTLY_CONFIG

STARTER = """class Solution:
    def {entry}(self, {args}):
        # your solution here
        pass
"""

_VERDICT_TONE = {
    "optimal": ("good", "positive"),
    "good": ("good", "positive"),
    "correct": ("info", "accent"),
    "suboptimal": ("warn", "warning"),
    "incorrect": ("bad", "danger"),
    "unreadable": ("bad", "danger"),
}


# ---------------------------------------------------------------------------
# Browser
# ---------------------------------------------------------------------------


def _browser(store: Store) -> None:
    catalogue = stats()
    practice = store.practice_stats()

    C.stat_row(
        [
            C.stat_tile("Problems", catalogue["total"], f"{catalogue['families']} families"),
            C.stat_tile("Easy", catalogue["easy"], "warm-ups"),
            C.stat_tile("Medium", catalogue["medium"], "the bulk of it"),
            C.stat_tile("Hard", catalogue["hard"], "the interesting ones"),
            C.stat_tile("Attempted", practice.get("attempted", 0), "distinct problems", tone="accent"),
            C.stat_tile(
                "Reached optimal",
                practice.get("optimal", 0),
                f"of {practice.get('total', 0)} submissions",
                tone="good",
            ),
        ]
    )

    st.write("")
    filters = st.columns([0.4, 0.28, 0.32])
    with filters[0]:
        query = st.text_input(
            "Search", placeholder="Search by name, number or tag…", label_visibility="collapsed"
        )
    with filters[1]:
        difficulty = st.multiselect(
            "Difficulty", DIFFICULTIES, default=[], placeholder="Any difficulty"
        )
    with filters[2]:
        present = sorted({p.family for p in all_problems()})
        family = st.multiselect(
            "Family",
            present,
            default=[],
            format_func=lambda key: FAMILIES.get(key, key),
            placeholder="Any family",
        )

    results = search(query, difficulty=difficulty, families=family)
    if not results:
        C.empty_state("Nothing matches those filters.", "Try widening the search.")
        return

    attempted = {r["problem_slug"]: r for r in store.reviews(limit=400)}

    C.render(f'<div class="ag-section">{len(results)} problem(s)</div>')
    for problem in results:
        record = attempted.get(problem.slug)
        tone = {"Easy": "positive", "Medium": "warning", "Hard": "danger"}[problem.difficulty]

        badge = ""
        if record:
            verdict = record.get("verdict", "")
            _, pill_tone = _VERDICT_TONE.get(verdict, ("info", "neutral"))
            badge = C.pill(verdict, pill_tone)

        left, right = st.columns([0.86, 0.14])
        with left:
            C.render(
                f"""
                <div style="padding:.55rem .1rem;border-bottom:1px solid #E5E7EB">
                  <div style="display:flex;align-items:center;gap:.5rem;flex-wrap:wrap">
                    <span style="font-size:.87rem;font-weight:600">{C.esc(problem.label)}</span>
                    {C.pill(problem.difficulty, tone)}
                    {C.pill(FAMILIES.get(problem.family, problem.family), "neutral")}
                    {badge}
                  </div>
                  <div style="font-size:.79rem;color:#9CA3AF;margin-top:.22rem;line-height:1.5">
                    {C.esc(problem.statement[:130])}…
                  </div>
                </div>
                """
            )
        with right:
            if st.button("Open", key=f"open_{problem.slug}", use_container_width=True):
                st.session_state.practice_slug = problem.slug
                st.session_state.practice_review = None
                st.rerun()


# ---------------------------------------------------------------------------
# Problem detail + submission
# ---------------------------------------------------------------------------


def _problem_view(problem, settings: LabSettings, store: Store) -> None:
    tone = {"Easy": "positive", "Medium": "warning", "Hard": "danger"}[problem.difficulty]

    back, _ = st.columns([0.16, 0.84])
    with back:
        if st.button("←  All problems", use_container_width=True):
            st.session_state.practice_slug = None
            st.session_state.practice_review = None
            st.rerun()

    C.render(
        f"""
        <div style="margin-top:.6rem">
          <div style="display:flex;align-items:center;gap:.5rem;flex-wrap:wrap">
            {C.pill(problem.difficulty, tone)}
            {C.pill(FAMILIES.get(problem.family, problem.family), "neutral")}
            {"".join(C.pill(tag, "neutral") for tag in problem.tags[:4])}
          </div>
          <h1 class="ag-title" style="margin-top:.5rem">{C.esc(problem.title)}</h1>
        </div>
        """
    )

    left, right = st.columns([0.46, 0.54], gap="large")

    with left:
        C.render(
            f"""
            <div class="ag-panel" style="margin-top:.8rem">
              <div style="font-size:.885rem;line-height:1.72;color:#111827">
                {C.esc(problem.statement)}
              </div>
              <div style="margin-top:.9rem;padding-top:.8rem;border-top:1px solid #E5E7EB">
                <div class="ag-hyp-meta-label">Signature</div>
                <div class="ag-mono" style="font-size:.78rem;color:#0070F3;margin-top:.3rem">
                  {C.esc(problem.signature)}
                </div>
              </div>
              <div style="margin-top:.7rem">
                <div class="ag-hyp-meta-label">How it is measured</div>
                <div style="font-size:.79rem;color:#4B5563;margin-top:.25rem;line-height:1.55">
                  {C.esc(problem.scale_note)} Sizes: {", ".join(f"{s:,}" for s in problem.sizes)}.
                </div>
              </div>
            </div>
            """
        )

        if problem.hints:
            with st.expander("Hint  ·  spoiler"):
                for hint in problem.hints:
                    st.write(f"— {hint}")

        with st.expander("Known approaches  ·  full spoiler"):
            C.banner(
                "This gives away the intended solution. It is here for after you have "
                "tried, or when you want to study the ladder of approaches.",
                "warn",
            )
            rows = [
                (
                    C.esc(approach.name) + (" " + C.pill("optimal", "positive") if approach.optimal else ""),
                    f'<span class="ag-mono">{C.esc(approach.time)}</span>',
                    f'<span class="ag-mono">{C.esc(approach.space)}</span>',
                    C.esc(approach.note),
                )
                for approach in problem.approaches
            ]
            C.render(C.table(["Approach", "Time", "Space", "Note"], rows))

        history = store.reviews(limit=6, problem_slug=problem.slug)
        if history:
            C.section("Your previous attempts")
            rows = []
            for record in history:
                verdict = record.get("verdict", "")
                _, pill_tone = _VERDICT_TONE.get(verdict, ("info", "neutral"))
                rows.append(
                    (
                        C.pill(verdict, pill_tone),
                        C.esc(record.get("measured") or "—"),
                        f"{record['vs_optimal']:.2f}×" if record.get("vs_optimal") else "—",
                        time.strftime("%d %b %H:%M", time.localtime(record["created_at"])),
                    )
                )
            C.render(C.table(["Verdict", "Measured", "vs optimal", "When"], rows, numeric=(2,)))

    with right:
        C.render('<div class="ag-section" style="margin-top:.8rem">Your solution</div>')
        starter = STARTER.format(entry=problem.entry, args=", ".join(problem.args))
        code = st.text_area(
            "Solution",
            value=st.session_state.get(f"code_{problem.slug}", starter),
            height=340,
            label_visibility="collapsed",
            key=f"code_{problem.slug}",
        )

        controls = st.columns([0.42, 0.58])
        with controls[0]:
            claimed = st.selectbox(
                "Complexity you think you wrote",
                ["(don't check)", "O(1)", "O(log n)", "O(n)", "O(n log n)", "O(n^1.5)", "O(n²)", "O(n³)"],
                help="The measured growth curve will be checked against this claim.",
            )
        with controls[1]:
            C.render(
                '<div style="font-size:.755rem;color:#9CA3AF;padding-top:1.85rem;line-height:1.5">'
                "Your code runs in a separate interpreter with a timeout. It is not a "
                "security sandbox.</div>"
            )

        if st.button("Analyse my solution  →", type="primary", use_container_width=True):
            if not code.strip() or "your solution here" in code:
                C.banner("Write a solution first.", "warn")
            else:
                st.session_state.practice_pending = {
                    "slug": problem.slug,
                    "code": code,
                    "claimed": "" if claimed.startswith("(") else claimed,
                }
                st.rerun()


# ---------------------------------------------------------------------------
# Live review
# ---------------------------------------------------------------------------


def _run_review(problem, pending: dict[str, Any], settings: LabSettings) -> None:
    C.page_header(problem.title, eyebrow="Analysing your solution")

    left, right = st.columns([0.34, 0.66], gap="large")
    with left:
        C.render('<div class="ag-section">Progress</div>')
        rail_slot = st.empty()
    with right:
        C.render('<div class="ag-section">Live</div>')
        feed_slot = st.empty()

    run = launch_review(
        problem, pending["code"], settings, claimed_complexity=pending.get("claimed", "")
    )

    done: list[str] = []
    current: Optional[str] = None
    flags: list[str] = []
    timings: dict[str, float] = {}
    events: list[Any] = []
    origin = time.time()
    last_paint = 0.0

    def rail_html() -> str:
        items = ""
        for index, stage in enumerate(ANALYSIS_STAGES):
            sid = stage["id"]
            if sid in flags:
                row, glyph = "ag-rail-item ag-rail-flag", "!"
            elif sid == current:
                row, glyph = "ag-rail-item ag-rail-active", stage["icon"]
            elif sid in done:
                row, glyph = "ag-rail-item ag-rail-done", "✓"
            else:
                row, glyph = "ag-rail-item", str(index + 1)
            line = ""
            if index < len(ANALYSIS_STAGES) - 1:
                cls = "ag-rail-line ag-rail-line-done" if sid in done else "ag-rail-line"
                line = f'<span class="{cls}"></span>'
            elapsed = timings.get(sid)
            stamp = f'<span class="ag-rail-time">{elapsed:.1f}s</span>' if elapsed else ""
            items += (
                f'<div class="{row}">{line}<span class="ag-rail-node">{glyph}</span>'
                f'<span class="ag-rail-label">{C.esc(stage["label"])}</span>{stamp}</div>'
            )
        return C.html_of(f'<div class="ag-rail">{items}</div>')

    def paint(force: bool = False) -> None:
        nonlocal last_paint
        now = time.time()
        if not force and now - last_paint < 0.1:
            return
        last_paint = now
        rail_slot.markdown(rail_html(), unsafe_allow_html=True)
        feed_slot.markdown(C.feed(events, origin=origin), unsafe_allow_html=True)

    paint(force=True)

    for event in run.bus.stream(poll=0.05):
        events.append(event)
        if event.kind == "stage_start":
            current = event.stage
        elif event.kind == "stage_end":
            timings[event.stage] = event.payload.get("elapsed_s", 0.0)
            if event.stage not in done:
                done.append(event.stage)
        elif event.kind in {"bench_error", "error"}:
            if event.stage not in flags:
                flags.append(event.stage)
        paint()

    current = None
    paint(force=True)
    run.thread.join(timeout=20)

    st.session_state.practice_pending = None
    st.session_state.practice_review = run.review
    st.rerun()


# ---------------------------------------------------------------------------
# Result
# ---------------------------------------------------------------------------


def _result_view(problem, review) -> None:
    banner_tone, _ = _VERDICT_TONE.get(review.verdict, ("info", "neutral"))

    C.page_header(problem.title, eyebrow="Analysis complete")
    C.banner(f"<strong>{review.verdict.upper()}</strong> — {C.esc(review.headline)}", banner_tone)
    st.write("")

    fit = review.fit
    C.stat_row(
        [
            C.stat_tile(
                "Correctness",
                f"{review.edge_cases_passed}/{review.edge_cases_total}",
                "trials passed",
                tone="good" if review.correct else "",
            ),
            C.stat_tile(
                "Measured growth",
                fit.label if fit and fit.confident else "—",
                f"log-log slope {fit.exponent:.2f}" if fit and fit.confident else "not readable",
                tone="accent",
            ),
            C.stat_tile(
                "vs known optimal",
                f"{review.vs_optimal:.2f}×" if review.vs_optimal else "—",
                "at the largest instance",
            ),
            C.stat_tile(
                "vs brute force",
                f"{review.benchmark.mean_speedup:.1f}×"
                if review.benchmark and review.benchmark.mean_speedup
                else "—",
                "mean across the sweep",
            ),
            C.stat_tile("Findings", len(review.findings), "raised by the review"),
        ]
    )

    tabs = st.tabs(["Findings", "Performance", "Growth curve", "Improvement", "Your code"])

    with tabs[0]:
        st.write("")
        if review.failing_cases:
            C.section("Failing cases")
            C.banner(
                "These are real instances your code got wrong. The smallest one is "
                "small enough to trace by hand.",
                "bad",
            )
            rows = [
                (
                    f"{case['size']}",
                    f"{case.get('seed','')}",
                    f'<span class="ag-mono">{C.esc(str(case.get("got", case.get("crash",""))) [:70])}</span>',
                    f'<span class="ag-mono">{C.esc(str(case.get("expected",""))[:70])}</span>',
                )
                for case in review.failing_cases[:8]
            ]
            C.render(C.table(["n", "seed", "your answer", "expected"], rows, numeric=(0, 1)))

        if not review.findings:
            if review.verdict == "unreadable":
                C.empty_state(
                    "The submission could not be parsed.",
                    review.error or "Fix the syntax error above and submit again.",
                    "✕",
                )
            elif not review.correct:
                C.empty_state(
                    "The submission is incorrect.",
                    "See the failing cases above — correctness is the only finding "
                    "that matters until they pass.",
                    "✕",
                )
            else:
                C.empty_state(
                    "Nothing to raise.",
                    "Correct, and level with the known optimal on these instances.",
                    "✓",
                )
        else:
            C.section("Review")
            for finding in review.findings:
                severity = finding.get("severity", "minor")
                tone = {
                    "fatal": "danger",
                    "severe": "danger",
                    "moderate": "warning",
                    "minor": "neutral",
                }.get(severity, "neutral")
                C.render(
                    f"""
                    <div class="ag-hyp {'ag-hyp-rejected' if severity in ('fatal','severe') else ''}">
                      <div class="ag-hyp-head">
                        <span class="ag-hyp-name">{C.esc(finding.get('title',''))}</span>
                        {C.pill(severity, tone)}
                        {C.pill(finding.get('category',''), 'neutral')}
                      </div>
                      <div class="ag-hyp-idea">{C.esc(finding.get('detail',''))}</div>
                    </div>
                    """
                )

        if review.claim_check.get("verdict"):
            C.section("Complexity you claimed")
            severity = review.claim_check.get("severity", "info")
            C.banner(
                C.esc(review.claim_check["verdict"]),
                {"good": "good", "bad": "bad"}.get(severity, "info"),
            )

    with tabs[1]:
        st.write("")
        if not (review.benchmark and review.benchmark.points):
            C.empty_state(
                "Nothing was timed.",
                "A wrong answer is not measured — correctness comes first.",
            )
        else:
            controls = st.columns([0.26, 0.26, 0.48])
            with controls[0]:
                show_brute = st.checkbox("Show brute force", value=True)
            with controls[1]:
                log_scale = st.checkbox("Logarithmic axes", value=False)

            st.plotly_chart(
                viz.submission_chart(
                    review.benchmark.points,
                    review.optimal_benchmark.points if review.optimal_benchmark else [],
                    show_brute=show_brute,
                    log_scale=log_scale,
                ),
                use_container_width=True,
                config=PLOTLY_CONFIG,
            )

            C.section("Every measurement")
            optimal_by_size = {
                p["size"]: p["candidate_ms"]
                for p in (review.optimal_benchmark.points if review.optimal_benchmark else [])
            }
            rows = []
            for point in review.benchmark.points:
                optimal_ms = optimal_by_size.get(point["size"])
                rows.append(
                    (
                        f"{point['size']:,}",
                        f"{point['candidate_ms']:.3f}",
                        f"{optimal_ms:.3f}" if optimal_ms else "—",
                        f"{point['baseline_ms']:.3f}" if point.get("baseline_ms") else "—",
                        f"{point['candidate_ms'] / optimal_ms:.2f}×" if optimal_ms else "—",
                        f"{point.get('peak_kb', 0):,.0f}",
                    )
                )
            C.render(
                C.table(
                    ["n", "yours (ms)", "optimal (ms)", "brute (ms)", "ratio", "peak KB"],
                    rows,
                    numeric=(0, 1, 2, 3, 4, 5),
                )
            )

    with tabs[2]:
        st.write("")
        if not (fit and review.fit_points):
            C.empty_state("No growth curve could be read.")
        else:
            C.render(
                f'<div class="ag-card ag-card-static"><div class="ag-card-body">'
                f"{C.esc(fit.note)}</div></div>"
            )
            st.write("")
            st.plotly_chart(
                viz.fit_chart(review.fit_points, fit),
                use_container_width=True,
                config=PLOTLY_CONFIG,
            )
            left, right = st.columns(2, gap="large")
            with left:
                C.section("How each class would look")
                rows = [
                    (
                        C.esc(name),
                        f"{slope:.2f}",
                        C.pill("measured", "accent")
                        if name == fit.best
                        else (C.pill("close", "neutral") if name == fit.ambiguous_with else ""),
                    )
                    for name, slope in (fit.expected_slopes or {}).items()
                ]
                C.render(
                    C.table(["Complexity", "Expected slope", ""], rows, numeric=(1,))
                )
            with right:
                C.section("What this is and is not")
                C.banner(
                    "This is a measurement, not a proof. It reads the exponent from a "
                    "log-log fit of real timings on this machine. Adjacent classes are "
                    "reported as a range when the sweep cannot separate them.",
                    "info",
                )
                if review.optimal_fit and review.optimal_fit.confident:
                    C.render(
                        C.card(
                            "The known optimal, measured the same way",
                            f"{C.esc(review.optimal_fit.label)} — slope "
                            f"{review.optimal_fit.exponent:.2f}",
                        )
                    )

    with tabs[3]:
        st.write("")
        if not review.improvements:
            C.empty_state(
                "No improvement was proposed.",
                "This runs after a correct submission.",
            )
        for improvement in review.improvements:
            kind = improvement.get("kind")
            C.render(
                f"""
                <div class="ag-hyp ag-hyp-champion">
                  <div class="ag-hyp-head">
                    <span class="ag-hyp-name">{C.esc(improvement.get('name',''))}</span>
                    {C.pill('reference solution' if kind == 'reference' else 'rewrite', 'accent')}
                    {C.pill(improvement.get('complexity',''), 'neutral') if improvement.get('complexity') else ''}
                  </div>
                  <div class="ag-hyp-idea">{C.esc(improvement.get('rationale',''))}</div>
                </div>
                """
            )
            if improvement.get("code"):
                C.section("Yours, against it")
                C.render(
                    C.diff_pane(
                        review.code,
                        improvement["code"],
                        old_label="Your solution",
                        new_label=improvement.get("name", "Improved"),
                    )
                )
        if review.improvements and review.improvements[0].get("kind") == "reference":
            C.banner(
                "In Simulation mode the laboratory cannot rewrite your code — that "
                "needs a live model. What is shown is the catalogue's own optimal "
                "solution, measured on the same instances as yours.",
                "info",
            )

    with tabs[4]:
        st.write("")
        C.render(
            C.code_pane(
                review.code,
                title=f"Submitted · {problem.entry}",
                subtitle=f"{review.edge_cases_passed}/{review.edge_cases_total} trials passed",
            )
        )

    st.write("")
    again, browse = st.columns([0.2, 0.8])
    with again:
        if st.button("Try again", type="primary", use_container_width=True):
            st.session_state.practice_review = None
            st.rerun()
    with browse:
        if st.button("Another problem", use_container_width=True):
            st.session_state.practice_slug = None
            st.session_state.practice_review = None
            st.rerun()


# ---------------------------------------------------------------------------
# entry point
# ---------------------------------------------------------------------------


def render(settings: LabSettings) -> None:
    store = Store()
    st.session_state.setdefault("practice_slug", None)
    st.session_state.setdefault("practice_pending", None)
    st.session_state.setdefault("practice_review", None)

    pending = st.session_state.get("practice_pending")
    if pending:
        problem = get(pending["slug"])
        if problem:
            _run_review(problem, pending, settings)
            return

    review = st.session_state.get("practice_review")
    if review is not None:
        problem = get(review.problem_slug)
        if problem:
            _result_view(problem, review)
            return

    slug = st.session_state.get("practice_slug")
    if slug:
        problem = get(slug)
        if problem:
            _problem_view(problem, settings, store)
            return

    C.page_header(
        "Practice",
        "Bring a solution you already wrote. It gets executed against a reference "
        "answer, timed against the known optimal on this machine, and its growth "
        "curve read off the clock.",
        eyebrow="Bring your own code",
    )
    if not has_live_provider():
        C.banner(
            "<strong>Simulation mode.</strong> Correctness, timings and the growth "
            "curve are all real — they come from executing your code. What needs a "
            "live model is rewriting your solution; without one you get the "
            "catalogue's optimal as a measured comparison instead.",
            "info",
        )
    _browser(store)

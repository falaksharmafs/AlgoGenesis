"""Learn Mode — every algorithm gets its own workspace.

Not a page that shows you code. A room you can stay in: watch it run line by
line, change the input and watch it again, read where it came from, see what it
costs, find out what people get wrong about it, and get graded hints without
being handed the answer.
"""

from __future__ import annotations

import random
from typing import Any, Optional

import streamlit as st

from ...learn.catalogue import CATEGORIES, AlgorithmEntry, categories, get_algorithm
from ...learn.implementations import LANGUAGE_LABEL
from ...learn.trace import run_trace
from ...problems import get as get_problem
from .. import components as C
from ..trace_component import algorithm_player

SHAPES = {
    "shuffled": "Random order",
    "sorted": "Already sorted",
    "reversed": "Reverse sorted",
    "few-unique": "Few distinct values",
    "nearly": "Nearly sorted",
    "mixed": "Positive and negative",
}


def _make_data(shape: str, size: int, seed: int) -> list[int]:
    rng = random.Random(seed)
    if shape == "sorted":
        return sorted(rng.sample(range(1, size * 5), size))
    if shape == "reversed":
        return sorted(rng.sample(range(1, size * 5), size), reverse=True)
    if shape == "few-unique":
        return [rng.choice([3, 9, 14, 21, 28]) for _ in range(size)]
    if shape == "nearly":
        values = sorted(rng.sample(range(1, size * 5), size))
        for _ in range(max(1, size // 8)):
            i, j = rng.randrange(size), rng.randrange(size)
            values[i], values[j] = values[j], values[i]
        return values
    if shape == "mixed":
        return [rng.randint(-18, 18) for _ in range(size)]
    return [rng.randint(2, size * 3) for _ in range(size)]


# ---------------------------------------------------------------------------
# Browser
# ---------------------------------------------------------------------------


def _browser() -> None:
    grouped = categories()
    total = sum(len(v) for v in grouped.values())

    C.page_header(
        "Learn",
        "Every algorithm here is a workspace, not an article. Watch it execute line "
        "by line on input you choose, then read where it came from and what it costs.",
        eyebrow="Interactive laboratory",
    )

    query = st.text_input(
        "Search", placeholder="Search algorithms…", label_visibility="collapsed"
    )

    for key, label in CATEGORIES.items():
        entries = grouped.get(key, [])
        if query:
            entries = [
                e
                for e in entries
                if query.lower() in f"{e.name} {e.tagline} {e.slug}".lower()
            ]
        if not entries:
            continue

        C.render(f'<div class="ag-section">{C.esc(label)}</div>')
        for row_start in range(0, len(entries), 3):
            columns = st.columns(3, gap="small")
            for column, entry in zip(columns, entries[row_start : row_start + 3]):
                with column:
                    C.render(
                        f"""
                        <div class="ag-card" style="min-height:120px">
                          <div class="ag-card-title">{C.esc(entry.name)}</div>
                          <div class="ag-card-body" style="min-height:2.6em">
                            {C.esc(entry.tagline)}
                          </div>
                          <div style="margin-top:.6rem;display:flex;gap:.3rem;flex-wrap:wrap">
                            {C.pill(entry.average, "accent")}
                            {C.pill(entry.space + " space", "neutral")}
                            {C.pill("stable", "positive") if entry.stable else ""}
                          </div>
                        </div>
                        """
                    )
                    if st.button(
                        f"Open {entry.name}", key=f"learn_{entry.slug}", use_container_width=True
                    ):
                        st.session_state.learn_slug = entry.slug
                        st.session_state.hint_level = 0
                        st.rerun()

    if not total:
        C.empty_state("No algorithms yet.")


# ---------------------------------------------------------------------------
# Workspace
# ---------------------------------------------------------------------------


def _visualise(entry: AlgorithmEntry) -> None:
    controls = st.columns([0.26, 0.24, 0.22, 0.28])
    with controls[0]:
        shapes = list(SHAPES.keys())
        default_shape = entry.demo_shape if entry.demo_shape in shapes else "shuffled"
        shape = st.selectbox(
            "Input shape",
            shapes,
            index=shapes.index(default_shape),
            format_func=lambda key: SHAPES[key],
            key=f"shape_{entry.slug}",
        )
    with controls[1]:
        size = st.slider(
            "Elements", 6, 48, entry.demo_size, key=f"size_{entry.slug}"
        )
    with controls[2]:
        seed = st.number_input("Seed", 1, 9999, 7, key=f"seed_{entry.slug}")
    with controls[3]:
        st.write("")
        if st.button("New input", use_container_width=True, key=f"reroll_{entry.slug}"):
            st.session_state[f"seed_{entry.slug}"] = random.randint(1, 9999)
            st.rerun()

    # Searching algorithms need a target, and it must be sorted for binary search.
    if entry.slug == "binary-search":
        shape = "sorted"
    data = _make_data(shape, int(size), int(seed))

    kwargs: dict[str, Any] = {}
    if entry.trace_kwargs:
        pick = st.columns([0.3, 0.7])
        with pick[0]:
            present = st.checkbox("Target is present", value=True, key=f"present_{entry.slug}")
        target = (
            data[len(data) // 3] if present else (max(data) + 7 if entry.slug != "two-sum-sorted" else max(data) * 3)
        )
        if entry.slug == "two-sum-sorted":
            target = (data[2] + data[-3]) if present else max(data) * 3
        kwargs["target"] = target
        with pick[1]:
            C.render(
                f'<div style="padding-top:1.9rem;font-size:.8rem;color:#4B5563">'
                f"Searching for <strong>{target}</strong></div>"
            )

    trace = run_trace(entry.traced, data, name=entry.name, **kwargs)

    if trace.truncated:
        C.banner(
            "This trace hit the step limit and was cut short. Reduce the number of "
            "elements to see the whole run.",
            "warn",
        )

    algorithm_player(trace.as_dict(), name=entry.name, height=360)

    C.render(
        '<div style="font-size:.755rem;color:#9CA3AF;margin-top:.2rem">'
        "Space plays and pauses · arrow keys step · drag the scrubber to move anywhere "
        "in the run. The highlighted line is the line that produced the current frame."
        "</div>"
    )

    st.write("")
    left, right = st.columns([0.5, 0.5], gap="large")
    with left:
        C.section("What this run cost")
        rows = [
            ("Comparisons", f"{trace.comparisons:,}"),
            ("Swaps", f"{trace.swaps:,}"),
            ("Writes", f"{trace.writes:,}"),
            ("Max recursion depth", str(trace.max_depth)),
            ("Recorded steps", f"{len(trace.steps):,}"),
        ]
        C.render(C.table(["Measure", "Count"], rows, numeric=(1,)))
    with right:
        C.section("Try this")
        C.render(
            f"""
            <div class="ag-card ag-card-static"><div class="ag-card-body">
            Run it on <strong>already sorted</strong> input, then on <strong>reverse
            sorted</strong>, and compare the comparison counts above. For
            {C.esc(entry.name)} the difference between those two is the whole story of
            its best and worst case — and you can see it rather than take it on trust.
            </div></div>
            """
        )


def _code(entry: AlgorithmEntry) -> None:
    sources = entry.code
    if not sources:
        C.empty_state(
            "No implementations recorded for this algorithm yet.",
            "Only code that has been compiled and executed is shown here.",
        )
        return

    C.banner(
        "Every implementation below was compiled and run against randomised inputs "
        "before it was allowed onto this page. Nothing here is unverified.",
        "good",
    )
    st.write("")

    labels = [LANGUAGE_LABEL[key] for key in sources]
    picked = st.radio(
        "Language", labels, horizontal=True, label_visibility="collapsed",
        key=f"lang_{entry.slug}",
    )
    key = next(k for k in sources if LANGUAGE_LABEL[k] == picked)

    C.render(
        C.code_pane(
            sources[key],
            title=f"{picked} · {entry.name}",
            subtitle="compiled and self-tested",
        )
    )

    if len(sources) > 1:
        C.section("Compare two languages")
        columns = st.columns(2)
        with columns[0]:
            left_label = st.selectbox("Left", labels, index=0, key=f"cmpL_{entry.slug}")
        with columns[1]:
            right_label = st.selectbox(
                "Right", labels, index=min(1, len(labels) - 1), key=f"cmpR_{entry.slug}"
            )
        left_key = next(k for k in sources if LANGUAGE_LABEL[k] == left_label)
        right_key = next(k for k in sources if LANGUAGE_LABEL[k] == right_label)
        C.render(
            C.diff_pane(
                sources[left_key], sources[right_key],
                old_label=left_label, new_label=right_label,
            )
        )
        C.render(
            '<div style="font-size:.78rem;color:#9CA3AF;margin-top:.5rem;line-height:1.55">'
            "The algorithm is identical in every column — the complexity does not change "
            "with the language. What differs is memory management, how the array is "
            "passed, and how much the standard library gives you."
            "</div>"
        )


def _write_it_yourself(entry: AlgorithmEntry) -> None:
    """The bridge out of Learn and into actually writing the thing."""
    problems = [p for p in (get_problem(slug) for slug in entry.solves) if p]

    C.render(
        f"""
        <div class="ag-panel" style="border-color:#CFE3FD;background:#F7FBFF">
          <div style="font-size:1.02rem;font-weight:640;letter-spacing:-.02em">
            Now write it yourself
          </div>
          <div style="font-size:.865rem;color:#4B5563;line-height:1.65;margin-top:.4rem">
            You have watched {C.esc(entry.name)} execute. The next step is writing it
            from memory and having it measured — correctness against a reference
            answer, growth curve read off the clock, and a ranking against the known
            optimal on this machine.
          </div>
        </div>
        """
    )
    st.write("")

    if problems:
        C.section("Problems this algorithm solves")
        for problem in problems:
            tone = {"Easy": "positive", "Medium": "warning", "Hard": "danger"}[
                problem.difficulty
            ]
            row = st.columns([0.78, 0.22])
            with row[0]:
                C.render(
                    f"""
                    <div style="padding:.5rem .1rem">
                      <div style="display:flex;align-items:center;gap:.5rem;flex-wrap:wrap">
                        <span style="font-size:.87rem;font-weight:600">{C.esc(problem.label)}</span>
                        {C.pill(problem.difficulty, tone)}
                      </div>
                      <div style="font-size:.79rem;color:#9CA3AF;margin-top:.2rem;line-height:1.5">
                        {C.esc(problem.statement[:118])}…
                      </div>
                    </div>
                    """
                )
            with row[1]:
                if st.button(
                    "Write it  →",
                    key=f"solve_{entry.slug}_{problem.slug}",
                    type="primary",
                    use_container_width=True,
                ):
                    st.session_state.page = "practice"
                    st.session_state.practice_slug = problem.slug
                    st.session_state.practice_review = None
                    st.session_state.practice_pending = None
                    st.rerun()
    else:
        C.render(
            '<div class="ag-card ag-card-static"><div class="ag-card-body">'
            "No catalogue problem maps directly onto this algorithm yet. You can still "
            "open the Playground and pick any problem to work on."
            "</div></div>"
        )
        st.write("")
        if st.button("Open the Playground  →", type="primary"):
            st.session_state.page = "practice"
            st.session_state.practice_slug = None
            st.session_state.practice_review = None
            st.rerun()


def _teacher(entry: AlgorithmEntry) -> None:
    level = st.session_state.get("hint_level", 0)

    C.render(
        """
        <div class="ag-card ag-card-static"><div class="ag-card-body">
        The Teacher will not hand you the answer. Hints get progressively stronger —
        take only as many as you need, and try to write the code between each one.
        </div></div>
        """
    )
    st.write("")

    for index in range(level):
        if index < len(entry.hints):
            C.render(
                f"""
                <div class="ag-hyp ag-hyp-accepted">
                  <div class="ag-hyp-head">
                    <span class="ag-hyp-name">Hint {index + 1}</span>
                    {C.pill(["conceptual", "direction", "structure", "implementation", "solution"][min(index, 4)], "accent")}
                  </div>
                  <div class="ag-hyp-idea">{C.esc(entry.hints[index])}</div>
                </div>
                """
            )

    if level < len(entry.hints):
        remaining = len(entry.hints) - level
        if st.button(
            f"Reveal hint {level + 1} of {len(entry.hints)}", type="primary"
        ):
            st.session_state.hint_level = level + 1
            st.rerun()
        C.render(
            f'<div style="font-size:.78rem;color:#9CA3AF;margin-top:.5rem">'
            f"{remaining} hint(s) remaining. The last one is effectively the solution.</div>"
        )
    else:
        C.banner("Every hint is revealed. Now go and write it from memory.", "good")
        if st.button("Reset hints"):
            st.session_state.hint_level = 0
            st.rerun()

    if entry.pitfalls:
        C.section("What people get wrong")
        for pitfall in entry.pitfalls:
            C.render(
                f'<div style="font-size:.83rem;color:#4B5563;line-height:1.6;'
                f'padding:.35rem 0 .35rem .9rem;border-left:2px solid #FDEDED;'
                f'margin-bottom:.3rem">{C.esc(pitfall)}</div>'
            )

    if entry.interview:
        C.section("Interview questions")
        for question in entry.interview:
            C.render(
                f'<div style="font-size:.845rem;color:#111827;padding:.3rem 0">'
                f'<span style="color:#9CA3AF">→</span> {C.esc(question)}</div>'
            )


def _workspace(entry: AlgorithmEntry) -> None:
    back, _ = st.columns([0.18, 0.82])
    with back:
        if st.button("←  All algorithms", use_container_width=True):
            st.session_state.learn_slug = None
            st.rerun()

    C.render(
        f"""
        <div style="margin-top:.6rem">
          <div style="display:flex;align-items:center;gap:.5rem;flex-wrap:wrap">
            {C.pill(CATEGORIES.get(entry.category, entry.category), "neutral")}
            {C.pill(entry.average, "accent")}
            {C.pill("stable", "positive") if entry.stable else ""}
            {C.pill("in place", "neutral") if entry.in_place else ""}
          </div>
          <h1 class="ag-title" style="margin-top:.5rem">{C.esc(entry.name)}</h1>
          <div class="ag-subtitle">{C.esc(entry.tagline)}</div>
        </div>
        <hr class="ag-rule"/>
        """
    )

    tabs = st.tabs(
        [
            "Visualize",
            "Overview",
            "Code",
            "Complexity",
            "Approaches",
            "Teacher",
            "Write it",
            "In practice",
            "Origins",
        ]
    )

    with tabs[0]:
        st.write("")
        _visualise(entry)

    with tabs[1]:
        st.write("")
        C.render(
            f'<div class="ag-panel"><div style="font-size:.885rem;line-height:1.75;'
            f'color:#111827;white-space:pre-line">{C.esc(entry.overview)}</div></div>'
        )
        C.section("How it works")
        for index, step in enumerate(entry.how_it_works):
            C.render(
                f"""
                <div style="display:flex;gap:.7rem;align-items:flex-start;padding:.35rem 0">
                  <div style="width:20px;height:20px;flex:0 0 20px;border-radius:50%;
                       background:#EBF3FE;color:#0070F3;display:grid;place-items:center;
                       font-size:10.5px;font-weight:640">{index + 1}</div>
                  <div style="font-size:.855rem;color:#4B5563;line-height:1.6">{C.esc(step)}</div>
                </div>
                """
            )
        if entry.related:
            C.section("Related")
            columns = st.columns(min(4, len(entry.related)))
            for column, slug in zip(columns, entry.related):
                other = get_algorithm(slug)
                if not other:
                    continue
                with column:
                    if st.button(other.name, key=f"rel_{entry.slug}_{slug}", use_container_width=True):
                        st.session_state.learn_slug = slug
                        st.session_state.hint_level = 0
                        st.rerun()

    with tabs[2]:
        st.write("")
        _code(entry)

    with tabs[3]:
        st.write("")
        left, right = st.columns([0.45, 0.55], gap="large")
        with left:
            C.section("Cost")
            C.render(
                C.table(
                    ["Case", "Cost"],
                    [(label, f'<span class="ag-mono">{C.esc(value)}</span>')
                     for label, value in entry.complexity_row],
                )
            )
        with right:
            C.section("Optimisations that matter")
            for item in entry.optimisations:
                C.render(
                    f'<div style="font-size:.835rem;color:#4B5563;line-height:1.6;'
                    f'padding:.3rem 0 .3rem .9rem;border-left:2px solid #E5E7EB;'
                    f'margin-bottom:.3rem">{C.esc(item)}</div>'
                )
        C.banner(
            "These are the published bounds. The Playground measures what your own "
            "implementation actually does, which is often not the same thing.",
            "info",
        )

    with tabs[4]:
        st.write("")
        if not entry.variants:
            C.empty_state("No variants recorded for this algorithm.")
        for variant in entry.variants:
            C.render(
                f"""
                <div class="ag-hyp">
                  <div class="ag-hyp-head">
                    <span class="ag-hyp-name">{C.esc(variant.name)}</span>
                    {C.pill("when: " + variant.when, "neutral")}
                  </div>
                  <div class="ag-hyp-meta">
                    <div>
                      <div class="ag-hyp-meta-label">Gains</div>
                      <div class="ag-hyp-meta-value">{C.esc(variant.pros)}</div>
                    </div>
                    <div>
                      <div class="ag-hyp-meta-label">Costs</div>
                      <div class="ag-hyp-meta-value">{C.esc(variant.cons)}</div>
                    </div>
                  </div>
                </div>
                """
            )

    with tabs[5]:
        st.write("")
        _teacher(entry)

    with tabs[6]:
        st.write("")
        _write_it_yourself(entry)

    with tabs[7]:
        st.write("")
        C.section("Where this is actually used")
        for use in entry.real_world:
            C.render(
                f'<div style="font-size:.855rem;color:#4B5563;line-height:1.62;'
                f'padding:.35rem 0 .35rem .9rem;border-left:2px solid #EBF3FE;'
                f'margin-bottom:.35rem">{C.esc(use)}</div>'
            )
    with tabs[8]:
        st.write("")
        C.render(
            f"""
            <div class="ag-panel">
              <div class="ag-hyp-meta-label">Attributed to</div>
              <div style="font-size:.95rem;font-weight:600;margin:.25rem 0 .8rem 0">
                {C.esc(entry.invented)}
              </div>
              <div style="font-size:.875rem;line-height:1.75;color:#4B5563">
                {C.esc(entry.history)}
              </div>
            </div>
            """
        )
        if entry.papers:
            C.section("Primary sources")
            for paper in entry.papers:
                C.render(C.reference_row({**paper, "kind": paper.get("kind", "paper")}))
        else:
            C.render(
                '<div style="font-size:.8rem;color:#9CA3AF;margin-top:.6rem">'
                "No primary source — this method predates formal attribution.</div>"
            )


# ---------------------------------------------------------------------------
# entry point
# ---------------------------------------------------------------------------


def render() -> None:
    st.session_state.setdefault("learn_slug", None)
    st.session_state.setdefault("hint_level", 0)

    slug = st.session_state.get("learn_slug")
    if slug:
        entry = get_algorithm(slug)
        if entry:
            _workspace(entry)
            return
    _browser()

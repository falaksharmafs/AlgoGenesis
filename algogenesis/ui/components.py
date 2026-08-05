"""Composable HTML components.

Streamlit's stock widgets are used only where they carry real interaction
(inputs, sliders, buttons). Everything the user *reads* is built here, so the
surface reads as one designed system rather than a stack of framework blocks.

All caller-supplied text passes through :func:`esc` — experiment titles and
model output land in this HTML and must never be able to break out of it.
"""

from __future__ import annotations

import html
import re
import time
from typing import Any, Iterable, Optional, Sequence

import streamlit as st

from ..events import AGENTS, STAGES

# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------


def esc(text: Any) -> str:
    return html.escape(str(text if text is not None else ""))


def render(markup: str) -> None:
    """Emit a component. Newlines are stripped so Streamlit keeps it as one block."""
    st.markdown(re.sub(r"\n\s*", "", markup), unsafe_allow_html=True)


def html_of(markup: str) -> str:
    return re.sub(r"\n\s*", "", markup)


def fmt_number(value: Any) -> str:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return str(value)
    if number != number:  # NaN
        return "—"
    if number >= 1000:
        return f"{number:,.0f}"
    if number == int(number):
        return str(int(number))
    return f"{number:,.2f}"


# ---------------------------------------------------------------------------
# chrome
# ---------------------------------------------------------------------------


def topbar(
    project: str,
    crumb: str = "",
    *,
    live: bool = False,
    status_text: str = "",
) -> None:
    """The sticky context bar: project, command hint, and the AI status dot."""
    status_class = "ag-status ag-status-live" if live else "ag-status"
    label = status_text or ("Agents working" if live else "Laboratory idle")
    render(
        f"""
        <div class="ag-topbar">
          <div class="ag-topbar-project">
            <span class="ag-topbar-name">{esc(project)}</span>
            {f'<span class="ag-topbar-crumb">/ {esc(crumb)}</span>' if crumb else ''}
          </div>
          <div class="ag-topbar-spacer"></div>
          <span class="ag-kbd">Search <kbd>Ctrl</kbd><kbd>K</kbd></span>
          <span class="{status_class}"><span class="ag-status-dot"></span>{esc(label)}</span>
        </div>
        """
    )


def brand() -> None:
    render(
        """
        <div class="ag-brand">
          <div class="ag-brand-mark">◈</div>
          <div>
            <div class="ag-brand-name">AlgoGenesis</div>
            <div class="ag-brand-sub">Research OS</div>
          </div>
        </div>
        """
    )


def nav_label(text: str) -> None:
    render(f'<div class="ag-navlabel">{esc(text)}</div>')


def page_header(title: str, subtitle: str = "", eyebrow: str = "") -> None:
    render(
        f"""
        <div>
          {f'<div class="ag-eyebrow">{esc(eyebrow)}</div>' if eyebrow else ''}
          <h1 class="ag-title">{esc(title)}</h1>
          {f'<div class="ag-subtitle">{esc(subtitle)}</div>' if subtitle else ''}
        </div>
        <hr class="ag-rule"/>
        """
    )


def section(label: str) -> None:
    render(f'<div class="ag-section">{esc(label)}</div>')


def banner(text: str, tone: str = "info", glyph: str = "") -> None:
    glyphs = {"info": "◈", "warn": "△", "good": "✓", "bad": "✕"}
    render(
        f"""
        <div class="ag-banner ag-banner-{tone}">
          <span>{esc(glyph or glyphs.get(tone, "◈"))}</span><span>{text}</span>
        </div>
        """
    )


def empty_state(title: str, text: str = "", glyph: str = "◌") -> None:
    render(
        f"""
        <div class="ag-empty">
          <div class="ag-empty-glyph">{esc(glyph)}</div>
          <div class="ag-empty-title">{esc(title)}</div>
          <div class="ag-empty-text">{esc(text)}</div>
        </div>
        """
    )


# ---------------------------------------------------------------------------
# primitives
# ---------------------------------------------------------------------------


def pill(text: str, tone: str = "neutral") -> str:
    return f'<span class="ag-pill ag-pill-{tone}">{esc(text)}</span>'


def stat_tile(label: str, value: Any, sub: str = "", tone: str = "") -> str:
    tone_class = f" ag-stat-{tone}" if tone else ""
    return html_of(
        f"""
        <div class="ag-stat{tone_class}">
          <div class="ag-stat-label">{esc(label)}</div>
          <div class="ag-stat-value">{esc(value)}</div>
          {f'<div class="ag-stat-sub">{esc(sub)}</div>' if sub else ''}
        </div>
        """
    )


def stat_row(tiles: Sequence[str]) -> None:
    columns = st.columns(len(tiles), gap="small")
    for column, tile in zip(columns, tiles):
        with column:
            render(tile)


def card(title: str, body: str, *, static: bool = False) -> str:
    return html_of(
        f"""
        <div class="ag-card{' ag-card-static' if static else ''}">
          <div class="ag-card-title">{esc(title)}</div>
          <div class="ag-card-body">{body}</div>
        </div>
        """
    )


def badge(glyph: str, title: str, sub: str = "", *, unlocked: bool = True) -> str:
    return html_of(
        f"""
        <div class="ag-badge{'' if unlocked else ' ag-badge-locked'}">
          <span class="ag-badge-glyph">{esc(glyph)}</span>
          <span>{esc(title)}{f'<span class="ag-badge-sub"> · {esc(sub)}</span>' if sub else ''}</span>
        </div>
        """
    )


def table(headers: Sequence[str], rows: Iterable[Sequence[str]], numeric: Sequence[int] = ()) -> str:
    head = "".join(
        f'<th class="{"ag-num" if i in numeric else ""}">{esc(h)}</th>'
        for i, h in enumerate(headers)
    )
    body = ""
    for row in rows:
        cells = "".join(
            f'<td class="{"ag-num" if i in numeric else ""}">{cell}</td>'
            for i, cell in enumerate(row)
        )
        body += f"<tr>{cells}</tr>"
    return html_of(f'<table class="ag-table"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>')


# ---------------------------------------------------------------------------
# agents
# ---------------------------------------------------------------------------


def agent_card(agent_key: str, status: str = "idle", telemetry: str = "") -> str:
    """One frosted card per AI scientist, with live telemetry inside it."""
    meta = AGENTS.get(agent_key, AGENTS["orchestrator"])
    state_class = {
        "active": " ag-agentcard-active",
        "done": " ag-agentcard-done",
        "idle": " ag-agent-idle",
    }.get(status, "")
    dot_class = {"active": "ag-dot-active", "done": "ag-dot-done"}.get(status, "ag-dot-idle")

    return html_of(
        f"""
        <div class="ag-agentcard{state_class}">
          <div class="ag-agentcard-head">
            <div class="ag-agent-glyph" style="background:{meta['colour']}">{meta['glyph']}</div>
            <div class="ag-agent-name">{esc(meta['name'].replace(' Agent',''))}</div>
            <span class="ag-dot {dot_class}"></span>
          </div>
          <div class="{'ag-agent-telemetry' if telemetry else 'ag-agent-role'}">
            {esc(telemetry) if telemetry else esc(meta['role'])}
          </div>
        </div>
        """
    )


def agent_grid(statuses: dict[str, str], telemetry: dict[str, str], per_row: int = 5) -> None:
    keys = [k for k in AGENTS if k != "orchestrator"]
    for start in range(0, len(keys), per_row):
        chunk = keys[start : start + per_row]
        columns = st.columns(per_row, gap="small")
        for column, key in zip(columns, chunk):
            with column:
                render(agent_card(key, statuses.get(key, "idle"), telemetry.get(key, "")))


# ---------------------------------------------------------------------------
# the workflow tree
# ---------------------------------------------------------------------------


def workflow_rail(
    done: Sequence[str],
    current: Optional[str] = None,
    timings: Optional[dict[str, float]] = None,
    flags: Sequence[str] = (),
) -> str:
    """Vertical node graph of the pipeline — the AI's logical steps."""
    timings = timings or {}
    done_set, flag_set = set(done), set(flags)
    items = ""

    for index, stage in enumerate(STAGES):
        sid = stage["id"]
        if sid in flag_set:
            row_class = "ag-rail-item ag-rail-flag"
            glyph = "!"
        elif sid == current:
            row_class = "ag-rail-item ag-rail-active"
            glyph = stage["icon"]
        elif sid in done_set:
            row_class = "ag-rail-item ag-rail-done"
            glyph = "✓"
        else:
            row_class = "ag-rail-item"
            glyph = str(index + 1)

        line = ""
        if index < len(STAGES) - 1:
            line_class = "ag-rail-line ag-rail-line-done" if sid in done_set else "ag-rail-line"
            line = f'<span class="{line_class}"></span>'

        elapsed = timings.get(sid)
        time_label = f'<span class="ag-rail-time">{elapsed:.1f}s</span>' if elapsed else ""

        items += (
            f'<div class="{row_class}">{line}'
            f'<span class="ag-rail-node">{glyph}</span>'
            f'<span class="ag-rail-label">{esc(stage["label"])}</span>'
            f"{time_label}</div>"
        )

    return html_of(f'<div class="ag-rail">{items}</div>')


# ---------------------------------------------------------------------------
# the live feed
# ---------------------------------------------------------------------------

_FEED_GLYPH = {
    "log": "·",
    "thought": "~",
    "artifact": "◆",
    "reference": "§",
    "kg_node": "+",
    "kg_edge": "→",
    "hypothesis": "✦",
    "critique": "⚖",
    "revision": "↻",
    "champion": "★",
    "proof_step": "⊢",
    "uncertainty": "?",
    "code": "⌘",
    "bench_start": "▲",
    "bench_point": "▲",
    "bench_error": "✕",
    "mutation": "❖",
    "mutation_result": "❖",
    "selection": "⇑",
    "verdict": "✓",
    "stage_start": "▸",
    "stage_end": "▪",
    "stored": "◫",
    "report": "★",
    "debate_loop": "↻",
    "call_start": "◌",
    "fallback": "△",
    "error": "✕",
    "done": "●",
}

_FEED_TONE = {
    "hypothesis": "ag-feed-strong",
    "champion": "ag-feed-strong",
    "critique": "ag-feed-bad",
    "bench_error": "ag-feed-bad",
    "error": "ag-feed-bad",
    "verdict": "ag-feed-good",
    "selection": "ag-feed-good",
    "report": "ag-feed-good",
    "stored": "ag-feed-good",
    "fallback": "ag-feed-warn",
    "stage_start": "ag-feed-strong",
}


def feed_row(event: Any, *, origin: float = 0.0) -> str:
    """One line of live telemetry.

    Accepts both live :class:`Event` objects off the bus and plain dict rows
    replayed out of the archive.
    """
    if isinstance(event, dict):
        get = event.get
    else:
        get = lambda key, default=None: getattr(event, key, default)  # noqa: E731

    kind = get("kind", "log") or "log"
    agent = get("agent", "orchestrator") or "orchestrator"
    title = get("title", "") or ""
    detail = get("detail", "") or ""
    ts = get("ts", 0.0) or time.time()

    meta = AGENTS.get(agent, AGENTS["orchestrator"])
    tone = _FEED_TONE.get(kind, "")
    thought = " ag-feed-thought" if kind == "thought" else ""
    glyph = _FEED_GLYPH.get(kind, "·")

    text = f"<strong>{esc(title)}</strong> {esc(detail)}" if title else esc(detail)
    stamp = f"{max(0.0, ts - origin):5.1f}s" if origin else ""

    return html_of(
        f"""
        <div class="ag-feed-row {tone}{thought}">
          <span class="ag-feed-glyph" style="color:{meta['colour']}">{glyph}</span>
          <span class="ag-feed-agent" style="color:{meta['colour']}">{esc(meta['name'].replace(' Agent',''))}</span>
          <span class="ag-feed-text">{text}</span>
          {f'<span class="ag-feed-time">{stamp}</span>' if stamp else ''}
        </div>
        """
    )


def feed(events: Sequence[Any], *, origin: float = 0.0, limit: int = 260) -> str:
    rows = "".join(feed_row(e, origin=origin) for e in list(events)[-limit:])
    return html_of(f'<div class="ag-feed">{rows}</div>')


# ---------------------------------------------------------------------------
# hypotheses
# ---------------------------------------------------------------------------

_STATUS_TONE = {
    "champion": ("champion", "accent", "Champion"),
    "accepted": ("accepted", "positive", "Accepted"),
    "revised": ("accepted", "positive", "Revised"),
    "rejected": ("rejected", "danger", "Rejected"),
    "needs_revision": ("", "warning", "Needs revision"),
    "proposed": ("", "neutral", "Proposed"),
    "mutant": ("", "accent", "Mutation"),
    "superseded": ("", "neutral", "Superseded"),
}


def hypothesis_card(hyp: dict[str, Any], *, compact: bool = False) -> str:
    status = hyp.get("status", "proposed")
    style, tone, label = _STATUS_TONE.get(status, ("", "neutral", status))
    confidence = float(hyp.get("confidence", 0) or 0)

    pills = pill(label, tone)
    if hyp.get("revision"):
        pills += " " + pill(f"rev {hyp['revision']}", "neutral")
    if hyp.get("generation"):
        pills += " " + pill(f"gen {hyp['generation']}", "neutral")
    bench = hyp.get("benchmark") or {}
    if bench.get("mean_speedup"):
        pills += " " + pill(f"{bench['mean_speedup']:.2f}× ", "positive")

    meta_html = ""
    if not compact:
        entries = [
            ("Expected gain", hyp.get("expected_improvement", "")),
            ("Known weakness", hyp.get("possible_weakness", "")),
            ("Built from", ", ".join(hyp.get("ingredients", [])[:4])),
        ]
        if hyp.get("mutation"):
            entries.insert(0, ("Mutation", hyp["mutation"]))
        meta_html = '<div class="ag-hyp-meta">' + "".join(
            f'<div><div class="ag-hyp-meta-label">{esc(k)}</div>'
            f'<div class="ag-hyp-meta-value">{esc(v)}</div></div>'
            for k, v in entries
            if v
        ) + "</div>"

    return html_of(
        f"""
        <div class="ag-hyp {'ag-hyp-' + style if style else ''}">
          <div class="ag-hyp-head">
            <span class="ag-hyp-name">{esc(hyp.get('name',''))}</span>{pills}
          </div>
          <div class="ag-hyp-idea">{esc(hyp.get('idea',''))}</div>
          {meta_html}
          <div class="ag-meter"><div class="ag-meter-fill" style="width:{confidence*100:.0f}%"></div></div>
        </div>
        """
    )


def critique_card(critique: dict[str, Any]) -> str:
    severity = critique.get("severity", "moderate")
    tone = {"fatal": "danger", "severe": "danger", "moderate": "warning", "minor": "neutral"}.get(
        severity, "neutral"
    )
    verdict = critique.get("verdict", "revise")
    verdict_tone = {"reject": "danger", "accept": "positive", "revise": "warning"}.get(
        verdict, "neutral"
    )

    body = f'<div class="ag-hyp-idea">{esc(critique.get("finding",""))}</div>'
    if critique.get("counterexample"):
        body += (
            '<div class="ag-hyp-meta"><div><div class="ag-hyp-meta-label">Counterexample</div>'
            f'<div class="ag-hyp-meta-value">{esc(critique["counterexample"])}</div></div></div>'
        )
    if critique.get("suggested_fix"):
        body += (
            '<div class="ag-hyp-meta"><div><div class="ag-hyp-meta-label">Suggested fix</div>'
            f'<div class="ag-hyp-meta-value">{esc(critique["suggested_fix"])}</div></div></div>'
        )

    return html_of(
        f"""
        <div class="ag-hyp {'ag-hyp-rejected' if verdict == 'reject' else ''}">
          <div class="ag-hyp-head">
            <span class="ag-hyp-name">{esc(critique.get('hypothesis_name','Proposal'))}</span>
            {pill(severity, tone)} {pill(verdict, verdict_tone)}
            {pill(critique.get('category','') , 'neutral') if critique.get('category') else ''}
          </div>
          {body}
        </div>
        """
    )


def reference_row(ref: dict[str, Any]) -> str:
    meta = " · ".join(
        part for part in [ref.get("authors", ""), ref.get("year", ""), ref.get("venue", "")] if part
    )
    return html_of(
        f"""
        <div class="ag-ref">
          <div class="ag-ref-title">{esc(ref.get('title',''))}</div>
          <div class="ag-ref-meta">{esc(meta)} {pill(ref.get('kind','paper'), 'neutral')}</div>
          {f'<div class="ag-ref-note">{esc(ref.get("note",""))}</div>' if ref.get('note') else ''}
        </div>
        """
    )


# ---------------------------------------------------------------------------
# code
# ---------------------------------------------------------------------------

_KEYWORDS = {
    "def", "return", "if", "elif", "else", "for", "while", "in", "not", "and",
    "or", "import", "from", "as", "class", "with", "try", "except", "finally",
    "raise", "yield", "lambda", "pass", "break", "continue", "is", "None",
    "True", "False", "global", "nonlocal", "assert", "del", "await", "async",
    "let", "mut", "fn", "pub", "const", "auto", "int", "long", "void", "public",
    "static", "final", "new", "struct", "template", "using", "namespace",
}

_TOKEN_RE = re.compile(
    r"(?P<com>#.*$|//.*$)"
    r"|(?P<str>\"\"\".*?\"\"\"|'''.*?'''|\"[^\"\n]*\"|'[^'\n]*')"
    r"|(?P<num>\b\d+\.?\d*\b)"
    r"|(?P<word>[A-Za-z_][A-Za-z_0-9]*)"
)


def _highlight(line: str) -> str:
    """Muted syntax highlighting — clarifies logic without visual screaming."""
    out, last = [], 0
    for match in _TOKEN_RE.finditer(line):
        out.append(esc(line[last : match.start()]))
        text = match.group()
        if match.lastgroup == "com":
            out.append(f'<span class="ag-tok-com">{esc(text)}</span>')
        elif match.lastgroup == "str":
            out.append(f'<span class="ag-tok-str">{esc(text)}</span>')
        elif match.lastgroup == "num":
            out.append(f'<span class="ag-tok-num">{esc(text)}</span>')
        elif text in _KEYWORDS:
            out.append(f'<span class="ag-tok-kw">{esc(text)}</span>')
        else:
            out.append(esc(text))
        last = match.end()
    out.append(esc(line[last:]))
    return "".join(out)


def code_pane(code: str, *, title: str = "", subtitle: str = "", max_lines: int = 400) -> str:
    lines = (code or "").strip("\n").split("\n")[:max_lines]
    body = "".join(
        f'<span class="ag-codeline" style="animation-delay:{min(i * 0.012, 0.6):.3f}s">'
        f'<span class="ag-cl-num">{i + 1}</span>{_highlight(line)}</span>'
        for i, line in enumerate(lines)
    )
    head = ""
    if title:
        sub_html = (
            f'<span style="margin-left:auto;font-weight:500;color:#9CA3AF">{esc(subtitle)}</span>'
            if subtitle
            else ""
        )
        head = (
            f'<div class="ag-codepane-head"><span>{esc(title)}</span>{sub_html}</div>'
        )
    return html_of(f'<div class="ag-codepane">{head}<div class="ag-codepane-body">{body}</div></div>')


def diff_pane(old: str, new: str, *, old_label: str = "Before", new_label: str = "After") -> str:
    """Two-pane diff — the Critic's finding on the left, the patch on the right."""
    import difflib

    old_lines = (old or "").strip("\n").split("\n")
    new_lines = (new or "").strip("\n").split("\n")
    matcher = difflib.SequenceMatcher(None, old_lines, new_lines)

    left, right = [], []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            for offset, line in enumerate(old_lines[i1:i2]):
                left.append((i1 + offset + 1, line, ""))
            for offset, line in enumerate(new_lines[j1:j2]):
                right.append((j1 + offset + 1, line, ""))
        else:
            for offset, line in enumerate(old_lines[i1:i2]):
                left.append((i1 + offset + 1, line, "ag-diff-del"))
            for offset, line in enumerate(new_lines[j1:j2]):
                right.append((j1 + offset + 1, line, "ag-diff-add"))

    def build(rows: list[tuple[int, str, str]]) -> str:
        return "".join(
            f'<span class="ag-diff-line {cls}"><span class="ag-diff-num">{n}</span>{_highlight(line)}</span>'
            for n, line, cls in rows
        )

    return html_of(
        f"""
        <div class="ag-diff">
          <div class="ag-diff-pane">
            <div class="ag-diff-head ag-diff-head-old">▾ {esc(old_label)}</div>
            <div class="ag-diff-body">{build(left)}</div>
          </div>
          <div class="ag-diff-pane">
            <div class="ag-diff-head ag-diff-head-new">▴ {esc(new_label)}</div>
            <div class="ag-diff-body">{build(right)}</div>
          </div>
        </div>
        """
    )

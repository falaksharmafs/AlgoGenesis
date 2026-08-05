"""Charts.

Never a plain table where a curve would teach more. Every figure uses the
shared layout so the whole surface reads as one system, and the mode bar is
stripped everywhere per the design spec.
"""

from __future__ import annotations

import math
from typing import Any, Optional, Sequence

import plotly.graph_objects as go

from .theme import TOKENS, plotly_layout


def _spline(x: Sequence[Any], y: Sequence[Any], name: str, colour: str, *, dash: str = "solid",
            fill: bool = False) -> go.Scatter:
    return go.Scatter(
        x=list(x),
        y=list(y),
        name=name,
        mode="lines+markers",
        line={"color": colour, "width": 2.4, "shape": "spline", "smoothing": 0.9, "dash": dash},
        marker={"size": 7, "color": "#FFFFFF", "line": {"color": colour, "width": 2}},
        fill="tozeroy" if fill else None,
        fillcolor="rgba(0,112,243,0.06)" if fill else None,
        hovertemplate="n = %{x:,}<br>%{y:.3f} ms<extra>" + name + "</extra>",
    )


# ---------------------------------------------------------------------------
# Benchmark arena
# ---------------------------------------------------------------------------


def runtime_chart(
    points: Sequence[dict[str, Any]],
    *,
    label: str = "Candidate",
    baseline_name: str = "Baseline",
    show_baseline: bool = True,
    log_scale: bool = False,
    height: int = 340,
) -> go.Figure:
    """Runtime against input size — the arena's hero chart."""
    sizes = [p["size"] for p in points]
    candidate = [p["candidate_ms"] for p in points]

    figure = go.Figure()
    if show_baseline and any(p.get("baseline_ms") for p in points):
        figure.add_trace(
            _spline(
                sizes,
                [p.get("baseline_ms") for p in points],
                baseline_name,
                TOKENS["ink_faint"],
                dash="dot",
            )
        )
    figure.add_trace(_spline(sizes, candidate, label, TOKENS["accent"], fill=True))

    layout = plotly_layout(height)
    layout["xaxis"].update(title="input size (n)", type="log" if log_scale else "linear")
    layout["yaxis"].update(title="runtime (ms)", type="log" if log_scale else "linear")
    figure.update_layout(**layout)
    return figure


def speedup_chart(points: Sequence[dict[str, Any]], *, height: int = 260) -> go.Figure:
    """How the advantage moves with scale — flat means constant factor."""
    usable = [p for p in points if p.get("speedup")]
    figure = go.Figure()
    if not usable:
        return figure

    sizes = [p["size"] for p in usable]
    speedups = [p["speedup"] for p in usable]

    figure.add_trace(
        go.Bar(
            x=[str(s) for s in sizes],
            y=speedups,
            marker={
                "color": [
                    TOKENS["positive"] if s >= 1 else TOKENS["danger"] for s in speedups
                ],
                "line": {"width": 0},
            },
            width=0.52,
            hovertemplate="n = %{x}<br>%{y:.2f}× faster<extra></extra>",
        )
    )
    figure.add_hline(
        y=1.0,
        line={"color": TOKENS["ink_faint"], "width": 1, "dash": "dot"},
        annotation_text="parity with baseline",
        annotation_font={"size": 10, "color": TOKENS["ink_faint"]},
        annotation_position="top left",
    )

    layout = plotly_layout(height)
    layout["xaxis"].update(title="input size (n)", type="category")
    layout["yaxis"].update(title="speedup (×)")
    figure.update_layout(**layout)
    return figure


def race_chart(entries: Sequence[dict[str, Any]], *, height: int = 300) -> go.Figure:
    """An algorithm race: who finished the largest instance first."""
    ordered = sorted(entries, key=lambda e: e.get("ms", math.inf))
    names = [e["name"] for e in ordered][::-1]
    times = [e.get("ms", 0) for e in ordered][::-1]
    colours = [
        TOKENS["accent"] if i == len(names) - 1 else TOKENS["ink_faint"]
        for i in range(len(names))
    ]

    figure = go.Figure(
        go.Bar(
            x=times,
            y=names,
            orientation="h",
            marker={"color": colours, "line": {"width": 0}},
            hovertemplate="%{y}<br>%{x:.2f} ms<extra></extra>",
            text=[f"{t:.2f} ms" for t in times],
            textposition="outside",
            textfont={"size": 11, "color": TOKENS["ink_soft"]},
        )
    )
    layout = plotly_layout(height)
    layout["xaxis"].update(title="runtime at largest instance (ms)")
    layout["margin"]["l"] = 220
    figure.update_layout(**layout)
    return figure


def memory_chart(points: Sequence[dict[str, Any]], *, height: int = 260) -> go.Figure:
    sizes = [p["size"] for p in points]
    peaks = [p.get("peak_kb", 0) for p in points]

    figure = go.Figure(
        go.Scatter(
            x=sizes,
            y=peaks,
            mode="lines+markers",
            line={"color": "#8B5CF6", "width": 2.4, "shape": "spline", "smoothing": 0.9},
            marker={"size": 7, "color": "#FFFFFF", "line": {"color": "#8B5CF6", "width": 2}},
            fill="tozeroy",
            fillcolor="rgba(139,92,246,0.07)",
            hovertemplate="n = %{x:,}<br>%{y:,.0f} KB peak<extra></extra>",
        )
    )
    layout = plotly_layout(height)
    layout["xaxis"].update(title="input size (n)")
    layout["yaxis"].update(title="peak traced memory (KB)")
    figure.update_layout(**layout)
    return figure


# ---------------------------------------------------------------------------
# Complexity visualiser — teach the curve, not the notation
# ---------------------------------------------------------------------------

COMPLEXITY_FUNCTIONS: dict[str, Any] = {
    "O(1)": lambda n: [1.0 for _ in n],
    "O(log n)": lambda n: [math.log2(max(2, v)) for v in n],
    "O(n)": lambda n: [float(v) for v in n],
    "O(n log n)": lambda n: [v * math.log2(max(2, v)) for v in n],
    "O(n^1.5)": lambda n: [v**1.5 for v in n],
    "O(n²)": lambda n: [float(v) * v for v in n],
    "O(2^n)": lambda n: [2.0 ** min(v, 30) for v in n],
}


def complexity_chart(
    selected: Sequence[str],
    n_max: int = 1000,
    *,
    highlight: Optional[str] = None,
    height: int = 340,
    log_scale: bool = False,
) -> go.Figure:
    """Drag the slider, watch the curve steepen. Notation is not the lesson."""
    steps = 90
    sizes = [max(1, int(n_max * (i / steps))) for i in range(1, steps + 1)]

    figure = go.Figure()
    palette = [TOKENS["accent"], "#8B5CF6", TOKENS["positive"], TOKENS["warning"], "#06B6D4", "#EC4899"]

    for index, name in enumerate(selected):
        fn = COMPLEXITY_FUNCTIONS.get(name)
        if fn is None:
            continue
        is_focus = name == highlight
        colour = TOKENS["accent"] if is_focus else palette[index % len(palette)]
        figure.add_trace(
            go.Scatter(
                x=sizes,
                y=fn(sizes),
                name=name,
                mode="lines",
                line={
                    "color": colour,
                    "width": 3 if is_focus else 1.8,
                    "shape": "spline",
                    "smoothing": 1.0,
                },
                opacity=1.0 if is_focus or not highlight else 0.32,
                hovertemplate="n = %{x:,}<br>%{y:,.0f} operations<extra>" + name + "</extra>",
            )
        )

    layout = plotly_layout(height)
    layout["xaxis"].update(title="input size (n)")
    layout["yaxis"].update(
        title="relative operations", type="log" if log_scale else "linear"
    )
    figure.update_layout(**layout)
    return figure


# ---------------------------------------------------------------------------
# Evolution tree
# ---------------------------------------------------------------------------


def evolution_tree(records: Sequence[dict[str, Any]], *, height: int = 420) -> go.Figure:
    """Git history crossed with biological descent."""
    figure = go.Figure()
    if not records:
        return figure

    by_generation: dict[int, list[dict[str, Any]]] = {}
    for record in records:
        by_generation.setdefault(int(record.get("generation", 0) or 0), []).append(record)

    positions: dict[str, tuple[float, float]] = {}
    for generation, group in sorted(by_generation.items()):
        span = len(group)
        for index, record in enumerate(group):
            y = (index - (span - 1) / 2) * 1.0
            positions[record["id"]] = (float(generation), y)

    # edges first, so nodes sit on top
    for record in records:
        parent = record.get("parent_id")
        if parent and parent in positions and record["id"] in positions:
            x0, y0 = positions[parent]
            x1, y1 = positions[record["id"]]
            improved = (record.get("fitness") or 0) > 0
            figure.add_trace(
                go.Scatter(
                    x=[x0, (x0 + x1) / 2, x1],
                    y=[y0, y1, y1],
                    mode="lines",
                    line={
                        "color": TOKENS["border_strong"] if improved else "#F0D5D5",
                        "width": 1.6,
                        "shape": "spline",
                        "smoothing": 1.0,
                    },
                    hoverinfo="skip",
                    showlegend=False,
                )
            )

    xs, ys, texts, colours, sizes, labels = [], [], [], [], [], []
    for record in records:
        if record["id"] not in positions:
            continue
        x, y = positions[record["id"]]
        fitness = float(record.get("fitness") or 0)
        correct = bool(record.get("correct", True))
        xs.append(x)
        ys.append(y)
        labels.append(record.get("name", ""))
        colours.append(
            TOKENS["accent"]
            if record.get("status") == "champion"
            else (TOKENS["positive"] if correct and fitness > 0 else TOKENS["danger"])
        )
        sizes.append(16 + min(20, fitness * 0.55))
        texts.append(
            f"<b>{record.get('name','')}</b><br>"
            f"generation {int(record.get('generation', 0) or 0)}<br>"
            f"fitness {fitness:.3f}<br>"
            + (f"{record.get('mutation','')}<br>" if record.get("mutation") else "")
            + ("verified correct" if correct else "failed verification")
        )

    figure.add_trace(
        go.Scatter(
            x=xs,
            y=ys,
            mode="markers+text",
            marker={
                "size": sizes,
                "color": "#FFFFFF",
                "line": {"color": colours, "width": 2.4},
            },
            text=labels,
            textposition="middle right",
            textfont={"size": 10.5, "color": TOKENS["ink_soft"]},
            hovertext=texts,
            hoverinfo="text",
            showlegend=False,
        )
    )

    layout = plotly_layout(height)
    layout["xaxis"].update(
        title="generation",
        tickmode="linear",
        dtick=1,
        range=[-0.5, max(by_generation) + 1.6],
    )
    layout["yaxis"].update(title="", showticklabels=False)
    layout["margin"]["l"] = 24
    figure.update_layout(**layout)
    return figure


# ---------------------------------------------------------------------------
# Knowledge growth
# ---------------------------------------------------------------------------


def submission_chart(
    mine: Sequence[dict[str, Any]],
    optimal: Sequence[dict[str, Any]] = (),
    *,
    show_brute: bool = True,
    log_scale: bool = False,
    height: int = 360,
) -> go.Figure:
    """Your solution against the known optimal and the brute force."""
    figure = go.Figure()

    if show_brute and any(p.get("baseline_ms") for p in mine):
        figure.add_trace(
            _spline(
                [p["size"] for p in mine if p.get("baseline_ms")],
                [p["baseline_ms"] for p in mine if p.get("baseline_ms")],
                "Brute force",
                TOKENS["ink_faint"],
                dash="dot",
            )
        )
    if optimal:
        figure.add_trace(
            _spline(
                [p["size"] for p in optimal],
                [p["candidate_ms"] for p in optimal],
                "Known optimal",
                TOKENS["positive"],
                dash="dash",
            )
        )
    figure.add_trace(
        _spline(
            [p["size"] for p in mine],
            [p["candidate_ms"] for p in mine],
            "Your solution",
            TOKENS["accent"],
            fill=True,
        )
    )

    layout = plotly_layout(height)
    layout["xaxis"].update(title="input size (n)", type="log" if log_scale else "linear")
    layout["yaxis"].update(title="runtime (ms)", type="log" if log_scale else "linear")
    figure.update_layout(**layout)
    return figure


def fit_chart(
    points: Sequence[dict[str, Any]],
    fit: Any,
    *,
    height: int = 320,
) -> go.Figure:
    """Measured timings with the fitted growth curve drawn through them."""
    import math

    figure = go.Figure()
    usable = sorted((p["size"], p["candidate_ms"]) for p in points if p.get("candidate_ms"))
    if not usable:
        return figure

    sizes = [n for n, _ in usable]
    times = [t for _, t in usable]

    figure.add_trace(
        go.Scatter(
            x=sizes,
            y=times,
            mode="markers",
            name="measured",
            marker={"size": 9, "color": "#FFFFFF", "line": {"color": TOKENS["accent"], "width": 2}},
            hovertemplate="n = %{x:,}<br>%{y:.2f} ms<extra>measured</extra>",
        )
    )

    # Draw the fitted power law t = k·n^p through the measurements.
    exponent = getattr(fit, "exponent", 0.0) or 0.0
    if exponent:
        scale = times[-1] / (sizes[-1] ** exponent) if sizes[-1] else 0
        smooth = [sizes[0] + (sizes[-1] - sizes[0]) * i / 60 for i in range(61)]
        figure.add_trace(
            go.Scatter(
                x=smooth,
                y=[scale * (n**exponent) for n in smooth],
                mode="lines",
                name=f"fitted {getattr(fit, 'label', '')}",
                line={"color": TOKENS["accent"], "width": 2, "dash": "dash"},
                hoverinfo="skip",
            )
        )

    layout = plotly_layout(height)
    layout["xaxis"].update(title="input size (n)")
    layout["yaxis"].update(title="runtime (ms)")
    figure.update_layout(**layout)
    return figure


def growth_chart(series: Sequence[dict[str, Any]], *, height: int = 200) -> go.Figure:
    figure = go.Figure()
    if not series:
        return figure

    figure.add_trace(
        go.Scatter(
            x=list(range(1, len(series) + 1)),
            y=[point["algorithms"] for point in series],
            mode="lines",
            line={"color": TOKENS["accent"], "width": 2.2, "shape": "spline", "smoothing": 0.9},
            fill="tozeroy",
            fillcolor="rgba(0,112,243,0.07)",
            hovertemplate="%{y} algorithms recorded<extra></extra>",
        )
    )
    layout = plotly_layout(height)
    layout["xaxis"].update(title="", showticklabels=False)
    layout["yaxis"].update(title="algorithms")
    layout["margin"] = {"l": 44, "r": 12, "t": 10, "b": 16}
    figure.update_layout(**layout)
    return figure

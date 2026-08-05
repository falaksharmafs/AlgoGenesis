"""Settings — model routing, laboratory parameters, and what is actually live."""

from __future__ import annotations

import streamlit as st

from ...config import DEFAULT_ROUTING, PROVIDERS, LabSettings, available_providers
from ...events import AGENTS
from .. import components as C


def render(settings: LabSettings) -> LabSettings:
    C.page_header(
        "Settings",
        "Every agent can be routed to a different model. The workflow does not change "
        "when the models do.",
        eyebrow="Laboratory configuration",
    )

    live = available_providers()

    C.section("Providers")
    rows = []
    for key, meta in PROVIDERS.items():
        is_live = key in live
        rows.append(
            (
                C.esc(meta["label"]),
                f'<span class="ag-mono">{C.esc(meta["model"])}</span>',
                C.esc(meta["skill"]),
                C.pill("available", "positive")
                if is_live
                else C.pill(f"set {meta['env']}", "neutral"),
            )
        )
    C.render(C.table(["Provider", "Default model", "Specialisation", "Status"], rows))

    if len(live) == 1:
        C.banner(
            "No model API keys are set, so the laboratory runs in <strong>Simulation "
            "mode</strong>: the reasoning comes from a curated offline corpus with real "
            "citations, and the benchmarks are genuinely executed. Set "
            "<code>ANTHROPIC_API_KEY</code>, <code>OPENAI_API_KEY</code>, "
            "<code>GOOGLE_API_KEY</code> or <code>DEEPSEEK_API_KEY</code> in your "
            "environment or a <code>.env</code> file, then restart, to have live models "
            "reason from scratch.",
            "info",
        )

    st.write("")
    left, right = st.columns([0.52, 0.48], gap="large")

    with left:
        C.section("Agent routing")
        routing = dict(settings.routing)
        for agent_key in DEFAULT_ROUTING:
            meta = AGENTS.get(agent_key, AGENTS["orchestrator"])
            options = [p for p in PROVIDERS if p in live] or ["simulated"]
            current = settings.provider_for(agent_key)
            chosen = st.selectbox(
                meta["name"],
                options,
                index=options.index(current) if current in options else 0,
                key=f"route_{agent_key}",
                format_func=lambda key: PROVIDERS[key]["label"],
            )
            routing[agent_key] = [chosen, *DEFAULT_ROUTING[agent_key]]
        settings.routing = routing

    with right:
        C.section("Laboratory parameters")
        settings.force_simulation = st.toggle(
            "Force Simulation mode",
            value=settings.force_simulation,
            help="Ignore live providers entirely. Deterministic, free, and instant.",
        )
        settings.hypotheses_per_round = st.slider(
            "Hypotheses per round", 1, 6, settings.hypotheses_per_round
        )
        settings.max_debate_rounds = st.slider(
            "Maximum debate rounds", 1, 6, settings.max_debate_rounds
        )
        settings.mutations_per_generation = st.slider(
            "Mutations per generation", 1, 6, settings.mutations_per_generation
        )
        settings.generations = st.slider("Generations", 0, 5, settings.generations)
        settings.benchmark_timeout_s = float(
            st.slider("Benchmark timeout (seconds)", 5, 120, int(settings.benchmark_timeout_s))
        )
        settings.temperature = st.slider(
            "Model temperature", 0.0, 1.5, settings.temperature, 0.05
        )

        C.section("Execution safety")
        C.banner(
            "Generated code runs in a separate Python interpreter with a hard wall-clock "
            "timeout, so a runaway loop costs one subprocess rather than the session. It "
            "is not a security sandbox — with a live model routed to the Implementation "
            "Agent you are executing model-authored code on your machine.",
            "warn",
        )

    return settings

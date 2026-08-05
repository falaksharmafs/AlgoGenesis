"""AlgoGenesis — an autonomous AI research laboratory for algorithm discovery.

    streamlit run app.py

The application frame is static: the sidebar and context bar never move, and
each workspace region owns its own overflow. Nothing here looks like the
framework underneath it, which is deliberate.
"""

from __future__ import annotations

import streamlit as st

st.set_page_config(
    page_title="AlgoGenesis",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="expanded",
)

from algogenesis.config import LabSettings, has_live_provider  # noqa: E402
from algogenesis.memory.store import Store  # noqa: E402
from algogenesis.ui import components as C  # noqa: E402
from algogenesis.ui import theme  # noqa: E402
from algogenesis.ui.pages import (  # noqa: E402
    archive,
    arena,
    evolution,
    knowledge,
    lab,
    learn,
    mission_control,
    practice,
    settings as settings_page,
)

#: Three modes, per the expanded vision. Learn is where you understand an
#: algorithm, Research is where the laboratory invents one, Playground is where
#: you bring your own code and have it measured.
NAV = [
    ("mission", "◈", "Mission Control", "Overview", "#0070F3"),
    ("learn", "◉", "Learn", "Learn", "#0E7C5A"),
    ("lab", "✦", "Research", "Research", "#0070F3"),
    ("knowledge", "◎", "Knowledge Graph", "Research", "#0070F3"),
    ("evolution", "❖", "Evolution", "Research", "#0070F3"),
    ("practice", "⌘", "Playground", "Playground", "#7C3AED"),
    ("arena", "▲", "Benchmark Arena", "Playground", "#7C3AED"),
    ("archive", "◫", "Archive", "Playground", "#7C3AED"),
    ("settings", "⚙", "Settings", "System", "#6B7280"),
]

#: What each mode is for, shown under its heading in the sidebar.
MODE_BLURB = {
    "Learn": "Understand it",
    "Research": "Discover it",
    "Playground": "Build with it",
}


def _init_state() -> None:
    defaults = {
        "page": "mission",
        "settings": LabSettings(),
        "draft_problem": "",
        "pending_problem": None,
        "last_result": None,
        "last_error": None,
        "active_run": None,
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


def _sidebar() -> None:
    with st.sidebar:
        C.brand()

        current_group = ""
        for key, glyph, label, group, colour in NAV:
            if group != current_group:
                blurb = MODE_BLURB.get(group, "")
                C.render(
                    f'<div class="ag-navlabel" style="display:flex;align-items:center;gap:.4rem">'
                    f'<span style="width:6px;height:6px;border-radius:50%;background:{colour}"></span>'
                    f"{C.esc(group)}"
                    + (
                        f'<span style="margin-left:auto;text-transform:none;letter-spacing:0;'
                        f'font-weight:500;color:#C2C7CE">{C.esc(blurb)}</span>'
                        if blurb
                        else ""
                    )
                    + "</div>"
                )
                current_group = group
            active = st.session_state.page == key
            if st.button(
                f"{glyph}   {label}",
                key=f"nav_{key}",
                use_container_width=True,
                type="primary" if active else "secondary",
            ):
                st.session_state.page = key
                st.rerun()

        st.write("")
        stats = Store().stats()
        mode = "Live models" if has_live_provider() else "Simulation"
        if st.session_state.settings.force_simulation:
            mode = "Simulation (forced)"

        C.render(
            f"""
            <div style="border-top:1px solid #E5E7EB;padding-top:.85rem;margin-top:.4rem">
              <div class="ag-navlabel" style="padding-left:.45rem">Laboratory</div>
              <div style="padding:.1rem .45rem;font-size:.735rem;color:#9CA3AF;line-height:1.75">
                <div>{stats['experiments']} experiments</div>
                <div>{stats['algorithms']} algorithms bred</div>
                <div>{stats['concepts']} concepts mapped</div>
                <div style="margin-top:.4rem">{C.pill(mode, 'accent')}</div>
              </div>
            </div>
            """
        )


def main() -> None:
    theme.inject()
    _init_state()
    _sidebar()

    page = st.session_state.page
    store = Store()
    labels = {key: label for key, _, label, _, _ in NAV}
    running = bool(st.session_state.get("pending_problem"))

    C.topbar(
        "AlgoGenesis",
        labels.get(page, ""),
        live=running,
        status_text="Agents working" if running else "",
    )

    if page == "mission":
        mission_control.render(store)
    elif page == "learn":
        learn.render()
    elif page == "lab":
        lab.render(st.session_state.settings)
    elif page == "practice":
        practice.render(st.session_state.settings)
    elif page == "knowledge":
        knowledge.render(store)
    elif page == "evolution":
        evolution.render(store)
    elif page == "arena":
        arena.render(store)
    elif page == "archive":
        archive.render(store)
    elif page == "settings":
        st.session_state.settings = settings_page.render(st.session_state.settings)


if __name__ == "__main__":
    main()

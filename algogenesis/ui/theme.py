"""The AlgoGenesis design system.

Strict light mode. Whitespace is structural. Colour denotes state, action or
agent focus — never decoration. Everything rests flat with a 1px border and
lifts on hover with a diffused, wide shadow; nothing bounces, nothing snaps.

Token source of truth: the UI/UX architecture spec.
  Surface primary   #FFFFFF
  Surface secondary #F9FBFC
  Text primary      #111827
  Accent blue       #0070F3
  Glass border      #E5E7EB
  Radii             16px panels · 12px cards · 8px buttons
"""

from __future__ import annotations

import streamlit as st

TOKENS = {
    "surface": "#FFFFFF",
    "surface_2": "#F9FBFC",
    "surface_3": "#F3F5F7",
    "border": "#E5E7EB",
    "border_strong": "#D6DAE0",
    "ink": "#111827",
    "ink_soft": "#4B5563",
    "ink_faint": "#9CA3AF",
    "accent": "#0070F3",
    "accent_soft": "#EBF3FE",
    "accent_ring": "rgba(0,112,243,.30)",
    "positive": "#0E7C5A",
    "positive_soft": "#E6F5EF",
    "warning": "#B45309",
    "warning_soft": "#FDF4E7",
    "danger": "#C62F2F",
    "danger_soft": "#FDEDED",
    "r_panel": "16px",
    "r_card": "12px",
    "r_button": "8px",
}

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;450;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

:root {
  --ag-surface: #FFFFFF;
  --ag-surface-2: #F9FBFC;
  --ag-surface-3: #F3F5F7;
  --ag-border: #E5E7EB;
  --ag-border-strong: #D6DAE0;
  --ag-ink: #111827;
  --ag-ink-soft: #4B5563;
  --ag-ink-faint: #9CA3AF;
  --ag-accent: #0070F3;
  --ag-accent-soft: #EBF3FE;
  --ag-accent-deep: #005AD1;
  --ag-positive: #0E7C5A;
  --ag-positive-soft: #E6F5EF;
  --ag-warning: #B45309;
  --ag-warning-soft: #FDF4E7;
  --ag-danger: #C62F2F;
  --ag-danger-soft: #FDEDED;

  --ag-r-panel: 16px;
  --ag-r-card: 12px;
  --ag-r-btn: 8px;

  /* Resting state is completely flat. Lift is diffused and wide. */
  --ag-lift: 0 12px 32px -12px rgba(17,24,39,.16), 0 2px 6px -2px rgba(17,24,39,.05);
  --ag-lift-lg: 0 24px 60px -22px rgba(17,24,39,.22), 0 4px 10px -4px rgba(17,24,39,.06);
  --ag-glass: saturate(180%) blur(20px);

  --ag-sans: 'Geist', 'Inter', -apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Segoe UI', sans-serif;
  --ag-mono: 'Geist Mono', 'JetBrains Mono', 'SF Mono', Consolas, monospace;

  --ag-ease: cubic-bezier(.32,.72,0,1);
}

/* ============ strip the framework ============ */
#MainMenu, footer, header[data-testid="stHeader"],
[data-testid="stToolbar"], [data-testid="stDecoration"],
[data-testid="stStatusWidget"], .stDeployButton { visibility: hidden !important; display: none !important; }

html, body, [data-testid="stAppViewContainer"] {
  background: var(--ag-surface-2) !important;
  font-family: var(--ag-sans) !important;
  color: var(--ag-ink);
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

[data-testid="stAppViewContainer"] > .main .block-container {
  padding: 1.15rem 2.6rem 4rem 2.6rem;
  max-width: 1560px;
}

::-webkit-scrollbar { width: 9px; height: 9px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: #DDE1E6; border-radius: 6px; border: 2px solid var(--ag-surface-2); }
::-webkit-scrollbar-thumb:hover { background: #C6CBD2; }

/* ============ typography ============ */
h1,h2,h3,h4,h5 { font-family: var(--ag-sans) !important; color: var(--ag-ink) !important; letter-spacing: -.022em; }
h1 { font-size: 1.9rem !important; font-weight: 640 !important; }
h2 { font-size: 1.3rem !important; font-weight: 620 !important; }
h3 { font-size: 1rem !important; font-weight: 600 !important; }
p, li, span, label, div { font-family: var(--ag-sans); }
code, pre, .ag-mono { font-family: var(--ag-mono) !important; }

/* ============ top context bar ============ */
.ag-topbar {
  display: flex; align-items: center; gap: 1rem;
  padding: .6rem .95rem; margin: -.35rem 0 1.15rem 0;
  background: rgba(255,255,255,.72);
  -webkit-backdrop-filter: var(--ag-glass); backdrop-filter: var(--ag-glass);
  border: 1px solid var(--ag-border); border-radius: var(--ag-r-card);
  position: sticky; top: .5rem; z-index: 90;
}
.ag-topbar-project { display: flex; align-items: baseline; gap: .5rem; min-width: 0; }
.ag-topbar-name { font-size: .875rem; font-weight: 600; letter-spacing: -.012em; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 46ch; }
.ag-topbar-crumb { font-size: .74rem; color: var(--ag-ink-faint); white-space: nowrap; }
.ag-topbar-spacer { flex: 1; }
.ag-kbd {
  display: inline-flex; align-items: center; gap: .35rem;
  font-size: .715rem; color: var(--ag-ink-faint); font-weight: 500;
  padding: .26rem .55rem; border: 1px solid var(--ag-border);
  border-radius: var(--ag-r-btn); background: var(--ag-surface);
  transition: all .18s var(--ag-ease);
}
.ag-kbd:hover { border-color: var(--ag-border-strong); color: var(--ag-ink-soft); }
.ag-kbd kbd {
  font-family: var(--ag-mono); font-size: .66rem; background: var(--ag-surface-3);
  border-radius: 4px; padding: .06rem .3rem; color: var(--ag-ink-soft); border: 0;
}
.ag-status { display: flex; align-items: center; gap: .45rem; font-size: .745rem; color: var(--ag-ink-soft); font-weight: 500; }
.ag-status-dot { width: 8px; height: 8px; border-radius: 50%; flex: 0 0 8px; background: var(--ag-ink-faint); }
.ag-status-live .ag-status-dot { background: var(--ag-accent); animation: ag-breathe 2.4s var(--ag-ease) infinite; }
.ag-status-live { color: var(--ag-accent); }

/* ============ sidebar ============ */
[data-testid="stSidebar"] {
  background: var(--ag-surface) !important;
  border-right: 1px solid var(--ag-border);
}
[data-testid="stSidebar"] > div:first-child { padding-top: 1.15rem; }
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap: .18rem; }

.ag-brand { display: flex; align-items: center; gap: .65rem; padding: 0 .3rem 1rem .3rem; }
.ag-brand-mark {
  width: 32px; height: 32px; border-radius: 9px; flex: 0 0 32px;
  background: linear-gradient(150deg, #0070F3 0%, #4B9BFF 60%, #8FC0FF 100%);
  display: grid; place-items: center; color: #fff; font-size: 15px; font-weight: 600;
  box-shadow: 0 6px 16px -6px rgba(0,112,243,.6);
}
.ag-brand-name { font-size: .92rem; font-weight: 640; letter-spacing: -.022em; line-height: 1.1; }
.ag-brand-sub { font-size: .63rem; color: var(--ag-ink-faint); letter-spacing: .09em; text-transform: uppercase; margin-top: 3px; font-weight: 550; }

.ag-navlabel {
  font-size: .625rem; letter-spacing: .11em; text-transform: uppercase;
  color: var(--ag-ink-faint); font-weight: 640; padding: 1rem .45rem .3rem .45rem;
}

/* nav items: icon always visible, label slides in on hover */
[data-testid="stSidebar"] .stButton > button {
  width: 100%; text-align: left; justify-content: flex-start;
  background: transparent; border: 1px solid transparent;
  color: var(--ag-ink-soft); font-weight: 500; font-size: .845rem;
  padding: .48rem .6rem; border-radius: var(--ag-r-btn);
  box-shadow: none !important;
  transition: background .2s var(--ag-ease), color .2s var(--ag-ease), padding-left .2s var(--ag-ease);
}
[data-testid="stSidebar"] .stButton > button:hover {
  background: var(--ag-surface-3); color: var(--ag-ink); padding-left: .82rem;
}
[data-testid="stSidebar"] .stButton > button:focus:not(:active) { color: var(--ag-ink); }
[data-testid="stSidebar"] .stButton > button[kind="primary"] {
  background: var(--ag-accent-soft); color: var(--ag-accent); font-weight: 600;
}
[data-testid="stSidebar"] .stButton > button[kind="primary"]:hover { background: #E0EDFD; }

/* ============ buttons ============ */
.stButton > button {
  border-radius: var(--ag-r-btn); border: 1px solid var(--ag-border);
  background: var(--ag-surface); color: var(--ag-ink); font-weight: 550; font-size: .855rem;
  padding: .5rem 1rem; box-shadow: none;
  transition: all .2s var(--ag-ease);
}
.stButton > button:hover { border-color: var(--ag-border-strong); box-shadow: var(--ag-lift); transform: translateY(-1px); }
.stButton > button:active { transform: translateY(0); box-shadow: none; }
.stButton > button[kind="primary"] {
  background: var(--ag-accent); border-color: var(--ag-accent); color: #fff;
}
.stButton > button[kind="primary"]:hover { background: var(--ag-accent-deep); border-color: var(--ag-accent-deep); box-shadow: 0 12px 28px -12px rgba(0,112,243,.65); }

/* ============ inputs ============ */
.stTextInput input, .stTextArea textarea, .stNumberInput input,
.stSelectbox [data-baseweb="select"] > div, .stMultiSelect [data-baseweb="select"] > div {
  background: var(--ag-surface) !important; border: 1px solid var(--ag-border) !important;
  border-radius: var(--ag-r-btn) !important; color: var(--ag-ink) !important;
  font-family: var(--ag-sans) !important; font-size: .885rem !important;
  transition: border-color .2s var(--ag-ease), box-shadow .2s var(--ag-ease);
}
.stTextInput input:focus, .stTextArea textarea:focus {
  border-color: var(--ag-accent) !important; box-shadow: 0 0 0 3px var(--ag-accent-ring) !important;
}
.stTextArea textarea { line-height: 1.6; }
.stSelectbox label, .stSlider label, .stTextInput label, .stTextArea label, .stNumberInput label, .stRadio label {
  font-size: .765rem !important; font-weight: 560 !important; color: var(--ag-ink-soft) !important;
}

/* the hero input on the lab page */
.ag-hero-input .stTextArea textarea {
  font-size: 1.32rem !important; line-height: 1.5 !important; font-weight: 450;
  border: 1px solid var(--ag-border) !important; border-radius: var(--ag-r-panel) !important;
  padding: 1.15rem 1.3rem !important; letter-spacing: -.014em;
}
.ag-hero-input .stTextArea textarea::placeholder { color: #C2C7CE; }

/* ============ page header ============ */
.ag-eyebrow { font-size: .645rem; letter-spacing: .14em; text-transform: uppercase; color: var(--ag-accent); font-weight: 660; margin-bottom: .45rem; }
.ag-title { font-size: 1.85rem; font-weight: 650; letter-spacing: -.03em; line-height: 1.15; margin: 0; }
.ag-subtitle { color: var(--ag-ink-soft); font-size: .92rem; margin-top: .5rem; max-width: 68ch; line-height: 1.62; }
.ag-rule { height: 1px; background: var(--ag-border); margin: 1.4rem 0 1.5rem 0; border: 0; }
.ag-section {
  font-size: .68rem; letter-spacing: .11em; text-transform: uppercase;
  color: var(--ag-ink-faint); font-weight: 640; margin: 1.5rem 0 .7rem 0;
  display: flex; align-items: center; gap: .6rem;
}
.ag-section::after { content: ''; flex: 1; height: 1px; background: var(--ag-border); }

/* ============ panels & cards ============ */
.ag-panel {
  background: var(--ag-surface); border: 1px solid var(--ag-border);
  border-radius: var(--ag-r-panel); padding: 1.25rem 1.35rem;
}
.ag-card {
  background: var(--ag-surface); border: 1px solid var(--ag-border);
  border-radius: var(--ag-r-card); padding: 1.05rem 1.15rem;
  transition: box-shadow .28s var(--ag-ease), transform .28s var(--ag-ease), border-color .28s var(--ag-ease);
  animation: ag-rise .38s var(--ag-ease) both;
}
.ag-card:hover { box-shadow: var(--ag-lift); border-color: var(--ag-border-strong); transform: translateY(-2px); }
.ag-card-static:hover { box-shadow: none; transform: none; border-color: var(--ag-border); }
.ag-card-title { font-size: .9rem; font-weight: 620; letter-spacing: -.014em; margin-bottom: .3rem; }
.ag-card-body { font-size: .845rem; color: var(--ag-ink-soft); line-height: 1.64; }

.ag-glass {
  background: rgba(255,255,255,.68);
  -webkit-backdrop-filter: var(--ag-glass); backdrop-filter: var(--ag-glass);
  border: 1px solid var(--ag-border); border-radius: var(--ag-r-card);
}

/* ============ stat tiles ============ */
.ag-stat {
  background: var(--ag-surface); border: 1px solid var(--ag-border); border-radius: var(--ag-r-card);
  padding: .95rem 1.05rem; position: relative; overflow: hidden;
  animation: ag-rise .42s var(--ag-ease) both;
  transition: transform .28s var(--ag-ease), box-shadow .28s var(--ag-ease);
}
.ag-stat:hover { transform: translateY(-3px); box-shadow: var(--ag-lift); }
.ag-stat-label { font-size: .655rem; text-transform: uppercase; letter-spacing: .1em; color: var(--ag-ink-faint); font-weight: 640; }
.ag-stat-value {
  font-size: 1.72rem; font-weight: 640; letter-spacing: -.04em; margin-top: .3rem; line-height: 1;
  font-variant-numeric: tabular-nums; color: var(--ag-ink);
}
.ag-stat-sub { font-size: .715rem; color: var(--ag-ink-faint); margin-top: .4rem; line-height: 1.4; }
.ag-stat-accent .ag-stat-value { color: var(--ag-accent); }
.ag-stat-good .ag-stat-value { color: var(--ag-positive); }

/* ============ pills ============ */
.ag-pill {
  display: inline-flex; align-items: center; gap: .32rem;
  font-size: .69rem; font-weight: 600; letter-spacing: .012em;
  padding: .2rem .55rem; border-radius: 999px; white-space: nowrap; border: 1px solid transparent;
}
.ag-pill-neutral  { background: var(--ag-surface-3); color: var(--ag-ink-soft); border-color: var(--ag-border); }
.ag-pill-accent   { background: var(--ag-accent-soft); color: var(--ag-accent); }
.ag-pill-positive { background: var(--ag-positive-soft); color: var(--ag-positive); }
.ag-pill-warning  { background: var(--ag-warning-soft); color: var(--ag-warning); }
.ag-pill-danger   { background: var(--ag-danger-soft); color: var(--ag-danger); }

/* ============ agent cards ============ */
.ag-agentcard {
  background: rgba(255,255,255,.72);
  -webkit-backdrop-filter: var(--ag-glass); backdrop-filter: var(--ag-glass);
  border: 1px solid var(--ag-border); border-radius: var(--ag-r-card);
  padding: .85rem .9rem; height: 100%;
  transition: border-color .3s var(--ag-ease), box-shadow .3s var(--ag-ease), transform .3s var(--ag-ease);
  animation: ag-rise .4s var(--ag-ease) both;
}
.ag-agentcard:hover { box-shadow: var(--ag-lift); transform: translateY(-2px); }
.ag-agentcard-active { border-color: var(--ag-accent); box-shadow: 0 0 0 3px var(--ag-accent-ring); }
.ag-agentcard-done { border-color: #CFE8DD; }
.ag-agentcard-head { display: flex; align-items: center; gap: .55rem; }
.ag-agent-glyph {
  width: 27px; height: 27px; flex: 0 0 27px; border-radius: 8px; display: grid; place-items: center;
  font-size: 13px; font-weight: 600; color: #fff;
}
.ag-agent-name { font-size: .795rem; font-weight: 620; line-height: 1.2; letter-spacing: -.008em; }
.ag-agent-role { font-size: .715rem; color: var(--ag-ink-faint); line-height: 1.45; margin-top: .45rem; }
.ag-agent-telemetry {
  font-family: var(--ag-mono); font-size: .68rem; color: var(--ag-accent);
  margin-top: .5rem; line-height: 1.5; min-height: 1.5em;
  animation: ag-slide .3s var(--ag-ease) both;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.ag-agent-idle .ag-agent-glyph { opacity: .35; }

.ag-dot { width: 6px; height: 6px; border-radius: 50%; display: inline-block; flex: 0 0 6px; margin-left: auto; }
.ag-dot-idle { background: #D5D9DE; }
.ag-dot-active { background: var(--ag-accent); animation: ag-breathe 1.8s var(--ag-ease) infinite; }
.ag-dot-done { background: var(--ag-positive); }

/* ============ live telemetry feed ============ */
.ag-feed { display: flex; flex-direction: column; gap: .05rem; }
.ag-feed-row {
  display: flex; gap: .65rem; align-items: baseline; padding: .34rem .5rem;
  border-radius: var(--ag-r-btn); border-left: 2px solid transparent;
  animation: ag-slide .32s var(--ag-ease) both;
}
.ag-feed-row:hover { background: var(--ag-surface-2); }
.ag-feed-glyph { font-size: .74rem; width: 14px; flex: 0 0 14px; text-align: center; }
.ag-feed-agent { font-size: .66rem; font-weight: 660; letter-spacing: .04em; text-transform: uppercase; flex: 0 0 88px; }
.ag-feed-text { font-size: .82rem; color: var(--ag-ink-soft); line-height: 1.55; flex: 1; min-width: 0; }
.ag-feed-text strong { color: var(--ag-ink); font-weight: 600; }
.ag-feed-time { font-size: .655rem; color: var(--ag-ink-faint); font-variant-numeric: tabular-nums; flex: 0 0 auto; }
.ag-feed-thought .ag-feed-text { font-style: italic; color: var(--ag-ink-faint); }
.ag-feed-strong { background: var(--ag-accent-soft); border-left-color: var(--ag-accent); }
.ag-feed-good { background: var(--ag-positive-soft); border-left-color: var(--ag-positive); }
.ag-feed-bad { background: var(--ag-danger-soft); border-left-color: var(--ag-danger); }
.ag-feed-warn { background: var(--ag-warning-soft); border-left-color: var(--ag-warning); }

/* ============ workflow tree (vertical node graph) ============ */
.ag-rail { display: flex; flex-direction: column; }
.ag-rail-item { display: flex; align-items: center; gap: .6rem; padding: .26rem 0; position: relative; }
.ag-rail-node {
  width: 21px; height: 21px; flex: 0 0 21px; border-radius: 50%;
  display: grid; place-items: center; font-size: 9.5px; font-weight: 600;
  border: 1.5px solid var(--ag-border-strong); background: var(--ag-surface); color: var(--ag-ink-faint);
  transition: all .35s var(--ag-ease); z-index: 1;
}
.ag-rail-line { position: absolute; left: 10px; top: 25px; bottom: -3px; width: 1.5px; background: var(--ag-border); transition: background .4s var(--ag-ease); }
.ag-rail-line-done { background: var(--ag-positive); }
.ag-rail-label { font-size: .785rem; color: var(--ag-ink-faint); font-weight: 500; transition: color .3s var(--ag-ease); }
.ag-rail-time { margin-left: auto; font-size: .655rem; color: var(--ag-ink-faint); font-variant-numeric: tabular-nums; }
.ag-rail-done .ag-rail-node { border-color: var(--ag-positive); background: var(--ag-positive); color: #fff; }
.ag-rail-done .ag-rail-label { color: var(--ag-ink-soft); }
.ag-rail-active .ag-rail-node { border-color: var(--ag-accent); color: var(--ag-accent); background: var(--ag-accent-soft); animation: ag-ring 1.8s var(--ag-ease) infinite; }
.ag-rail-active .ag-rail-label { color: var(--ag-accent); font-weight: 620; }
.ag-rail-flag .ag-rail-node { border-color: var(--ag-danger); background: var(--ag-danger-soft); color: var(--ag-danger); }

/* ============ hypothesis blocks ============ */
.ag-hyp {
  border: 1px solid var(--ag-border); border-radius: var(--ag-r-card); padding: .95rem 1.05rem;
  background: var(--ag-surface); margin-bottom: .6rem; border-left: 3px solid var(--ag-border-strong);
  animation: ag-rise .38s var(--ag-ease) both; transition: box-shadow .28s var(--ag-ease), transform .28s var(--ag-ease);
}
.ag-hyp:hover { box-shadow: var(--ag-lift); transform: translateY(-1px); }
.ag-hyp-accepted { border-left-color: var(--ag-positive); }
.ag-hyp-rejected { border-left-color: var(--ag-danger); opacity: .68; }
.ag-hyp-champion { border-left-color: var(--ag-accent); }
.ag-hyp-head { display: flex; align-items: center; gap: .5rem; flex-wrap: wrap; margin-bottom: .4rem; }
.ag-hyp-name { font-size: .9rem; font-weight: 620; letter-spacing: -.014em; }
.ag-hyp-idea { font-size: .845rem; color: var(--ag-ink-soft); line-height: 1.64; }
.ag-hyp-meta { display: flex; gap: 1.3rem; margin-top: .65rem; flex-wrap: wrap; }
.ag-hyp-meta-label { color: var(--ag-ink-faint); text-transform: uppercase; letter-spacing: .08em; font-size: .615rem; font-weight: 640; }
.ag-hyp-meta-value { color: var(--ag-ink-soft); margin-top: .1rem; line-height: 1.45; font-size: .755rem; max-width: 42ch; }

.ag-meter { height: 3px; border-radius: 2px; background: var(--ag-surface-3); overflow: hidden; margin-top: .5rem; }
.ag-meter-fill { height: 100%; border-radius: 2px; background: var(--ag-accent); animation: ag-grow .8s var(--ag-ease) both; }

/* ============ diff view ============ */
.ag-diff { display: grid; grid-template-columns: 1fr 1fr; gap: .8rem; }
.ag-diff-pane { border: 1px solid var(--ag-border); border-radius: var(--ag-r-card); overflow: hidden; background: var(--ag-surface); }
.ag-diff-head {
  font-size: .715rem; font-weight: 620; padding: .5rem .8rem; border-bottom: 1px solid var(--ag-border);
  display: flex; align-items: center; gap: .45rem; letter-spacing: -.005em;
}
.ag-diff-head-old { background: var(--ag-danger-soft); color: var(--ag-danger); }
.ag-diff-head-new { background: var(--ag-positive-soft); color: var(--ag-positive); }
.ag-diff-body { font-family: var(--ag-mono); font-size: .715rem; line-height: 1.62; padding: .55rem 0; max-height: 460px; overflow: auto; }
.ag-diff-line { padding: .02rem .8rem; white-space: pre; display: block; }
.ag-diff-add { background: rgba(14,124,90,.09); }
.ag-diff-del { background: rgba(198,47,47,.08); }
.ag-diff-num { color: var(--ag-ink-faint); user-select: none; display: inline-block; width: 2.4em; text-align: right; margin-right: .9em; }

/* ============ code pane ============ */
.ag-codepane { border: 1px solid var(--ag-border); border-radius: var(--ag-r-card); overflow: hidden; background: var(--ag-surface); }
.ag-codepane-head {
  display: flex; align-items: center; gap: .5rem; padding: .5rem .85rem;
  border-bottom: 1px solid var(--ag-border); background: var(--ag-surface-2);
  font-size: .715rem; font-weight: 600; color: var(--ag-ink-soft);
}
.ag-codepane-body { font-family: var(--ag-mono); font-size: .72rem; line-height: 1.68; padding: .7rem 0; max-height: 520px; overflow: auto; }
.ag-codeline { display: block; padding: 0 .9rem; white-space: pre; animation: ag-codein .28s var(--ag-ease) both; }
.ag-codeline:hover { background: var(--ag-surface-2); }
.ag-cl-num { color: #C8CDD4; user-select: none; display: inline-block; width: 2.3em; text-align: right; margin-right: 1em; }
/* muted syntax highlighting — clarify, never scream */
.ag-tok-kw { color: #8250DF; font-weight: 500; }
.ag-tok-str { color: #0A7C4A; }
.ag-tok-num { color: #B45309; }
.ag-tok-com { color: #9CA3AF; font-style: italic; }
.ag-tok-def { color: #0070F3; font-weight: 500; }

/* ============ references ============ */
.ag-ref { padding: .58rem .1rem; border-bottom: 1px solid var(--ag-border); animation: ag-slide .3s var(--ag-ease) both; }
.ag-ref:last-child { border-bottom: 0; }
.ag-ref-title { font-size: .845rem; font-weight: 560; line-height: 1.45; }
.ag-ref-meta { font-size: .73rem; color: var(--ag-ink-faint); margin-top: .16rem; }
.ag-ref-note { font-size: .765rem; color: var(--ag-ink-soft); margin-top: .28rem; line-height: 1.55; font-style: italic; }

/* ============ tables ============ */
.ag-table { width: 100%; border-collapse: collapse; font-size: .825rem; }
.ag-table th { text-align: left; font-size: .635rem; text-transform: uppercase; letter-spacing: .09em; color: var(--ag-ink-faint); font-weight: 660; padding: .45rem .55rem; border-bottom: 1px solid var(--ag-border); }
.ag-table td { padding: .58rem .55rem; border-bottom: 1px solid var(--ag-border); color: var(--ag-ink-soft); }
.ag-table tr:last-child td { border-bottom: 0; }
.ag-table tbody tr { transition: background .18s var(--ag-ease); }
.ag-table tbody tr:hover td { background: var(--ag-surface-2); }
.ag-table .ag-num { font-variant-numeric: tabular-nums; text-align: right; }
.ag-table .ag-rank { color: var(--ag-ink-faint); font-variant-numeric: tabular-nums; width: 28px; }
.ag-table-strong td { color: var(--ag-ink); font-weight: 550; }

/* ============ badges (gamification) ============ */
.ag-badge {
  display: inline-flex; align-items: center; gap: .5rem;
  padding: .5rem .8rem; border-radius: 999px; border: 1px solid var(--ag-border);
  background: linear-gradient(110deg, #FFFFFF 0%, #F6F9FC 40%, #FFFFFF 60%);
  background-size: 220% 100%; animation: ag-shimmer 3.4s var(--ag-ease) infinite;
  font-size: .755rem; font-weight: 600; color: var(--ag-ink); position: relative;
}
.ag-badge-glyph { font-size: .95rem; }
.ag-badge-sub { font-size: .68rem; color: var(--ag-ink-faint); font-weight: 500; }
.ag-badge-locked { opacity: .42; animation: none; background: var(--ag-surface-2); }

/* ============ empty state / banners ============ */
.ag-empty { border: 1px dashed var(--ag-border-strong); border-radius: var(--ag-r-panel); padding: 2.4rem 1.5rem; text-align: center; background: var(--ag-surface); }
.ag-empty-glyph { font-size: 1.5rem; opacity: .25; }
.ag-empty-title { font-size: .9rem; font-weight: 600; margin-top: .55rem; }
.ag-empty-text { font-size: .825rem; color: var(--ag-ink-faint); margin-top: .3rem; line-height: 1.6; }

.ag-banner { display: flex; gap: .65rem; align-items: flex-start; padding: .7rem .9rem; border-radius: var(--ag-r-btn); font-size: .805rem; line-height: 1.55; border: 1px solid; }
.ag-banner-info { background: var(--ag-accent-soft); border-color: #CFE3FD; color: #0A4FA8; }
.ag-banner-warn { background: var(--ag-warning-soft); border-color: #F5E3C7; color: #8A4708; }
.ag-banner-good { background: var(--ag-positive-soft); border-color: #CDE9DC; color: #0A5F44; }
.ag-banner-bad  { background: var(--ag-danger-soft); border-color: #F6D5D5; color: #98221F; }

/* ============ streamlit widget overrides ============ */
[data-testid="stExpander"] { border: 1px solid var(--ag-border) !important; border-radius: var(--ag-r-card) !important; background: var(--ag-surface); box-shadow: none !important; }
[data-testid="stExpander"] summary { font-size: .85rem !important; font-weight: 570 !important; padding: .65rem .9rem !important; }
[data-testid="stExpander"] summary:hover { color: var(--ag-accent) !important; }

.stTabs [data-baseweb="tab-list"] { gap: .25rem; border-bottom: 1px solid var(--ag-border); }
.stTabs [data-baseweb="tab"] { height: auto; padding: .5rem .8rem; font-size: .84rem; font-weight: 540; color: var(--ag-ink-faint); background: transparent; }
.stTabs [aria-selected="true"] { color: var(--ag-accent) !important; font-weight: 620; }
.stTabs [data-baseweb="tab-highlight"] { background: var(--ag-accent); }
.stTabs [data-baseweb="tab-border"] { background: transparent; }

.stProgress > div > div > div > div { background: var(--ag-accent); }
.stCodeBlock, pre { border-radius: var(--ag-r-card) !important; border: 1px solid var(--ag-border) !important; font-size: .74rem !important; }
.stCodeBlock code { font-family: var(--ag-mono) !important; }
hr { border-color: var(--ag-border); }
[data-testid="stSlider"] [data-baseweb="slider"] div[role="slider"] { border-color: var(--ag-accent); }
[data-testid="stMetricValue"] { font-size: 1.5rem; font-weight: 640; letter-spacing: -.03em; }
iframe { border: 0; display: block; }

/* ============ motion ============ */
@keyframes ag-rise   { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }
@keyframes ag-slide  { from { opacity: 0; transform: translateX(-5px); } to { opacity: 1; transform: none; } }
@keyframes ag-codein { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: none; } }
@keyframes ag-grow   { from { width: 0; } }
@keyframes ag-breathe { 0%,100% { opacity: 1; transform: scale(1); } 50% { opacity: .4; transform: scale(.82); } }
@keyframes ag-ring {
  0%   { box-shadow: 0 0 0 0 rgba(0,112,243,.30); }
  70%  { box-shadow: 0 0 0 8px rgba(0,112,243,0); }
  100% { box-shadow: 0 0 0 0 rgba(0,112,243,0); }
}
@keyframes ag-shimmer { 0% { background-position: 200% 0; } 100% { background-position: -60% 0; } }

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation-duration: .01ms !important; animation-iteration-count: 1 !important; transition-duration: .01ms !important; }
}
</style>
"""


def inject() -> None:
    """Apply the design system. Called once per page render."""
    st.markdown(CSS, unsafe_allow_html=True)


def plotly_layout(height: int = 320, *, gridlines: bool = False, **overrides) -> dict:
    """Shared Plotly styling.

    Grid lines are stripped by default and the mode bar is removed at the
    ``st.plotly_chart`` call site, per the design spec.
    """
    axis = {
        "showgrid": gridlines,
        "gridcolor": TOKENS["border"],
        "linecolor": TOKENS["border"],
        "zeroline": False,
        "ticks": "",
        "tickfont": {"size": 11, "color": TOKENS["ink_faint"]},
        "title": {"font": {"size": 11.5, "color": TOKENS["ink_faint"]}},
    }
    layout = {
        "height": height,
        "margin": {"l": 56, "r": 20, "t": 26, "b": 46},
        "paper_bgcolor": "rgba(0,0,0,0)",
        "plot_bgcolor": "rgba(0,0,0,0)",
        "font": {
            "family": "Geist, Inter, -apple-system, Segoe UI, sans-serif",
            "size": 12,
            "color": TOKENS["ink_soft"],
        },
        "xaxis": dict(axis),
        "yaxis": dict(axis),
        "hoverlabel": {
            "bgcolor": "#FFFFFF",
            "bordercolor": TOKENS["border_strong"],
            "font": {"family": "Geist, Inter, sans-serif", "size": 12, "color": TOKENS["ink"]},
        },
        "legend": {
            "orientation": "h",
            "yanchor": "bottom",
            "y": 1.02,
            "x": 0,
            "font": {"size": 11},
            "bgcolor": "rgba(0,0,0,0)",
        },
        "colorway": [
            TOKENS["accent"],
            "#8B5CF6",
            TOKENS["positive"],
            TOKENS["warning"],
            "#06B6D4",
            "#EC4899",
        ],
    }
    layout.update(overrides)
    return layout


#: Passed to every st.plotly_chart call — the spec forbids the mode bar.
PLOTLY_CONFIG = {"displayModeBar": False, "displaylogo": False, "responsive": True}

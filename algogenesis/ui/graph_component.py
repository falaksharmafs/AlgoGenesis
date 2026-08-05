"""The spatial knowledge graph.

A self-contained canvas component — no CDN, no npm build, no external assets —
so it renders offline and holds 60fps. It implements the interaction model from
the design spec:

  · nodes float on a faint dot grid, frosted, with damped spring physics
  · edges are cubic bezier curves, faint at rest
  · hovering isolates a lineage: the node lifts, its edges illuminate to the
    accent blue, and everything unrelated fades to 10% opacity
  · a timeline slider scrubs the graph's own growth, deconstructing recent
    nodes backwards and replaying them forwards
"""

from __future__ import annotations

import json
from typing import Any, Sequence

import streamlit.components.v1 as components

KIND_COLOURS: dict[str, str] = {
    "field": "#6366F1",
    "problem": "#0070F3",
    "algorithm": "#8B5CF6",
    "technique": "#06B6D4",
    "structure": "#0E7C5A",
    "property": "#B45309",
    "theory": "#EC4899",
    "proof-obligation": "#C62F2F",
    "concept": "#6B7280",
}

_TEMPLATE = """
<div id="ag-graph-wrap">
  <canvas id="ag-canvas"></canvas>
  <div id="ag-hud">
    <div id="ag-legend"></div>
  </div>
  <div id="ag-tip"></div>
  <div id="ag-timeline">
    <span id="ag-tl-label">Time-lapse</span>
    <input id="ag-tl" type="range" min="0" max="__MAX__" value="__MAX__" step="1"/>
    <span id="ag-tl-count">__MAX__ / __MAX__</span>
  </div>
</div>

<style>
  * { box-sizing: border-box; }
  body { margin: 0; background: transparent;
         font-family: 'Geist','Inter',-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif; }
  #ag-graph-wrap {
    position: relative; width: 100%; height: __HEIGHT__px;
    background: #FFFFFF; border: 1px solid #E5E7EB; border-radius: 16px; overflow: hidden;
  }
  #ag-canvas { width: 100%; height: 100%; display: block; cursor: grab; }
  #ag-canvas.dragging { cursor: grabbing; }

  #ag-hud { position: absolute; top: 12px; left: 14px; pointer-events: none; }
  #ag-legend { display: flex; flex-wrap: wrap; gap: .3rem; max-width: 460px; }
  .ag-lg {
    display: inline-flex; align-items: center; gap: .3rem;
    background: rgba(255,255,255,.72); -webkit-backdrop-filter: saturate(180%) blur(20px);
    backdrop-filter: saturate(180%) blur(20px); border: 1px solid #E5E7EB;
    border-radius: 999px; padding: .16rem .5rem; font-size: 10.5px; color: #4B5563; font-weight: 550;
  }
  .ag-lg i { width: 7px; height: 7px; border-radius: 50%; display: inline-block; }

  #ag-tip {
    position: absolute; pointer-events: none; opacity: 0; transform: translateY(4px);
    transition: opacity .16s cubic-bezier(.32,.72,0,1), transform .16s cubic-bezier(.32,.72,0,1);
    background: rgba(255,255,255,.86); -webkit-backdrop-filter: saturate(180%) blur(20px);
    backdrop-filter: saturate(180%) blur(20px);
    border: 1px solid #E5E7EB; border-radius: 12px; padding: .6rem .75rem;
    box-shadow: 0 12px 32px -12px rgba(17,24,39,.18); max-width: 270px; z-index: 5;
  }
  #ag-tip.on { opacity: 1; transform: none; }
  #ag-tip .t { font-size: 12.5px; font-weight: 620; color: #111827; letter-spacing: -.01em; }
  #ag-tip .k { font-size: 10px; color: #0070F3; text-transform: uppercase; letter-spacing: .08em;
               font-weight: 640; margin-top: 2px; }
  #ag-tip .n { font-size: 11.5px; color: #4B5563; margin-top: 5px; line-height: 1.5; }
  #ag-tip .d { font-size: 10.5px; color: #9CA3AF; margin-top: 5px; }

  #ag-timeline {
    position: absolute; bottom: 12px; left: 50%; transform: translateX(-50%);
    display: flex; align-items: center; gap: .6rem;
    background: rgba(255,255,255,.72); -webkit-backdrop-filter: saturate(180%) blur(20px);
    backdrop-filter: saturate(180%) blur(20px);
    border: 1px solid #E5E7EB; border-radius: 999px; padding: .4rem .85rem;
    box-shadow: 0 8px 24px -12px rgba(17,24,39,.14);
  }
  #ag-tl-label, #ag-tl-count { font-size: 10.5px; color: #9CA3AF; font-weight: 600;
                               letter-spacing: .06em; text-transform: uppercase; white-space: nowrap; }
  #ag-tl-count { font-variant-numeric: tabular-nums; letter-spacing: .02em; text-transform: none; }
  #ag-tl { -webkit-appearance: none; appearance: none; width: 230px; height: 3px;
           background: #E5E7EB; border-radius: 2px; outline: none; }
  #ag-tl::-webkit-slider-thumb {
    -webkit-appearance: none; width: 13px; height: 13px; border-radius: 50%;
    background: #FFFFFF; border: 1.5px solid #0070F3; cursor: pointer;
    box-shadow: 0 2px 6px rgba(0,112,243,.3); transition: transform .16s cubic-bezier(.32,.72,0,1);
  }
  #ag-tl::-webkit-slider-thumb:hover { transform: scale(1.18); }
  #ag-tl::-moz-range-thumb { width: 13px; height: 13px; border-radius: 50%; background: #fff;
                             border: 1.5px solid #0070F3; cursor: pointer; }
</style>

<script>
(function () {
  const NODES = __NODES__;
  const EDGES = __EDGES__;
  const H = __HEIGHT__;

  const canvas = document.getElementById('ag-canvas');
  const ctx = canvas.getContext('2d');
  const tip = document.getElementById('ag-tip');
  const wrap = document.getElementById('ag-graph-wrap');
  const slider = document.getElementById('ag-tl');
  const counter = document.getElementById('ag-tl-count');

  let W = wrap.clientWidth, DPR = Math.min(window.devicePixelRatio || 1, 2);
  function resize() {
    W = wrap.clientWidth;
    canvas.width = W * DPR; canvas.height = H * DPR;
    canvas.style.width = W + 'px'; canvas.style.height = H + 'px';
    ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
  }
  resize();
  window.addEventListener('resize', resize);

  // ---- legend -------------------------------------------------------------
  const kinds = {};
  NODES.forEach(n => { kinds[n.kind] = n.colour; });
  document.getElementById('ag-legend').innerHTML = Object.entries(kinds)
    .map(([k, c]) => `<span class="ag-lg"><i style="background:${c}"></i>${k}</span>`).join('');

  // ---- layout: seeded so the picture is stable between renders ------------
  let seed = 20260727;
  function rnd() { seed = (seed * 1664525 + 1013904223) % 4294967296; return seed / 4294967296; }

  const byId = {};
  NODES.forEach((n, i) => {
    const angle = (i / Math.max(1, NODES.length)) * Math.PI * 2;
    const radius = Math.min(W, H) * 0.3 * (0.55 + rnd() * 0.45);
    n.x = W / 2 + Math.cos(angle) * radius;
    n.y = H / 2 + Math.sin(angle) * radius;
    n.vx = 0; n.vy = 0;
    n.r = 15 + Math.min(9, (n.weight || 1) * 1.6);
    n.alpha = 0;           // eased visibility, drives the time-lapse
    n.lift = 0;            // eased hover elevation
    byId[n.id] = n;
  });

  const links = EDGES
    .filter(e => byId[e.source] && byId[e.target])
    .map(e => ({ s: byId[e.source], t: byId[e.target], relation: e.relation, order: e.order }));

  // adjacency for the focus interaction
  const adj = {};
  NODES.forEach(n => { adj[n.id] = new Set([n.id]); });
  links.forEach(l => { adj[l.s.id].add(l.t.id); adj[l.t.id].add(l.s.id); });

  // ---- damped spring physics ---------------------------------------------
  const REPULSION = 5200, SPRING = 0.012, REST = 128, DAMPING = 0.86, CENTRE = 0.0055;

  function step() {
    const live = NODES.filter(n => n.visible);
    for (let i = 0; i < live.length; i++) {
      const a = live[i];
      for (let j = i + 1; j < live.length; j++) {
        const b = live[j];
        let dx = b.x - a.x, dy = b.y - a.y;
        let d2 = dx * dx + dy * dy;
        if (d2 < 1) { d2 = 1; dx = (rnd() - 0.5); dy = (rnd() - 0.5); }
        const d = Math.sqrt(d2);
        const force = REPULSION / d2;
        const fx = (dx / d) * force, fy = (dy / d) * force;
        a.vx -= fx; a.vy -= fy; b.vx += fx; b.vy += fy;
      }
    }
    links.forEach(l => {
      if (!l.s.visible || !l.t.visible) return;
      const dx = l.t.x - l.s.x, dy = l.t.y - l.s.y;
      const d = Math.sqrt(dx * dx + dy * dy) || 1;
      const force = (d - REST) * SPRING;
      const fx = (dx / d) * force, fy = (dy / d) * force;
      l.s.vx += fx; l.s.vy += fy; l.t.vx -= fx; l.t.vy -= fy;
    });
    live.forEach(n => {
      n.vx += (W / 2 - n.x) * CENTRE;
      n.vy += (H / 2 - n.y) * CENTRE;
      if (n === dragging) return;
      n.vx *= DAMPING; n.vy *= DAMPING;
      n.x += n.vx; n.y += n.vy;
      const pad = n.r + 10;
      n.x = Math.max(pad, Math.min(W - pad, n.x));
      n.y = Math.max(pad, Math.min(H - pad, n.y));
    });
  }

  // ---- time-lapse ---------------------------------------------------------
  let cutoff = NODES.length;
  function applyCutoff() {
    NODES.forEach(n => { n.visible = n.order < cutoff; });
    counter.textContent = Math.min(cutoff, NODES.length) + ' / ' + NODES.length;
  }
  applyCutoff();
  slider.addEventListener('input', () => { cutoff = +slider.value; applyCutoff(); });

  // ---- interaction --------------------------------------------------------
  let hover = null, dragging = null, pointer = { x: -1, y: -1 };

  function pick(mx, my) {
    let found = null;
    for (const n of NODES) {
      if (!n.visible || n.alpha < 0.25) continue;
      const dx = mx - n.x, dy = my - n.y;
      if (dx * dx + dy * dy <= (n.r + 5) * (n.r + 5)) found = n;
    }
    return found;
  }

  canvas.addEventListener('mousemove', ev => {
    const rect = canvas.getBoundingClientRect();
    pointer.x = ev.clientX - rect.left; pointer.y = ev.clientY - rect.top;
    if (dragging) {
      dragging.x = pointer.x; dragging.y = pointer.y; dragging.vx = 0; dragging.vy = 0;
      return;
    }
    const hit = pick(pointer.x, pointer.y);
    if (hit !== hover) {
      hover = hit;
      if (hit) {
        tip.innerHTML = '<div class="t">' + hit.label + '</div>'
          + '<div class="k">' + hit.kind + '</div>'
          + (hit.note ? '<div class="n">' + hit.note + '</div>' : '')
          + '<div class="d">' + (adj[hit.id].size - 1) + ' connection(s) · seen '
          + hit.weight + '×</div>';
        tip.classList.add('on');
      } else {
        tip.classList.remove('on');
      }
    }
    if (hover) {
      const tw = tip.offsetWidth || 240, th = tip.offsetHeight || 90;
      let tx = hover.x + hover.r + 12, ty = hover.y - th / 2;
      if (tx + tw > W - 8) tx = hover.x - hover.r - 12 - tw;
      tip.style.left = Math.max(8, tx) + 'px';
      tip.style.top = Math.max(8, Math.min(H - th - 8, ty)) + 'px';
    }
  });

  canvas.addEventListener('mousedown', ev => {
    const rect = canvas.getBoundingClientRect();
    dragging = pick(ev.clientX - rect.left, ev.clientY - rect.top);
    if (dragging) canvas.classList.add('dragging');
  });
  window.addEventListener('mouseup', () => { dragging = null; canvas.classList.remove('dragging'); });
  canvas.addEventListener('mouseleave', () => { hover = null; tip.classList.remove('on'); });

  // ---- rendering ----------------------------------------------------------
  function dotGrid() {
    const SP = 26;
    ctx.fillStyle = 'rgba(17,24,39,0.04)';
    for (let x = SP; x < W; x += SP) {
      for (let y = SP; y < H; y += SP) {
        ctx.beginPath(); ctx.arc(x, y, 1, 0, Math.PI * 2); ctx.fill();
      }
    }
  }

  function draw() {
    ctx.clearRect(0, 0, W, H);
    dotGrid();

    const focus = hover ? adj[hover.id] : null;

    // edges as cubic beziers
    links.forEach(l => {
      if (!l.s.visible || !l.t.visible) return;
      const vis = Math.min(l.s.alpha, l.t.alpha);
      if (vis < 0.02) return;
      const related = focus && focus.has(l.s.id) && focus.has(l.t.id);
      const dim = focus && !related;
      const mx = (l.s.x + l.t.x) / 2, my = (l.s.y + l.t.y) / 2;
      const dx = l.t.x - l.s.x, dy = l.t.y - l.s.y;
      const bow = 0.14;
      const cx1 = l.s.x + dx * 0.35 - dy * bow, cy1 = l.s.y + dy * 0.35 + dx * bow;
      const cx2 = l.s.x + dx * 0.65 - dy * bow, cy2 = l.s.y + dy * 0.65 + dx * bow;

      ctx.beginPath();
      ctx.moveTo(l.s.x, l.s.y);
      ctx.bezierCurveTo(cx1, cy1, cx2, cy2, l.t.x, l.t.y);
      ctx.strokeStyle = related ? 'rgba(0,112,243,' + (0.85 * vis) + ')'
                                : (dim ? 'rgba(17,24,39,' + (0.05 * vis) + ')'
                                       : 'rgba(17,24,39,' + (0.14 * vis) + ')');
      ctx.lineWidth = related ? 1.7 : 1;
      ctx.stroke();

      if (related) {
        ctx.font = '600 9.5px Geist, Inter, sans-serif';
        ctx.fillStyle = 'rgba(0,112,243,.72)';
        ctx.textAlign = 'center';
        ctx.fillText(l.relation, mx - dy * bow * 0.5, my + dx * bow * 0.5 - 4);
      }
    });

    // nodes
    NODES.forEach(n => {
      const target = n.visible ? 1 : 0;
      n.alpha += (target - n.alpha) * 0.12;
      if (n.alpha < 0.01) return;

      const related = !focus || focus.has(n.id);
      const wantLift = (hover === n) ? 1 : 0;
      n.lift += (wantLift - n.lift) * 0.18;
      const opacity = (related ? 1 : 0.10) * n.alpha;
      const r = n.r * (0.6 + 0.4 * n.alpha) * (1 + n.lift * 0.1);

      if (n.lift > 0.02) {
        ctx.save();
        ctx.shadowColor = 'rgba(17,24,39,' + (0.20 * n.lift) + ')';
        ctx.shadowBlur = 24 * n.lift; ctx.shadowOffsetY = 6 * n.lift;
      }

      // frosted disc
      ctx.beginPath(); ctx.arc(n.x, n.y, r, 0, Math.PI * 2);
      ctx.fillStyle = 'rgba(255,255,255,' + (0.92 * opacity) + ')';
      ctx.fill();
      if (n.lift > 0.02) ctx.restore();

      ctx.beginPath(); ctx.arc(n.x, n.y, r, 0, Math.PI * 2);
      ctx.strokeStyle = hexA(n.colour, (hover === n ? 0.95 : 0.5) * opacity);
      ctx.lineWidth = hover === n ? 2 : 1.3;
      ctx.stroke();

      // inner tint
      ctx.beginPath(); ctx.arc(n.x, n.y, r - 4, 0, Math.PI * 2);
      ctx.fillStyle = hexA(n.colour, 0.10 * opacity);
      ctx.fill();

      // glyph: algorithms get a mark, concepts get their initial
      ctx.fillStyle = hexA(n.colour, 0.92 * opacity);
      ctx.font = '600 ' + Math.round(r * 0.72) + 'px Geist, Inter, sans-serif';
      ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.fillText(n.glyph, n.x, n.y + 0.5);

      // label
      ctx.fillStyle = 'rgba(17,24,39,' + (0.86 * opacity) + ')';
      ctx.font = (hover === n ? '620 ' : '500 ') + '11px Geist, Inter, sans-serif';
      ctx.textBaseline = 'top';
      wrapText(n.label, n.x, n.y + r + 6, 122);
    });

    step();
    requestAnimationFrame(draw);
  }

  function wrapText(text, x, y, maxWidth) {
    const words = text.split(' ');
    let line = '', lines = [];
    words.forEach(w => {
      const test = line ? line + ' ' + w : w;
      if (ctx.measureText(test).width > maxWidth && line) { lines.push(line); line = w; }
      else line = test;
    });
    if (line) lines.push(line);
    lines.slice(0, 2).forEach((l, i) => ctx.fillText(l, x, y + i * 12.5));
  }

  function hexA(hex, alpha) {
    const v = hex.replace('#', '');
    const r = parseInt(v.substring(0, 2), 16),
          g = parseInt(v.substring(2, 4), 16),
          b = parseInt(v.substring(4, 6), 16);
    return 'rgba(' + r + ',' + g + ',' + b + ',' + alpha + ')';
  }

  draw();
})();
</script>
"""


def spatial_graph(
    nodes: Sequence[dict[str, Any]],
    edges: Sequence[dict[str, Any]],
    *,
    height: int = 560,
) -> None:
    """Render the interactive knowledge graph canvas."""
    payload_nodes = []
    for order, node in enumerate(sorted(nodes, key=lambda n: n.get("first_seen") or 0)):
        kind = node.get("kind", "concept")
        label = str(node.get("name", ""))
        payload_nodes.append(
            {
                "id": label,
                "label": label,
                "kind": kind,
                "note": str(node.get("note", ""))[:220],
                "weight": int(node.get("weight", 1) or 1),
                "colour": KIND_COLOURS.get(kind, KIND_COLOURS["concept"]),
                # Algorithms and structures get a mark; concepts get their initial.
                "glyph": {
                    "algorithm": "▲",
                    "structure": "◧",
                    "technique": "◆",
                    "problem": "●",
                    "field": "◈",
                    "theory": "∑",
                    "proof-obligation": "⊢",
                }.get(kind, label[:1].upper()),
                "order": order,
            }
        )

    known = {n["id"] for n in payload_nodes}
    payload_edges = [
        {
            "source": e["source"],
            "target": e["target"],
            "relation": e.get("relation", "related"),
            "order": i,
        }
        for i, e in enumerate(edges)
        if e.get("source") in known and e.get("target") in known
    ]

    markup = (
        _TEMPLATE.replace("__NODES__", json.dumps(payload_nodes))
        .replace("__EDGES__", json.dumps(payload_edges))
        .replace("__HEIGHT__", str(height))
        .replace("__MAX__", str(len(payload_nodes)))
    )
    components.html(markup, height=height + 12, scrolling=False)

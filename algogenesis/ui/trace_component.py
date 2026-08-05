"""The algorithm player.

Visualization and code in one self-contained component, driven by a single
step index — so the highlighted line and the animated bars are the same event
rendered twice, and cannot drift apart.

No CDN, no npm build, no external assets. The whole thing is one canvas, one
code pane and a transport bar.
"""

from __future__ import annotations

import json
from typing import Any

import streamlit.components.v1 as components

_TEMPLATE = r"""
<div id="ag-player">
  <div id="ag-stage">
    <div id="ag-viz">
      <canvas id="ag-canvas"></canvas>
      <div id="ag-narration"></div>
    </div>
    <div id="ag-codewrap">
      <div id="ag-codehead">
        <span id="ag-algname">__NAME__</span>
        <span id="ag-depth"></span>
      </div>
      <div id="ag-code"></div>
    </div>
  </div>

  <div id="ag-transport">
    <button id="ag-back" title="Step back">◀</button>
    <button id="ag-play" class="primary" title="Play">▶</button>
    <button id="ag-fwd" title="Step forward">▶|</button>
    <input id="ag-scrub" type="range" min="0" max="__LAST__" value="0" step="1"/>
    <span id="ag-counter">0 / __LAST__</span>
    <span class="ag-sep"></span>
    <label id="ag-speedlabel">Speed</label>
    <input id="ag-speed" type="range" min="1" max="60" value="18" step="1"/>
    <button id="ag-reset" title="Restart">⟲</button>
  </div>

  <div id="ag-stats"></div>
</div>

<style>
  * { box-sizing: border-box; }
  body { margin: 0; background: transparent;
         font-family: 'Geist','Inter',-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif; }
  #ag-player { display: flex; flex-direction: column; gap: .6rem; }

  #ag-stage { display: grid; grid-template-columns: __SPLIT__; gap: .7rem; }
  @media (max-width: 900px) { #ag-stage { grid-template-columns: 1fr; } }

  #ag-viz { position: relative; background: #FFFFFF; border: 1px solid #E5E7EB;
            border-radius: 16px; overflow: hidden; }
  #ag-canvas { width: 100%; height: __VIZH__px; display: block; }
  #ag-narration {
    position: absolute; left: 12px; right: 12px; bottom: 10px;
    background: rgba(255,255,255,.78);
    -webkit-backdrop-filter: saturate(180%) blur(20px); backdrop-filter: saturate(180%) blur(20px);
    border: 1px solid #E5E7EB; border-radius: 10px; padding: .45rem .7rem;
    font-size: 12px; color: #4B5563; line-height: 1.5; min-height: 1.2em;
    transition: opacity .2s cubic-bezier(.32,.72,0,1);
  }
  #ag-narration:empty { opacity: 0; }

  #ag-codewrap { background: #FFFFFF; border: 1px solid #E5E7EB; border-radius: 16px;
                 overflow: hidden; display: flex; flex-direction: column; }
  #ag-codehead {
    display: flex; align-items: center; gap: .5rem; padding: .5rem .85rem;
    border-bottom: 1px solid #E5E7EB; background: #F9FBFC;
    font-size: 11.5px; font-weight: 620; color: #4B5563;
  }
  #ag-depth { margin-left: auto; font-size: 10.5px; color: #9CA3AF; font-weight: 500; }
  #ag-code { font-family: 'Geist Mono','JetBrains Mono','SF Mono',Consolas,monospace;
             font-size: 11.5px; line-height: 1.72; padding: .5rem 0;
             height: __VIZH__px; overflow-y: auto; }
  .cl { display: block; padding: 0 .85rem; white-space: pre; border-left: 2px solid transparent;
        transition: background .12s ease, border-color .12s ease; }
  .cl.on { background: #EBF3FE; border-left-color: #0070F3; }
  .cl.on .cn { color: #0070F3; font-weight: 600; }
  .cn { color: #C8CDD4; user-select: none; display: inline-block; width: 2.2em;
        text-align: right; margin-right: .9em; }
  .kw { color: #8250DF; } .st { color: #0A7C4A; } .nu { color: #B45309; }
  .cm { color: #9CA3AF; font-style: italic; } .fn { color: #0070F3; }

  #ag-transport { display: flex; align-items: center; gap: .5rem;
                  background: #FFFFFF; border: 1px solid #E5E7EB; border-radius: 12px;
                  padding: .45rem .7rem; }
  #ag-transport button {
    border: 1px solid #E5E7EB; background: #fff; border-radius: 8px; cursor: pointer;
    font-size: 12px; color: #4B5563; padding: .3rem .6rem; min-width: 34px;
    transition: all .18s cubic-bezier(.32,.72,0,1);
  }
  #ag-transport button:hover { border-color: #D6DAE0; color: #111827;
    box-shadow: 0 8px 20px -10px rgba(17,24,39,.2); transform: translateY(-1px); }
  #ag-transport button.primary { background: #0070F3; border-color: #0070F3; color: #fff; }
  #ag-transport button.primary:hover { background: #005AD1; }
  #ag-scrub { flex: 1; }
  #ag-speed { width: 92px; }
  input[type=range] { -webkit-appearance: none; appearance: none; height: 3px;
                      background: #E5E7EB; border-radius: 2px; outline: none; }
  input[type=range]::-webkit-slider-thumb {
    -webkit-appearance: none; width: 12px; height: 12px; border-radius: 50%;
    background: #fff; border: 1.5px solid #0070F3; cursor: pointer;
    box-shadow: 0 2px 5px rgba(0,112,243,.28);
    transition: transform .16s cubic-bezier(.32,.72,0,1);
  }
  input[type=range]::-webkit-slider-thumb:hover { transform: scale(1.2); }
  #ag-counter, #ag-speedlabel { font-size: 10.5px; color: #9CA3AF; font-weight: 600;
                                white-space: nowrap; font-variant-numeric: tabular-nums; }
  .ag-sep { width: 1px; height: 18px; background: #E5E7EB; }

  #ag-stats { display: flex; gap: .4rem; flex-wrap: wrap; }
  .ag-stat {
    background: #FFFFFF; border: 1px solid #E5E7EB; border-radius: 999px;
    padding: .24rem .7rem; font-size: 11px; color: #4B5563; font-weight: 550;
  }
  .ag-stat b { color: #111827; font-variant-numeric: tabular-nums; margin-left: .3rem; }
  .ag-stat.live b { color: #0070F3; }
</style>

<script>
(function () {
  const INITIAL = __INITIAL__;
  const STEPS   = __STEPS__;
  const SOURCE  = __SOURCE__;
  const META    = __META__;
  const VIZH    = __VIZH__;

  const canvas = document.getElementById('ag-canvas');
  const ctx = canvas.getContext('2d');
  const codeEl = document.getElementById('ag-code');
  const narrEl = document.getElementById('ag-narration');
  const scrub = document.getElementById('ag-scrub');
  const speed = document.getElementById('ag-speed');
  const counter = document.getElementById('ag-counter');
  const statsEl = document.getElementById('ag-stats');
  const depthEl = document.getElementById('ag-depth');

  let W = 0, DPR = Math.min(window.devicePixelRatio || 1, 2);
  function resize() {
    W = canvas.parentElement.clientWidth;
    canvas.width = W * DPR; canvas.height = VIZH * DPR;
    canvas.style.width = W + 'px'; canvas.style.height = VIZH + 'px';
    ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
    draw();
  }

  // ---- code pane -------------------------------------------------------
  const KW = new Set(['def','return','if','elif','else','for','while','in','not','and','or',
                      'import','from','as','class','with','try','except','finally','raise',
                      'lambda','pass','break','continue','is','None','True','False','global']);
  function highlight(line) {
    let out = '', i = 0;
    const re = /(#.*$)|("[^"\n]*"|'[^'\n]*'|f"[^"\n]*")|(\b\d+\.?\d*\b)|([A-Za-z_][A-Za-z_0-9]*)/g;
    let m;
    while ((m = re.exec(line)) !== null) {
      out += esc(line.slice(i, m.index));
      const txt = m[0];
      if (m[1]) out += '<span class="cm">' + esc(txt) + '</span>';
      else if (m[2]) out += '<span class="st">' + esc(txt) + '</span>';
      else if (m[3]) out += '<span class="nu">' + esc(txt) + '</span>';
      else if (KW.has(txt)) out += '<span class="kw">' + esc(txt) + '</span>';
      else out += esc(txt);
      i = m.index + txt.length;
    }
    return out + esc(line.slice(i));
  }
  function esc(s) { return s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;'); }

  const srcLines = SOURCE.split('\n');
  codeEl.innerHTML = srcLines.map((l, idx) =>
    '<span class="cl" id="cl' + (idx + 1) + '"><span class="cn">' + (idx + 1) + '</span>' +
    highlight(l) + '</span>').join('');

  let litLine = -1;
  function litUp(line) {
    if (line === litLine) return;
    if (litLine > 0) { const p = document.getElementById('cl' + litLine); if (p) p.classList.remove('on'); }
    const el = document.getElementById('cl' + line);
    if (el) {
      el.classList.add('on');
      const top = el.offsetTop, h = codeEl.clientHeight;
      if (top < codeEl.scrollTop + 24 || top > codeEl.scrollTop + h - 40) {
        codeEl.scrollTo({ top: Math.max(0, top - h / 2), behavior: 'smooth' });
      }
    }
    litLine = line;
  }

  // ---- state -----------------------------------------------------------
  let arr = INITIAL.slice();
  let at = 0;                       // index of the NEXT step to apply
  let playing = false;
  let acc = { cmp: 0, swap: 0, write: 0 };

  function rebuild(target) {
    arr = INITIAL.slice();
    acc = { cmp: 0, swap: 0, write: 0 };
    for (let s = 0; s < target; s++) applyStep(STEPS[s], false);
    at = target;
  }

  function applyStep(step, animate) {
    if (!step) return;
    if (step.w) for (const [idx, val] of step.w) arr[idx] = val;
    if (step.k === 'compare') acc.cmp++;
    else if (step.k === 'swap') acc.swap++;
    else if (step.k === 'write') acc.write++;
  }

  function current() { return STEPS[Math.max(0, Math.min(at - 1, STEPS.length - 1))]; }

  // ---- drawing ---------------------------------------------------------
  const TONE = {
    base:    '#DCE3EA',
    compare: '#0070F3',
    swap:    '#B45309',
    write:   '#0E7C5A',
    done:    '#9FD7C0',
    focus:   '#CFE3FD',
  };

  function draw() {
    ctx.clearRect(0, 0, W, VIZH);
    const step = current();
    const n = arr.length;
    if (!n) return;

    const padX = 18, padTop = 26, padBottom = 62;
    const availW = W - padX * 2;
    const availH = VIZH - padTop - padBottom;
    const slot = availW / n;
    const barW = Math.max(2, slot * 0.72);
    const maxV = Math.max(1, Math.max.apply(null, arr.map(Math.abs)));

    const active = new Set((step && step.i) || []);
    const regions = (step && step.r) || [];
    const pointers = (step && step.p) || {};

    // region bands behind the bars
    for (const reg of regions) {
      const x0 = padX + reg.lo * slot;
      const x1 = padX + (reg.hi + 1) * slot;
      ctx.fillStyle = reg.tone === 'done' ? 'rgba(14,124,90,.09)' : 'rgba(0,112,243,.07)';
      ctx.fillRect(x0, padTop - 6, Math.max(0, x1 - x0), availH + 12);
    }

    for (let i = 0; i < n; i++) {
      const v = arr[i];
      const h = Math.max(3, (Math.abs(v) / maxV) * availH);
      const x = padX + i * slot + (slot - barW) / 2;
      const y = padTop + availH - h;

      let colour = TONE.base;
      let inRegion = regions.find(r => i >= r.lo && i <= r.hi);
      if (inRegion && inRegion.tone === 'done') colour = TONE.done;
      if (active.has(i)) {
        colour = step.k === 'swap' ? TONE.swap
               : step.k === 'write' ? TONE.write
               : TONE.compare;
      }

      ctx.fillStyle = colour;
      roundRect(x, y, barW, h, Math.min(3, barW / 2));
      ctx.fill();

      // value labels only while there is room for them
      if (slot > 22) {
        ctx.fillStyle = active.has(i) ? '#111827' : '#9CA3AF';
        ctx.font = (active.has(i) ? '600 ' : '500 ') + '10px Geist, Inter, sans-serif';
        ctx.textAlign = 'center';
        ctx.fillText(String(v), x + barW / 2, y - 5);
      }
    }

    // pointer markers
    const names = Object.keys(pointers);
    ctx.textAlign = 'center';
    names.forEach((name, k) => {
      const idx = pointers[name];
      if (idx < 0 || idx >= n) return;
      const cx = padX + idx * slot + slot / 2;
      const baseY = padTop + availH + 8 + (k % 2) * 16;
      ctx.fillStyle = '#0070F3';
      ctx.beginPath();
      ctx.moveTo(cx, baseY); ctx.lineTo(cx - 4, baseY + 6); ctx.lineTo(cx + 4, baseY + 6);
      ctx.closePath(); ctx.fill();
      ctx.font = '600 9.5px Geist, Inter, sans-serif';
      ctx.fillText(name, cx, baseY + 16);
    });
  }

  function roundRect(x, y, w, h, r) {
    ctx.beginPath();
    ctx.moveTo(x + r, y);
    ctx.lineTo(x + w - r, y); ctx.quadraticCurveTo(x + w, y, x + w, y + r);
    ctx.lineTo(x + w, y + h); ctx.lineTo(x, y + h);
    ctx.lineTo(x, y + r); ctx.quadraticCurveTo(x, y, x + r, y);
    ctx.closePath();
  }

  // ---- chrome ----------------------------------------------------------
  function renderStats() {
    const step = current();
    statsEl.innerHTML =
      '<span class="ag-stat live">comparisons<b>' + acc.cmp + '</b></span>' +
      '<span class="ag-stat live">swaps<b>' + acc.swap + '</b></span>' +
      '<span class="ag-stat live">writes<b>' + acc.write + '</b></span>' +
      '<span class="ag-stat">n<b>' + arr.length + '</b></span>' +
      '<span class="ag-stat">total steps<b>' + STEPS.length + '</b></span>' +
      (META.truncated ? '<span class="ag-stat">trace truncated</span>' : '');
    depthEl.textContent = step && step.d ? ('recursion depth ' + step.d) : '';
  }

  function sync() {
    const step = current();
    if (step) { litUp(step.l); narrEl.textContent = step.n || ''; }
    scrub.value = at;
    counter.textContent = at + ' / ' + STEPS.length;
    draw();
    renderStats();
  }

  function stepForward() {
    if (at >= STEPS.length) { stop(); return; }
    applyStep(STEPS[at], true);
    at++;
    sync();
  }
  function stepBack() {
    if (at <= 0) return;
    rebuild(at - 1);
    sync();
  }

  let timer = null;
  function play() {
    if (playing) return;
    playing = true;
    document.getElementById('ag-play').textContent = '❚❚';
    tick();
  }
  function stop() {
    playing = false;
    document.getElementById('ag-play').textContent = '▶';
    if (timer) { clearTimeout(timer); timer = null; }
  }
  function tick() {
    if (!playing) return;
    stepForward();
    if (at >= STEPS.length) { stop(); return; }
    // Higher slider value means faster: invert into a delay.
    const delay = Math.max(8, 620 / Number(speed.value));
    timer = setTimeout(tick, delay);
  }

  document.getElementById('ag-play').onclick = () => playing ? stop() : play();
  document.getElementById('ag-fwd').onclick = () => { stop(); stepForward(); };
  document.getElementById('ag-back').onclick = () => { stop(); stepBack(); };
  document.getElementById('ag-reset').onclick = () => { stop(); rebuild(0); sync(); };
  scrub.oninput = () => { stop(); rebuild(Number(scrub.value)); sync(); };

  window.addEventListener('resize', resize);
  window.addEventListener('keydown', ev => {
    if (ev.key === ' ') { ev.preventDefault(); playing ? stop() : play(); }
    else if (ev.key === 'ArrowRight') { ev.preventDefault(); stop(); stepForward(); }
    else if (ev.key === 'ArrowLeft') { ev.preventDefault(); stop(); stepBack(); }
  });

  resize();
  sync();
})();
</script>
"""


def algorithm_player(
    trace: dict[str, Any],
    *,
    name: str = "",
    height: int = 380,
    split: str = "1.15fr 1fr",
) -> None:
    """Render the synchronized visualization and code player for one trace."""
    markup = (
        _TEMPLATE.replace("__INITIAL__", json.dumps(trace.get("initial", [])))
        .replace("__STEPS__", json.dumps(trace.get("steps", [])))
        .replace("__SOURCE__", json.dumps(trace.get("source", "")))
        .replace(
            "__META__",
            json.dumps(
                {
                    "truncated": trace.get("truncated", False),
                    "correct": trace.get("correct", True),
                }
            ),
        )
        .replace("__NAME__", name or trace.get("algorithm", "algorithm"))
        .replace("__LAST__", str(len(trace.get("steps", []))))
        .replace("__VIZH__", str(height))
        .replace("__SPLIT__", split)
    )
    components.html(markup, height=height + 132, scrolling=False)

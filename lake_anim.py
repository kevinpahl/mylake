"""
Animated lake cross-section for the main page.

A side view of the lake and dam: the water surface moves with waves, a floating dock rides it
(and sits on the lakebed when the water drops below its grounding level),
and pressing Play animates the level from today through each projected week. Pool levels,
the guide curve and the projection's likely range are drawn on the lake.
It's plain SVG + JavaScript (no extra libraries), embedded with st.components.v1.html.
"""
from __future__ import annotations

import json

import pandas as pd


def build_frames(current, current_time, proj, guide_fn, rain_by_week=None, step_days=7):
    """Frames for the animation: today, then every `step_days` of the projection."""
    frames = [{"label": "Today", "date": current_time.strftime("%b %d"), "level": round(current, 2),
               "lo": round(current, 2), "hi": round(current, 2), "guide": round(guide_fn(pd.Timestamp(current_time.date())), 2),
               "rain": (rain_by_week or {}).get(0), "today": True}]
    if proj is not None and len(proj):
        for k, d in enumerate(proj.index[step_days - 1::step_days], start=1):
            r = proj.loc[d]
            frames.append({
                "label": f"Week {k}", "date": d.strftime("%b %d, %Y"),
                "level": round(float(r["p50"]), 2),
                "lo": round(float(r.get("p10", r["p50"])), 2), "hi": round(float(r.get("p90", r["p50"])), 2),
                "guide": round(guide_fn(d), 2), "rain": (rain_by_week or {}).get(k), "today": False,
            })
    return frames


def lake_animation_html(lake, frames, compact=False, dock_ft=None):
    pools = [{"name": k, "elev": float(v)} for k, v in lake["pools"].items() if v is not None]
    cfg = {
        "name": lake["short"],
        "normal": float(lake["normal_pool"]),
        "flood": float(lake.get("flood_top") or lake["normal_pool"] + 10),
        "minPool": float(lake["min_pool"]) if lake.get("min_pool") else None,
        "pools": pools,
        "frames": frames,
        "compact": bool(compact),
        "dockGround": float(dock_ft) if dock_ft is not None else None,
    }
    return _TEMPLATE.replace("__CFG__", json.dumps(cfg))


_TEMPLATE = r"""
<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width, initial-scale=1">
<style>
  :root { --ink:#1b2a3a; --muted:#5b6b7b; --card:#ffffff; }
  @media (prefers-color-scheme: dark) { :root { --ink:#e8eef5; --muted:#a3b1bf; --card:#0e1117; } }
  html,body { margin:0; padding:0; background:transparent; font-family: "Source Sans Pro", system-ui, -apple-system, Segoe UI, Roboto, sans-serif; color:var(--ink); }
  .wrap { position:relative; width:100%; }
  svg { width:100%; height:auto; max-height:460px; display:block; border-radius:14px; touch-action:pan-y; }
  .hud { display:flex; flex-wrap:wrap; align-items:center; gap:8px 14px; margin:6px 2px 0 2px; }
  .btn { border:0; border-radius:10px; padding:0 16px; height:44px; font-size:16px; font-weight:700; cursor:pointer;
         background:#1f77b4; color:#fff; min-width:96px; }
  .btn.alt { background:rgba(128,128,128,.18); color:var(--ink); min-width:70px; }
  .slider { flex:1 1 220px; display:flex; align-items:center; gap:8px; }
  input[type=range] { width:100%; height:32px; accent-color:#ff00ff; }
  .chip { font-size:14px; font-weight:700; padding:4px 10px; border-radius:999px; white-space:nowrap; }
  .legend { font-size:12.5px; color:var(--muted); margin:4px 2px 0 2px; line-height:1.5; }
  .legend span { white-space:nowrap; margin-right:10px; display:inline-block; }
</style></head><body>
<div class="wrap">
<svg id="scene" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Animated lake level">
  <defs>
    <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#8ec5ff"/><stop offset="1" stop-color="#e4f2ff"/>
    </linearGradient>
    <linearGradient id="water" x1="0" y1="0" x2="0" y2="1">
      <stop id="w0" offset="0" stop-color="#4aa3df"/><stop id="w1" offset="1" stop-color="#0b3d6e"/>
    </linearGradient>
    <linearGradient id="ground" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#6a8f3a"/><stop offset="0.12" stop-color="#7b5b3a"/><stop offset="1" stop-color="#4a3622"/>
    </linearGradient>
    <linearGradient id="concrete" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="#c9c9c9"/><stop offset="1" stop-color="#9a9a9a"/>
    </linearGradient>
    <clipPath id="basinClip"><path id="basinClipPath"/></clipPath>
  </defs>
  <rect id="skyRect" fill="url(#sky)"/>
  <circle id="sun" r="28" fill="#ffd24d" opacity="0.95"/>
  <g id="clouds" opacity="0.92"></g>
  <g id="rain" stroke="#5aa0d8" stroke-width="2" stroke-linecap="round" opacity="0.75"></g>
  <g id="dock">
    <rect x="-50" y="-10" width="100" height="10" rx="4" fill="#3c4650"/>
    <rect x="-46" y="-8" width="92" height="2" fill="#56626d"/>
    <rect x="-54" y="-15" width="108" height="5.5" fill="#b07f4f" stroke="#7a5532" stroke-width="0.8"/>
    <g stroke="#7a5532" stroke-width="0.7">
      <line x1="-36" y1="-15" x2="-36" y2="-9.5"/><line x1="-18" y1="-15" x2="-18" y2="-9.5"/>
      <line x1="0" y1="-15" x2="0" y2="-9.5"/><line x1="18" y1="-15" x2="18" y2="-9.5"/><line x1="36" y1="-15" x2="36" y2="-9.5"/>
    </g>
    <g stroke="#6d4c2f" stroke-width="2.2" stroke-linecap="round">
      <line x1="-50" y1="-15" x2="-50" y2="-30"/><line x1="50" y1="-15" x2="50" y2="-30"/><line x1="10" y1="-15" x2="10" y2="-30"/>
      <line x1="-50" y1="-30" x2="50" y2="-30"/>
    </g>
    <rect x="40" y="-19" width="6" height="4" rx="1" fill="#555"/>
  </g>
  <g clip-path="url(#basinClip)">
    <rect id="band" fill="#ff69b4" opacity="0.22"/>
    <path id="waterPath" fill="url(#water)"/>
    <path id="shine" fill="none" stroke="#ffffff" stroke-opacity="0.35" stroke-width="2"/>
  </g>
  <path id="groundPath" fill="url(#ground)"/>
  <path id="dam" fill="url(#concrete)" stroke="#7d7d7d" stroke-width="1"/>
  <path id="tail" fill="#3d86c6" opacity="0.85"/>
  <path id="gangway" fill="#9c7048" stroke="#6d4c2f" stroke-width="1"/>
  <line id="gangRail" stroke="#6d4c2f" stroke-width="2" stroke-linecap="round"/>
  <circle id="gangHinge" r="3.5" fill="#555"/>
  <g id="dockTag"><rect rx="7" height="22" fill="#ffffffdd" stroke="#00000033"/><text font-weight="700"></text></g>
  <g id="lines"></g>

  <g id="axis"></g>
  <g id="hudText"></g>
</svg>
<div class="hud">
  <button class="btn" id="play">▶ Play</button>
  <button class="btn alt" id="today">Today</button>
  <div class="slider"><input type="range" id="scrub" min="0" value="0" step="1" aria-label="Projection week"></div>
  <span class="chip" id="status"></span>
</div>
<div class="legend" id="legend"></div>
</div>
<script>
const CFG = __CFG__;
const F = CFG.frames;
const C = CFG.compact;
const W = C ? 640 : 1000, H = C ? 430 : 430;
const svg = document.getElementById('scene');
svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
const fs = C ? 1.35 : 1.0;          // font scale for small screens
const $ = id => document.getElementById(id);
const NS = 'http://www.w3.org/2000/svg';
function el(tag, attrs, parent, text) {
  const e = document.createElementNS(NS, tag);
  for (const k in attrs) e.setAttribute(k, attrs[k]);
  if (text !== undefined) e.textContent = text;
  if (parent) parent.appendChild(e);
  return e;
}

// ---------- vertical scale (elevation -> y) ----------
const levels = F.flatMap(f => [f.level, f.lo, f.hi]);
const lowRef = Math.min(CFG.minPool ?? (CFG.normal - 25), ...levels);
const eTop = Math.max(CFG.flood, ...levels) + 4;
const eBot = lowRef - 8;
const yTopPx = 70, yBotPx = H - 30;
const Y = e => yBotPx - (e - eBot) / (eTop - eBot) * (yBotPx - yTopPx);
const axisX = C ? 64 : 78;

// ---------- landscape ----------
const damX = W * 0.80, damW = W * 0.055;
const bedE = eBot + 2;
// left bank: gentle slope so a change in level moves the shoreline visibly
const prof = [
  [0, eTop + 2], [axisX + 10, eTop], [W * 0.22, CFG.normal + 2], [W * 0.34, (CFG.normal + lowRef) / 2],
  [W * 0.44, lowRef - 2], [W * 0.55, bedE + 1], [W * 0.66, bedE], [W * 0.74, bedE + 0.5], [damX, bedE]
];
const xs = prof.map(p => p[0]), es = prof.map(p => p[1]);
function groundE(x) {             // terrain elevation at x (linear between profile points)
  for (let i = 1; i < xs.length; i++) if (x <= xs[i]) {
    const t = (x - xs[i - 1]) / (xs[i] - xs[i - 1]); return es[i - 1] + t * (es[i] - es[i - 1]);
  }
  return bedE;
}
function shoreX(e) {              // where the water surface meets the left bank
  for (let i = 1; i < xs.length; i++) {
    if (es[i] <= e && es[i - 1] > e) { const t = (es[i - 1] - e) / (es[i - 1] - es[i]); return xs[i - 1] + t * (xs[i] - xs[i - 1]); }
  }
  return xs[0];
}
let gp = `M0,${H} `; prof.forEach(([x, e]) => gp += `L${x.toFixed(1)},${Y(e).toFixed(1)} `);
gp += `L${damX},${H} Z`;
$('groundPath').setAttribute('d', gp);
let cp = `M0,0 `; prof.forEach(([x, e]) => cp += `L${x.toFixed(1)},${Y(e).toFixed(1)} `); cp += `L${damX},0 Z`;
$('basinClipPath').setAttribute('d', cp);
const crest = eTop - 1.5;
$('dam').setAttribute('d', `M${damX},${Y(crest)} L${damX + damW * 0.45},${Y(crest)} L${damX + damW},${H} L${damX - 4},${H} Z`);
// downstream: land and river below the dam
const tailE = eBot + 1;
svg.insertBefore(el('path', {d: `M${damX + damW},${H} L${damX + damW * 0.7},${Y(tailE + 4)} L${W},${Y(tailE + 3)} L${W},${H} Z`, fill: 'url(#ground)'}), $('tail'));
$('tail').setAttribute('d', `M${damX + damW * 0.85},${Y(tailE + 4.5)} L${W},${Y(tailE + 4.5)} L${W},${Y(tailE + 3)} L${damX + damW * 0.75},${Y(tailE + 3.5)} Z`);
$('skyRect').setAttribute('width', W); $('skyRect').setAttribute('height', H);
$('sun').setAttribute('cx', W * 0.70); $('sun').setAttribute('cy', 42);

// ---------- clouds ----------
const clouds = [];
for (let i = 0; i < (C ? 3 : 5); i++) {
  const g = el('g', {}, $('clouds'));
  const s = 0.7 + Math.random() * 0.7;
  [[0, 0, 26], [22, -8, 22], [44, 0, 24], [20, 6, 24]].forEach(([dx, dy, r]) =>
    el('ellipse', {cx: dx * s, cy: dy * s, rx: r * s * 1.3, ry: r * s * 0.8, fill: '#ffffff'}, g));
  clouds.push({g, x: Math.random() * W, y: 22 + Math.random() * 38, v: 6 + Math.random() * 10});
}

// ---------- rain drops ----------
const drops = [];
for (let i = 0; i < 70; i++) drops.push({l: el('line', {}, $('rain')), x: Math.random() * W, y: Math.random() * H, v: 260 + Math.random() * 180});

// ---------- elevation axis + pool lines ----------
const ax = $('axis');
el('line', {x1: axisX, y1: yTopPx - 10, x2: axisX, y2: yBotPx, stroke: '#00000055', 'stroke-width': 1}, ax);
const stepFt = (eTop - eBot) > 40 ? 10 : 5;
for (let e = Math.ceil(eBot / stepFt) * stepFt; e <= eTop; e += stepFt) {
  el('line', {x1: axisX - 5, y1: Y(e), x2: axisX, y2: Y(e), stroke: '#00000088'}, ax);
  el('text', {x: axisX - 8, y: Y(e) + 4 * fs, 'text-anchor': 'end', 'font-size': 12 * fs, fill: '#1b2a3a', 'font-weight': 600}, ax, `${e}`);
}
el('text', {x: 6, y: yTopPx - 18, 'font-size': 11 * fs, fill: '#1b2a3a'}, ax, 'ft');

const shortName = n => /flood/i.test(n) ? 'Flood' : /normal|full/i.test(n) ? 'Normal' : /power/i.test(n) ? 'Min power'
  : /bottom/i.test(n) ? 'Bottom' : /spillway/i.test(n) ? 'Spillway' : n;
const poolColor = n => /flood/i.test(n) ? '#d62728' : /normal|full/i.test(n) ? '#ffffff' : /bottom/i.test(n) ? '#8b5a2b' : '#ff9800';
const linesG = $('lines');
const legendBits = [];
CFG.pools.forEach(p => {
  if (p.elev < eBot || p.elev > eTop) return;
  const y = Y(p.elev), col = poolColor(p.name);
  el('line', {x1: axisX, y1: y, x2: damX, y2: y, stroke: col, 'stroke-width': 1.6, 'stroke-dasharray': '7 6', opacity: 0.9}, linesG);
  const t = el('text', {x: damX - 6, y: y - 5, 'text-anchor': 'end', 'font-size': 12 * fs, fill: col === '#ffffff' ? '#1b2a3a' : col,
              'font-weight': 700, 'paint-order': 'stroke', stroke: '#ffffffcc', 'stroke-width': 3}, linesG, `${C ? shortName(p.name) : p.name} ${p.elev}`);
});
const guideLine = el('line', {x1: axisX, x2: damX, stroke: '#2ca02c', 'stroke-width': 2, 'stroke-dasharray': '3 5'}, linesG);
const todayLine = el('line', {x1: axisX, x2: damX, stroke: '#ffe600', 'stroke-width': 2.5, opacity: 0}, linesG);
const todayTxt = el('text', {'font-size': 12 * fs, fill: '#8a7400', 'font-weight': 700, 'paint-order': 'stroke', stroke: '#ffffffcc', 'stroke-width': 3}, linesG, '');
// level marker on the axis
const marker = el('g', {}, ax);
el('path', {d: 'M0,0 L-12,-8 L-12,8 Z', fill: '#ff00ff'}, marker);

// ---------- headline text ----------
const hud = $('hudText');
const tTitle = el('text', {x: axisX + 12, y: 30 * (C ? 1.15 : 1), 'font-size': 22 * (C ? 1.2 : 1), 'font-weight': 800, fill: '#0b2540'}, hud, '');
const tSub = el('text', {x: axisX + 12, y: 30 * (C ? 1.15 : 1) + 24, 'font-size': 14 * (C ? 1.15 : 1), fill: '#123a5a', 'font-weight': 600}, hud, '');

$('legend').innerHTML =
  [`<span>🟨 today's level</span>`, `<span>🟪 projected level</span>`, `<span style="color:#d6609e">▒ likely range (10–90%)</span>`,
   `<span style="color:#2ca02c">┅ guide curve (Corps target)</span>`, `<span>┅ pool levels</span>`,
   CFG.dockGround != null ? `<span>🛟 dock floats above ${CFG.dockGround} ft</span>` : '',
   F.some(f => f.rain) ? `<span>🌧 forecast basin rain</span>` : ''].join(' ');

// ---------- state & animation ----------
const scrub = $('scrub'); scrub.max = F.length - 1;
let idx = 0, playing = false, lastStep = 0;
let shown = F[0].level, shownLo = F[0].lo, shownHi = F[0].hi, shownGuide = F[0].guide;
const STEP_MS = 1100;

function statusFor(f) {
  const dg = f.level - f.guide;
  if (f.level > CFG.normal + 0.5) return ['High — using flood storage', '#fde2c8', '#a14f00'];
  if (dg < -3) return ['Low — well below target', '#fff1c2', '#8a6200'];
  if (dg < -1) return ['A bit below target', '#fff7da', '#7a6200'];
  if (dg > 1.5) return ['Above target', '#dff2ff', '#0b4f86'];
  return ['Near target', '#dcf5e3', '#1d6b35'];
}

function setFrame(i, user) {
  idx = Math.max(0, Math.min(F.length - 1, i));
  scrub.value = idx;
  const f = F[idx];
  const d = f.level - F[0].level;
  tTitle.textContent = f.today ? `Today · ${f.level.toFixed(2)} ft` : `${C ? f.date.replace(/, \d{4}$/, '') : f.date} · ${f.level.toFixed(1)} ft`;
  tSub.textContent = f.today
    ? `${(f.level - CFG.normal >= 0 ? '+' : '')}${(f.level - CFG.normal).toFixed(1)} ft vs normal · target ${f.guide.toFixed(1)}`
    : `${C ? '' : f.label + ' · '}${(d >= 0 ? '+' : '')}${d.toFixed(1)} ft vs today · likely ${f.lo.toFixed(1)}–${f.hi.toFixed(1)}`;
  const [txt, bg, fg] = statusFor(f);
  const st = $('status'); st.textContent = txt; st.style.background = bg; st.style.color = fg;
  // water tint: greener when low, browner when in flood storage
  const low = f.level < f.guide - 3, high = f.level > CFG.normal + 0.5;
  $('w0').setAttribute('stop-color', high ? '#6e9fb8' : low ? '#5fae9e' : '#4aa3df');
  $('w1').setAttribute('stop-color', high ? '#3b4a52' : low ? '#1f5a52' : '#0b3d6e');
  if (user) stop();
}
function play() {
  if (idx >= F.length - 1) setFrame(0);
  playing = true; $('play').textContent = '⏸ Pause'; lastStep = performance.now();
}
function stop() { playing = false; $('play').textContent = '▶ Play'; }
$('play').onclick = () => playing ? stop() : play();
$('today').onclick = () => setFrame(0, true);
scrub.oninput = e => setFrame(+e.target.value, true);

const ease = (cur, tgt, k) => cur + (tgt - cur) * k;
const AMP = C ? 2.2 : 2.6;
const waveY = (x, t, yL) => yL + AMP * Math.sin(x * 0.035 + t * 1.6) + AMP * 0.6 * Math.sin(x * 0.081 - t * 2.3);
const waveSlope = (x, t) => AMP * (0.035 * Math.cos(x * 0.035 + t * 1.6) - 0.6 * 0.081 * Math.cos(x * 0.081 - t * 2.3));

// ---------- floating dock ----------
const DOCK = CFG.dockGround;                         // lakebed elevation under the dock (ft)
const DRAFT_PX = 7;                                  // how deep the floats sit in the water
const dockScale = C ? 1.15 : 1;
const dockX = shoreX(DOCK);                          // dock centre sits exactly on the grounding contour
const dockGroundY = Y(groundE(dockX));
const gx1 = shoreX(DOCK) - 6, gy1 = Y(groundE(shoreX(DOCK) - 6));
const anchorE = Math.max(CFG.normal + 3, DOCK + 6);   // gangway hinge on the bank, above normal pool
const ax0 = shoreX(anchorE), ay0 = Y(anchorE);
const groundAng = Math.atan2(Y(groundE(dockX + 30)) - Y(groundE(dockX - 30)), 60) * 180 / Math.PI;
let dockAng = groundAng, dockY = dockGroundY, floatMix = 0, dockXNow = dockX;
const HALF = 56 * dockScale;
$('gangHinge').setAttribute('cx', ax0); $('gangHinge').setAttribute('cy', ay0);
if (DOCK == null) { ['dock', 'gangway', 'gangRail', 'gangHinge', 'dockTag'].forEach(id => $(id).style.display = 'none'); }

let tPrev = performance.now();
function tick(now) {
  const dt = Math.min(0.05, (now - tPrev) / 1000); tPrev = now;
  const t = now / 1000;
  if (playing && now - lastStep > STEP_MS) {
    lastStep = now;
    if (idx < F.length - 1) setFrame(idx + 1); else stop();
  }
  const f = F[idx];
  const k = 1 - Math.pow(0.02, dt);     // smooth glide toward the target level
  shown = ease(shown, f.level, k); shownLo = ease(shownLo, f.lo, k); shownHi = ease(shownHi, f.hi, k);
  shownGuide = ease(shownGuide, f.guide, k);

  // water surface with two wave trains
  const yL = Y(shown), x0 = Math.max(shoreX(shown) - 4, 0), x1 = damX + 2;
  let path = `M${x0},${H} L${x0},${yL} `, shine = '';
  for (let x = x0; x <= x1; x += 8) {
    const y = waveY(x, t, yL);
    path += `L${x.toFixed(1)},${y.toFixed(1)} `;
    shine += (shine ? 'L' : 'M') + `${x.toFixed(1)},${(y + 5).toFixed(1)} `;
  }
  path += `L${x1},${H} Z`;
  $('waterPath').setAttribute('d', path);
  $('shine').setAttribute('d', shine);

  // likely-range band
  const band = $('band');
  const bTop = Y(shownHi), bBot = Y(shownLo);
  band.setAttribute('x', 0); band.setAttribute('width', damX);
  band.setAttribute('y', bTop); band.setAttribute('height', Math.max(0, bBot - bTop));
  band.setAttribute('opacity', f.today ? 0 : 0.28);

  // guide + today reference lines, axis marker
  guideLine.setAttribute('y1', Y(shownGuide)); guideLine.setAttribute('y2', Y(shownGuide));
  const yT = Y(F[0].level);
  todayLine.setAttribute('y1', yT); todayLine.setAttribute('y2', yT);
  todayLine.setAttribute('opacity', f.today ? 0 : 0.9);
  todayLine.setAttribute('x1', Math.max(shoreX(F[0].level), axisX));
  todayTxt.setAttribute('x', Math.max(shoreX(F[0].level), axisX) + 6); todayTxt.setAttribute('y', yT + 15 * fs);
  todayTxt.textContent = f.today ? '' : `today ${F[0].level.toFixed(1)}`;
  marker.setAttribute('transform', `translate(${axisX - 1},${yL})`);

  // floating dock: rests on the lakebed below its grounding level, floats above it
  if (DOCK != null) {
    const afloat = shown >= DOCK;                    // water at or above the grounding level lifts it
    // when floating, the dock swings out on its arms so it never sits over the bank
    const wantX = afloat ? Math.max(dockX, shoreX(shown) + HALF + 4) : dockX;
    dockXNow = ease(dockXNow, wantX, 1 - Math.pow(0.02, dt));
    const surfY = waveY(dockXNow, t, yL);
    const floatY = surfY + DRAFT_PX * dockScale;     // bottom of the floats when floating
    const groundHere = Y(groundE(dockXNow));
    floatMix = ease(floatMix, afloat ? 1 : 0, 1 - Math.pow(0.001, dt));
    dockY = afloat ? Math.min(floatY, groundHere) : ease(dockY, dockGroundY, 1 - Math.pow(0.0005, dt));
    const waveAng = Math.atan(waveSlope(dockXNow, t)) * 180 / Math.PI * 0.6;
    dockAng = floatMix * waveAng + (1 - floatMix) * groundAng;
    $('dock').setAttribute('transform', `translate(${dockXNow.toFixed(1)},${dockY.toFixed(1)}) rotate(${dockAng.toFixed(2)}) scale(${dockScale})`);
    // gangway from the bank hinge to the shore end of the dock deck
    const r = dockAng * Math.PI / 180, ex = -52 * dockScale, ey = -14 * dockScale;
    const gx = dockXNow + ex * Math.cos(r) - ey * Math.sin(r), gy = dockY + ex * Math.sin(r) + ey * Math.cos(r);
    const nx = -(gy - ay0), ny = gx - ax0, nl = Math.hypot(nx, ny) || 1, th = 2.5 * dockScale;
    $('gangway').setAttribute('d', `M${ax0},${ay0} L${gx.toFixed(1)},${gy.toFixed(1)} L${(gx + nx / nl * th).toFixed(1)},${(gy + ny / nl * th).toFixed(1)} L${(ax0 + nx / nl * th).toFixed(1)},${(ay0 + ny / nl * th).toFixed(1)} Z`);
    $('gangRail').setAttribute('x1', ax0); $('gangRail').setAttribute('y1', ay0 - 12 * dockScale);
    $('gangRail').setAttribute('x2', gx.toFixed(1)); $('gangRail').setAttribute('y2', (gy - 12 * dockScale).toFixed(1));
    // status tag above the dock
    const tag = $('dockTag'), txt = tag.querySelector('text'), rect = tag.querySelector('rect');
    const label = afloat ? `⚓ Dock floating` : (C ? `⛔ Dock aground (floats at ${DOCK})` : `⛔ Dock on the bottom (floats at ${DOCK} ft)`);
    if (txt.textContent !== label) {
      txt.textContent = label; txt.setAttribute('font-size', 12.5 * fs);
      txt.setAttribute('fill', afloat ? '#1d6b35' : '#a14f00');
      const w = txt.getComputedTextLength() + 16; rect.setAttribute('width', w); rect.setAttribute('x', -w / 2); rect.setAttribute('y', -16 * fs);
      txt.setAttribute('x', -w / 2 + 8); txt.setAttribute('y', -16 * fs + 15.5 * fs - 1);
      rect.setAttribute('height', 22 * fs);
    }
    const tx = Math.min(Math.max(dockXNow, 150 * fs), W - 160 * fs);
    tag.setAttribute('transform', `translate(${tx.toFixed(1)},${(Math.min(dockY, dockGroundY) - 48 * dockScale).toFixed(1)})`);
  }

  // clouds drift; rain falls when the forecast for that week is wet
  clouds.forEach(c => { c.x += c.v * dt; if (c.x > W + 80) c.x = -80; c.g.setAttribute('transform', `translate(${c.x},${c.y})`); });
  const rain = f.rain ?? 0;
  const nDrops = Math.min(drops.length, Math.round(rain * 40));
  drops.forEach((d, i) => {
    if (i >= nDrops) { d.l.setAttribute('opacity', 0); return; }
    d.y += d.v * dt; d.x -= d.v * dt * 0.15;
    if (d.y > Y(groundE(d.x)) || d.y > H) { d.y = 50 + Math.random() * 30; d.x = Math.random() * (W + 60); }
    d.l.setAttribute('opacity', 1);
    d.l.setAttribute('x1', d.x); d.l.setAttribute('y1', d.y); d.l.setAttribute('x2', d.x - 3); d.l.setAttribute('y2', d.y + 11);
  });
  $('sun').setAttribute('opacity', rain > 0.6 ? 0.25 : 0.95);
  requestAnimationFrame(tick);
}
setFrame(0);
requestAnimationFrame(tick);
// pause when scrolled off screen (saves battery on phones)
if ('IntersectionObserver' in window) new IntersectionObserver(es => { if (!es[0].isIntersecting) stop(); }).observe(svg);
</script></body></html>
"""

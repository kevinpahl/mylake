"""
Reservoir status panel for the main page.

A clean, dashboard-style panel (no cartoon graphics):
  * a vertical reservoir gauge showing the pool zones (flood storage, conservation pool),
    the water level, the projection's likely range, the guide-curve target and your dock's
    float level;
  * four status readouts for the selected date;
  * a timeline of the last 60 days plus the projection. Press Play to step through the
    projected weeks (the gauge animates to each one), or tap / drag on the timeline.

Plain SVG + JavaScript, embedded with st.components.v1.html. No extra libraries.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd


def build_frames(current, current_time, proj, guide_fn, rain_by_week=None, step_days=7):
    """Weekly frames: today, then every `step_days` of the projection."""
    frames = [{"label": "Today", "date": current_time.strftime("%b %d, %Y"), "t": _ms(current_time.normalize()),
               "level": round(current, 2), "lo": round(current, 2), "hi": round(current, 2),
               "guide": round(guide_fn(pd.Timestamp(current_time.date())), 2),
               "rain": (rain_by_week or {}).get(0), "today": True}]
    if proj is not None and len(proj):
        for k, d in enumerate(proj.index[step_days - 1::step_days], start=1):
            r = proj.loc[d]
            frames.append({
                "label": f"Week {k}", "date": d.strftime("%b %d, %Y"), "t": _ms(d),
                "level": round(float(r["p50"]), 2),
                "lo": round(float(r.get("p10", r["p50"])), 2), "hi": round(float(r.get("p90", r["p50"])), 2),
                "guide": round(guide_fn(d), 2), "rain": (rain_by_week or {}).get(k), "today": False,
            })
    return frames


def build_series(level: pd.Series, proj, guide_fn, history_days=60):
    """Daily series for the timeline: observed history + projection + guide curve."""
    hist = level.dropna()
    hist = hist[hist.index >= hist.index.max() - pd.Timedelta(days=history_days)]
    idx = hist.index
    if proj is not None and len(proj):
        idx = idx.union(proj.index)
    out = {"t": [_ms(d) for d in idx],
           "obs": [_r(hist.get(d)) for d in idx],
           "p50": [_r(proj["p50"].get(d)) if proj is not None else None for d in idx],
           "p10": [_r(proj["p10"].get(d)) if proj is not None and "p10" in proj else None for d in idx],
           "p90": [_r(proj["p90"].get(d)) if proj is not None and "p90" in proj else None for d in idx],
           "guide": [round(guide_fn(d), 2) for d in idx]}
    return out


def _ms(ts):
    return int(pd.Timestamp(ts).tz_localize(None).value // 1_000_000) if pd.Timestamp(ts).tzinfo else int(pd.Timestamp(ts).value // 1_000_000)


def _r(v):
    return None if v is None or (isinstance(v, float) and np.isnan(v)) else round(float(v), 2)


def lake_animation_html(lake, frames, compact=False, dock_ft=None, series=None):
    pools = [{"name": k, "elev": float(v)} for k, v in lake["pools"].items() if v is not None]
    cfg = {
        "name": lake["short"],
        "datum": lake.get("datum", ""),
        "normal": float(lake["normal_pool"]),
        "flood": float(lake.get("flood_top") or lake["normal_pool"] + 10),
        "minPool": float(lake["min_pool"]) if lake.get("min_pool") else None,
        "pools": pools,
        "frames": frames,
        "series": series or {"t": []},
        "compact": bool(compact),
        "dock": float(dock_ft) if dock_ft is not None else None,
    }
    return _TEMPLATE.replace("__CFG__", json.dumps(cfg))


_TEMPLATE = r"""
<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width, initial-scale=1">
<style>
  :root {
    --bg:#ffffff; --panel:#f8fafc; --line:#e2e8f0; --ink:#0f2a44; --muted:#64748b; --faint:#94a3b8;
    --water:#2563a8; --water2:#1d4f86; --band:#7fb0e0; --guide:#15803d; --dock:#b45309; --flood:#f6ead7;
    --cons:#e8f0f8; --dead:#eef0f3; --obs:#0f2a44; --accent:#2563eb;
  }
  @media (prefers-color-scheme: dark) {
    :root { --bg:#0e1117; --panel:#161b24; --line:#2a3342; --ink:#e6edf5; --muted:#9aa8b8; --faint:#6b7a8c;
      --flood:#3a3022; --cons:#17263a; --dead:#1c2230; --obs:#e6edf5; }
  }
  * { box-sizing:border-box; }
  html,body { margin:0; background:transparent; color:var(--ink);
    font-family:"Source Sans Pro", Inter, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; }
  .card { border:1px solid var(--line); border-radius:12px; background:var(--bg); padding:14px 16px 12px; }
  .head { display:flex; align-items:baseline; justify-content:space-between; gap:10px; flex-wrap:wrap; margin-bottom:10px; }
  .title { font-size:13px; letter-spacing:.06em; text-transform:uppercase; color:var(--muted); font-weight:700; }
  .when { font-size:20px; font-weight:700; }
  .pill { font-size:13px; font-weight:700; padding:4px 10px; border-radius:999px; white-space:nowrap; }
  .grid { display:grid; grid-template-columns: 220px 1fr; gap:16px; align-items:stretch; }
  .gauge { background:var(--panel); border:1px solid var(--line); border-radius:10px; padding:6px 4px; }
  .right { display:flex; flex-direction:column; gap:12px; min-width:0; }
  .kpis { display:grid; grid-template-columns: repeat(4, minmax(0,1fr)); gap:10px; }
  .kpi { background:var(--panel); border:1px solid var(--line); border-radius:10px; padding:10px 12px; min-width:0; }
  .kpi .k { font-size:12px; color:var(--muted); font-weight:600; }
  .kpi .v { font-size:22px; font-weight:700; margin-top:2px; white-space:nowrap; font-variant-numeric:tabular-nums; }
  .kpi .s { font-size:12px; color:var(--muted); margin-top:2px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  .pos { color:#15803d; } .neg { color:#b91c1c; } .warn { color:#b45309; }
  .tl { background:var(--panel); border:1px solid var(--line); border-radius:10px; padding:4px 6px 0; }
  .tl svg { touch-action:none; cursor:crosshair; }
  svg { display:block; width:100%; height:auto; }
  svg text { fill:var(--muted); font-size:11px; font-variant-numeric:tabular-nums; }
  .ctrl { display:flex; align-items:center; gap:8px; margin-top:10px; flex-wrap:wrap; }
  .btn { height:40px; min-width:40px; padding:0 14px; border-radius:8px; border:1px solid var(--line); background:var(--bg);
         color:var(--ink); font-size:14px; font-weight:600; cursor:pointer; }
  .btn.primary { background:var(--accent); border-color:var(--accent); color:#fff; min-width:92px; }
  .btn:focus-visible { outline:2px solid var(--accent); outline-offset:2px; }
  .meta { font-size:12px; color:var(--muted); margin-left:auto; }
  .legend { display:flex; flex-wrap:wrap; gap:4px 14px; font-size:12px; color:var(--muted); margin-top:8px; }
  .sw { display:inline-block; width:18px; height:0; border-top:2px solid; vertical-align:middle; margin-right:5px; }
  .sw.box { height:10px; border:0; border-radius:2px; }
  @media (max-width: 760px) {
    .card { padding:10px 10px 8px; }
    .grid { grid-template-columns: 42% 1fr; gap:10px; }
    .kpis { grid-template-columns: 1fr; gap:6px; }
    .kpi { padding:7px 9px; }
    .kpi .v { font-size:18px; }
    .tlwrap { grid-column: 1 / -1; }
    .when { font-size:17px; }
    .meta { margin-left:0; width:100%; }
  }
</style></head><body>
<div class="card">
  <div class="head">
    <div><div class="title" id="ttl"></div><div class="when" id="when"></div></div>
    <span class="pill" id="pill"></span>
  </div>
  <div class="grid" id="grid">
    <div class="gauge"><svg id="gauge" viewBox="0 0 220 400" role="img" aria-label="Reservoir gauge"></svg></div>
    <div class="right" id="right">
      <div class="kpis">
        <div class="kpi"><div class="k">Lake level</div><div class="v" id="k1"></div><div class="s" id="k1s"></div></div>
        <div class="kpi"><div class="k">Change from today</div><div class="v" id="k2"></div><div class="s" id="k2s"></div></div>
        <div class="kpi"><div class="k">Versus guide curve</div><div class="v" id="k3"></div><div class="s" id="k3s"></div></div>
        <div class="kpi"><div class="k" id="k4k">Your dock</div><div class="v" id="k4"></div><div class="s" id="k4s"></div></div>
      </div>
      <div class="tl tlwrap" id="tlbox"><svg id="tl" role="img" aria-label="Level timeline"></svg></div>
    </div>
  </div>
  <div class="ctrl">
    <button class="btn" id="prev" aria-label="Previous week">‹</button>
    <button class="btn primary" id="play">▶ Play</button>
    <button class="btn" id="next" aria-label="Next week">›</button>
    <button class="btn" id="today">Today</button>
    <span class="meta" id="meta"></span>
  </div>
  <div class="legend" id="legend"></div>
</div>
<script>
const CFG = __CFG__, F = CFG.frames, S = CFG.series, NS = 'http://www.w3.org/2000/svg';
const $ = id => document.getElementById(id);
function el(tag, a, p, txt) { const e = document.createElementNS(NS, tag); for (const k in a) e.setAttribute(k, a[k]);
  if (txt !== undefined) e.textContent = txt; if (p) p.appendChild(e); return e; }
const css = v => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const fmt = (v, d = 1) => (v >= 0 ? '+' : '−') + Math.abs(v).toFixed(d);
$('ttl').textContent = `${CFG.name} · reservoir status`;

// On narrow screens move the timeline below gauge + readouts so it gets full width
if (window.innerWidth <= 760) { $('grid').appendChild($('tlbox')); }

// ======================= GAUGE =======================
const G = $('gauge');
const gTop = Math.max(CFG.flood, ...F.map(f => f.hi)) + 2;
const gBot = Math.min(CFG.minPool ?? CFG.normal - 25, ...F.map(f => f.lo), CFG.dock ?? 1e9) - 3;
const TX = 58, TW = 64, TY0 = 14, TY1 = 386;          // tank box
const gy = e => TY1 - (e - gBot) / (gTop - gBot) * (TY1 - TY0);
// zones
const zone = (e0, e1, fill, label) => {
  const y0 = gy(Math.min(e1, gTop)), y1 = gy(Math.max(e0, gBot));
  if (y1 <= y0) return;
  el('rect', {x: TX, y: y0, width: TW, height: y1 - y0, fill}, G);
  if (label && y1 - y0 > 34) el('text', {x: TX + TW / 2, y: (y0 + y1) / 2, 'text-anchor': 'middle', 'font-size': 9.5,
     transform: `rotate(-90 ${TX + TW / 2} ${(y0 + y1) / 2})`, style: 'letter-spacing:.08em', opacity: .9}, G, label.toUpperCase());
};
zone(CFG.normal, CFG.flood, css('--flood'), 'Flood storage');
zone(CFG.minPool ?? gBot, CFG.normal, css('--cons'), 'Conservation');
if (CFG.minPool) zone(gBot, CFG.minPool, css('--dead'), '');
// water + uncertainty band (clipped to tank)
const defs = el('defs', {}, G);
const cp = el('clipPath', {id: 'tank'}, defs); el('rect', {x: TX, y: TY0, width: TW, height: TY1 - TY0}, cp);
const pat = el('pattern', {id: 'hatch', width: 6, height: 6, patternUnits: 'userSpaceOnUse', patternTransform: 'rotate(45)'}, defs);
el('rect', {width: 6, height: 6, fill: css('--band'), opacity: .35}, pat);
el('line', {x1: 0, y1: 0, x2: 0, y2: 6, stroke: css('--water'), 'stroke-width': 2, opacity: .45}, pat);
const grad = el('linearGradient', {id: 'wg', x1: 0, y1: 0, x2: 0, y2: 1}, defs);
el('stop', {offset: 0, 'stop-color': css('--water')}, grad); el('stop', {offset: 1, 'stop-color': css('--water2')}, grad);
const gq = el('g', {'clip-path': 'url(#tank)'}, G);
const water = el('rect', {x: TX, width: TW, fill: 'url(#wg)'}, gq);
const surf = el('line', {x1: TX, x2: TX + TW, stroke: '#ffffff', 'stroke-opacity': .55, 'stroke-width': 1.5}, gq);
const band = el('rect', {x: TX, width: TW, fill: 'url(#hatch)'}, gq);
el('rect', {x: TX, y: TY0, width: TW, height: TY1 - TY0, fill: 'none', stroke: css('--faint'), 'stroke-width': 1}, G);
// scale
const span = gTop - gBot, step = span > 40 ? 10 : 5;
for (let e = Math.ceil(gBot / step) * step; e <= gTop; e += step) {
  el('line', {x1: TX - 5, x2: TX, y1: gy(e), y2: gy(e), stroke: css('--faint')}, G);
  el('text', {x: TX - 8, y: gy(e) + 3.5, 'text-anchor': 'end'}, G, e);
}
for (let e = Math.ceil(gBot); e <= gTop; e++) if (e % step) el('line', {x1: TX - 2.5, x2: TX, y1: gy(e), y2: gy(e), stroke: css('--line')}, G);
// right-hand markers (positions updated per frame; labels de-overlapped)
const MK = {};
function marker(id, color, dash, bold) {
  const line = el('line', {x1: TX, x2: TX + TW + 4, stroke: color, 'stroke-width': bold ? 2.2 : 1.4, 'stroke-dasharray': dash || ''}, G);
  const lead = el('line', {stroke: color, 'stroke-width': 1, opacity: .7}, G);
  const txt = el('text', {x: TX + TW + 10, style: `fill:${color};font-weight:${bold ? 700 : 600}`, 'font-size': 11}, G);
  MK[id] = {line, lead, txt};
}
marker('normal', css('--muted'), '4 3'); marker('flood', '#b91c1c', '4 3');
marker('guide', css('--guide'), '2 3'); if (CFG.dock != null) marker('dock', css('--dock'), '6 3');
marker('today', css('--faint'), ''); marker('level', css('--ink'), '', true);
function placeMarkers(items) {        // items: [{id, e, text}]
  const vis = items.filter(i => i.e >= gBot && i.e <= gTop).map(i => ({...i, y: gy(i.e)})).sort((a, b) => a.y - b.y);
  vis.forEach((v, i) => v.ly = i ? Math.max(v.y, vis[i - 1].ly + 13) : Math.max(v.y, TY0 + 6));
  const over = vis.length ? Math.max(0, vis[vis.length - 1].ly - (TY1 - 2)) : 0;
  vis.forEach(v => v.ly -= over);
  Object.keys(MK).forEach(k => { const m = MK[k]; [m.line, m.lead, m.txt].forEach(n => n.style.display = 'none'); });
  vis.forEach(v => { const m = MK[v.id]; [m.line, m.lead, m.txt].forEach(n => n.style.display = '');
    m.line.setAttribute('y1', v.y); m.line.setAttribute('y2', v.y);
    m.lead.setAttribute('x1', TX + TW + 4); m.lead.setAttribute('y1', v.y); m.lead.setAttribute('x2', TX + TW + 9); m.lead.setAttribute('y2', v.ly);
    m.txt.setAttribute('y', v.ly + 3.8); m.txt.textContent = v.text; });
}

// ======================= TIMELINE =======================
const TL = $('tl'), narrow = window.innerWidth <= 760;
const VW = narrow ? 600 : 760, VH = narrow ? 250 : 230, ml = 40, mr = 12, mt = 10, mb = 24;
TL.setAttribute('viewBox', `0 0 ${VW} ${VH}`);
const T = S.t, n = T.length;
const vals = [].concat(S.obs, S.p10, S.p90, S.p50).filter(v => v != null);
if (CFG.dock != null) vals.push(CFG.dock);
let yMin = Math.min(...vals), yMax = Math.max(...vals);
const gVals = S.guide.filter(v => v != null); yMin = Math.min(yMin, ...gVals); yMax = Math.max(yMax, ...gVals);
if (CFG.normal <= yMax + 4 && CFG.normal >= yMin - 4) { yMin = Math.min(yMin, CFG.normal); yMax = Math.max(yMax, CFG.normal); }
const pad = Math.max(0.6, (yMax - yMin) * 0.08); yMin -= pad; yMax += pad;
const t0 = T[0], t1 = T[n - 1];
const tx = t => ml + (t - t0) / (t1 - t0 || 1) * (VW - ml - mr);
const ty = v => mt + (yMax - v) / (yMax - yMin) * (VH - mt - mb);
// grid + axes
const yStep = (yMax - yMin) > 16 ? 5 : (yMax - yMin) > 6 ? 2 : 1;
for (let v = Math.ceil(yMin / yStep) * yStep; v <= yMax; v += yStep) {
  el('line', {x1: ml, x2: VW - mr, y1: ty(v), y2: ty(v), stroke: css('--line')}, TL);
  el('text', {x: ml - 6, y: ty(v) + 3.5, 'text-anchor': 'end'}, TL, v);
}
const d0 = new Date(t0); d0.setDate(1); d0.setMonth(d0.getMonth() + 1);
for (let d = d0; d.getTime() <= t1; d.setMonth(d.getMonth() + 1)) {
  const x = tx(d.getTime());
  el('line', {x1: x, x2: x, y1: mt, y2: VH - mb, stroke: css('--line')}, TL);
  el('text', {x: x + 3, y: VH - 8}, TL, d.toLocaleString('en-US', {month: 'short'}) + (d.getMonth() === 0 ? ` ${d.getFullYear()}` : ''));
}
const path = key => { let p = '', on = false; T.forEach((t, i) => { const v = S[key][i];
  if (v == null) { on = false; return; } p += (on ? 'L' : 'M') + tx(t).toFixed(1) + ',' + ty(v).toFixed(1); on = true; }); return p; };
// band
let bTop = '', bBot = [];
T.forEach((t, i) => { if (S.p10[i] != null && S.p90[i] != null) { bTop += (bTop ? 'L' : 'M') + tx(t).toFixed(1) + ',' + ty(S.p90[i]).toFixed(1);
  bBot.push(tx(t).toFixed(1) + ',' + ty(S.p10[i]).toFixed(1)); } });
if (bTop) el('path', {d: bTop + 'L' + bBot.reverse().join('L') + 'Z', fill: css('--band'), opacity: .35}, TL);
const hline = (v, color, dash, label) => { if (v == null || v < yMin || v > yMax) return;
  el('line', {x1: ml, x2: VW - mr, y1: ty(v), y2: ty(v), stroke: color, 'stroke-dasharray': dash, 'stroke-width': 1.3}, TL);
  el('text', {x: VW - mr - 4, y: ty(v) - 4, 'text-anchor': 'end', style: `fill:${color};font-weight:600`}, TL, label); };
hline(CFG.normal, css('--muted'), '4 3', `Normal pool ${CFG.normal}`);
if (CFG.dock != null) hline(CFG.dock, css('--dock'), '6 3', `Dock floats ${CFG.dock}`);
el('path', {d: path('guide'), fill: 'none', stroke: css('--guide'), 'stroke-width': 1.4, 'stroke-dasharray': '2 3'}, TL);
el('path', {d: path('p50'), fill: 'none', stroke: css('--water'), 'stroke-width': 2.2}, TL);
el('path', {d: path('obs'), fill: 'none', stroke: css('--obs'), 'stroke-width': 2.2}, TL);
const xNow = tx(F[0].t);
el('line', {x1: xNow, x2: xNow, y1: mt, y2: VH - mb, stroke: css('--faint'), 'stroke-width': 1}, TL);
el('text', {x: xNow + 4, y: mt + 10, style: 'font-weight:600'}, TL, 'Today');
// weekly ticks + cursor
F.forEach(f => el('circle', {cx: tx(f.t), cy: VH - mb, r: 2.2, fill: css('--faint')}, TL));
const cur = el('line', {y1: mt, y2: VH - mb, stroke: css('--accent'), 'stroke-width': 1.5}, TL);
const dot = el('circle', {r: 5, fill: css('--accent'), stroke: '#fff', 'stroke-width': 2}, TL);
const rng = el('line', {stroke: css('--accent'), 'stroke-width': 3, opacity: .35, 'stroke-linecap': 'round'}, TL);
function pickAt(evt) {
  const r = TL.getBoundingClientRect(), x = (evt.clientX - r.left) / r.width * VW;
  let best = 0, bd = 1e9; F.forEach((f, i) => { const d = Math.abs(tx(f.t) - x); if (d < bd) { bd = d; best = i; } });
  setFrame(best, true);
}
let dragging = false;
TL.addEventListener('pointerdown', e => { dragging = true; TL.setPointerCapture(e.pointerId); pickAt(e); });
TL.addEventListener('pointermove', e => { if (dragging) pickAt(e); });
TL.addEventListener('pointerup', () => dragging = false);

// legend
$('legend').innerHTML = [
  `<span><span class="sw" style="border-color:${css('--obs')}"></span>Observed</span>`,
  `<span><span class="sw" style="border-color:${css('--water')}"></span>Projected (median)</span>`,
  `<span><span class="sw box" style="background:${css('--band')};opacity:.6"></span>Likely range (10–90%)</span>`,
  `<span><span class="sw" style="border-color:${css('--guide')};border-top-style:dotted"></span>Guide curve (Corps target)</span>`,
  CFG.dock != null ? `<span><span class="sw" style="border-color:${css('--dock')};border-top-style:dashed"></span>Dock float level</span>` : ''
].join('');

// ======================= STATE =======================
let idx = 0, playing = false, timer = null;
let shown = F[0].level, sLo = F[0].lo, sHi = F[0].hi;
function status(f) {
  const dg = f.level - f.guide;
  if (f.level > CFG.normal + 0.5) return ['In flood storage', '#fde8d4', '#9a3412'];
  if (dg < -3) return ['Well below target', '#fef3c7', '#92400e'];
  if (dg < -1) return ['Below target', '#fef9e6', '#854d0e'];
  if (dg > 1.5) return ['Above target', '#e0efff', '#1e40af'];
  return ['Near target', '#dcfce7', '#166534'];
}
function setFrame(i, user) {
  idx = Math.max(0, Math.min(F.length - 1, i));
  const f = F[idx], f0 = F[0], d = f.level - f0.level, dg = f.level - f.guide;
  $('when').textContent = f.today ? `Today · ${f.date}` : `${f.label} · ${f.date}`;
  const [pt, pbg, pfg] = status(f); const P = $('pill'); P.textContent = pt; P.style.background = pbg; P.style.color = pfg;
  $('k1').textContent = `${f.level.toFixed(f.today ? 2 : 1)} ft`;
  $('k1s').textContent = f.today ? `${fmt(f.level - CFG.normal)} ft vs normal pool` : `Likely ${f.lo.toFixed(1)} – ${f.hi.toFixed(1)} ft`;
  $('k2').textContent = f.today ? '—' : `${fmt(d)} ft`; $('k2').className = 'v ' + (f.today ? '' : d >= 0 ? 'pos' : 'neg');
  $('k2s').textContent = f.today ? 'Select a week to compare' : `from ${f0.level.toFixed(1)} ft today`;
  $('k3').textContent = `${fmt(dg)} ft`; $('k3').className = 'v ' + (Math.abs(dg) <= 1.5 ? '' : dg < 0 ? 'warn' : '');
  $('k3s').textContent = `Target ${f.guide.toFixed(1)} ft`;
  if (CFG.dock != null) {
    const m = f.level - CFG.dock;
    $('k4').textContent = m >= 0 ? 'Floating' : 'Aground'; $('k4').className = 'v ' + (m >= 0 ? 'pos' : 'neg');
    $('k4s').textContent = m >= 0 ? `${m.toFixed(1)} ft above ${CFG.dock}` : `Needs ${(-m).toFixed(1)} ft to float`;
  } else {
    $('k4k').textContent = 'Versus normal pool'; $('k4').textContent = `${fmt(f.level - CFG.normal)} ft`; $('k4s').textContent = `Normal ${CFG.normal} ft`;
  }
  $('meta').textContent = (f.rain != null ? `Basin rain forecast that week: ${f.rain.toFixed(2)} in · ` : '') + `Elevations in ft ${CFG.datum}`;
  // timeline cursor
  const x = tx(f.t); cur.setAttribute('x1', x); cur.setAttribute('x2', x);
  dot.setAttribute('cx', x); dot.setAttribute('cy', ty(f.level));
  rng.setAttribute('x1', x); rng.setAttribute('x2', x); rng.setAttribute('y1', ty(f.hi)); rng.setAttribute('y2', ty(f.lo));
  rng.style.display = f.today ? 'none' : '';
  if (user) stop();
}
function frameStep() { if (idx < F.length - 1) setFrame(idx + 1); else stop(); }
function play() { if (idx >= F.length - 1) setFrame(0); playing = true; $('play').textContent = '❚❚ Pause'; timer = setInterval(frameStep, 900); }
function stop() { playing = false; $('play').textContent = '▶ Play'; clearInterval(timer); }
$('play').onclick = () => playing ? stop() : play();
$('prev').onclick = () => setFrame(idx - 1, true);
$('next').onclick = () => setFrame(idx + 1, true);
$('today').onclick = () => setFrame(0, true);
document.addEventListener('keydown', e => { if (e.key === 'ArrowRight') setFrame(idx + 1, true); if (e.key === 'ArrowLeft') setFrame(idx - 1, true); });

// smooth gauge motion
let tPrev = performance.now();
function tick(now) {
  const dt = Math.min(.05, (now - tPrev) / 1000); tPrev = now;
  const f = F[idx], k = 1 - Math.pow(.004, dt);
  shown += (f.level - shown) * k; sLo += (f.lo - sLo) * k; sHi += (f.hi - sHi) * k;
  const y = gy(shown);
  water.setAttribute('y', y); water.setAttribute('height', Math.max(0, TY1 - y));
  surf.setAttribute('y1', y); surf.setAttribute('y2', y);
  band.setAttribute('y', gy(sHi)); band.setAttribute('height', Math.max(0, gy(sLo) - gy(sHi)));
  band.style.display = f.today ? 'none' : '';
  const items = [
    {id: 'level', e: shown, text: `${shown.toFixed(1)}`},
    {id: 'guide', e: f.guide, text: `Guide ${f.guide.toFixed(1)}`},
    {id: 'normal', e: CFG.normal, text: `Normal ${CFG.normal}`},
    {id: 'flood', e: CFG.flood, text: `Flood ${CFG.flood}`},
  ];
  if (CFG.dock != null) items.push({id: 'dock', e: CFG.dock, text: `Dock ${CFG.dock}`});
  if (!f.today) items.push({id: 'today', e: F[0].level, text: `Today ${F[0].level.toFixed(1)}`});
  placeMarkers(items);
  requestAnimationFrame(tick);
}
setFrame(0);
requestAnimationFrame(tick);
if ('IntersectionObserver' in window) new IntersectionObserver(es => { if (!es[0].isIntersecting) stop(); }).observe(document.body);
</script></body></html>
"""

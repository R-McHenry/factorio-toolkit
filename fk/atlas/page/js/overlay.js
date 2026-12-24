// Words and marks over the map: coordinates, block names, module frames, net ends, findings and the selection.
import { state } from './state.js';
import { clamp, css, mix, pretty, rate } from './util.js';
import { GOOD, BAD, WARN } from './palette.js';

const FONT = '"Bahnschrift", "DIN Alternate", "Segoe UI", sans-serif';
const INK = '#eef1f3', DIM = 'rgba(190,200,207,.75)';

export function drawOverlay(V, app) {
  const c = V.cx, k = V.ratio, z = state.view.z;
  c.setTransform(k, 0, 0, k, 0, 0); c.clearRect(0, 0, V.w, V.h);
  c.lineJoin = 'round';
  rulers(V, c, z);
  const L = state.layers;
  V.framed = new Set(); if (L.frames) frames(V, app, c, z);
  if (L.left) leftOut(V, app, c, z);
  if (L.areas && state.area === 'supply') dark(V, app, c, z);
  if (L.ports) ports(V, app, c, z);
  V.labels = L.labels ? names(V, app, c, z) : [];
  V.marks = [];
  if (app.lit) ends(V, app, c, z);
  if (L.findings) findings(V, app, c, z);
  chosen(V, app, c, z);
}

function halo(c, text, x, y, fill, w = 3) { c.strokeStyle = 'rgba(12,15,17,.88)'; c.lineWidth = w; c.strokeText(text, x, y); c.fillStyle = fill; c.fillText(text, x, y); }

function rulers(V, c, z) {
  const step = [1, 2, 5, 10, 20, 50, 100, 200, 500].find(s => s * z >= 84) || 1000, x0 = Math.floor(V.wx(0) / step) * step, y0 = Math.floor(V.wy(0) / step) * step, i = V.inset;
  c.strokeStyle = 'rgba(160,175,185,.055)'; c.lineWidth = 1; c.beginPath();
  for (let x = x0; V.sx(x) < V.w; x += step) { const X = Math.round(V.sx(x)) + .5; c.moveTo(X, 0); c.lineTo(X, V.h); }
  for (let y = y0; V.sy(y) < V.h; y += step) { const Y = Math.round(V.sy(y)) + .5; c.moveTo(0, Y); c.lineTo(V.w, Y); }
  c.stroke();
  c.font = `400 10.5px ${FONT}`; c.fillStyle = 'rgba(160,172,180,.6)'; c.textAlign = 'center'; c.textBaseline = 'top';
  for (let x = x0; V.sx(x) < V.w - i.r - 20; x += step) if (V.sx(x) > i.l + 34) c.fillText(x, V.sx(x), i.t + 5);
  c.textAlign = 'left'; c.textBaseline = 'middle';
  for (let y = y0; V.sy(y) < V.h - i.b - 8; y += step) if (V.sy(y) > i.t + 22) c.fillText(y, i.l + 6, V.sy(y));
}

/** Names of blocks, biggest first, leaving out what would lie over another. */
function names(V, app, c, z) {
  if (z > 11) return [];
  const t = state.t ?? Infinity, out = [], fade = clamp((11 - z) / 3, 0, 1);
  c.textAlign = 'center'; c.textBaseline = 'middle';
  const near = app.places.filter(p => p.first <= t && !V.framed.has(p.sel.block + '~' + p.sel.path) && V.sx(p.box[2]) > 0 && V.sx(p.box[0]) < V.w && V.sy(p.box[3]) > 0 && V.sy(p.box[1]) < V.h);
  for (const p of near.sort((a, b) => b.weight - a.weight)) {
    const size = clamp(9.5 + Math.log2(p.weight * Math.max(z, .7)) * .55, 10.5, 17), x = V.sx(p.x), y = V.sy(p.y);
    c.font = `600 ${size}px ${FONT}`;
    const w = c.measureText(p.label).width / 2 + 5, h = size * .62 + 2, b = { x0: x - w, x1: x + w, y0: y - h, y1: y + h, i: p.i };
    if (out.some(o => o.x0 < b.x1 && o.x1 > b.x0 && o.y0 < b.y1 && o.y1 > b.y0)) continue;
    out.push(b); if (out.length > 160) break;
    const on = V.hoverPlace === p.i;
    c.globalAlpha = !on && (app.lit || (state.since !== null && p.first <= state.since)) ? fade * .45 : fade;
    c.fillStyle = 'rgba(14,17,19,.62)'; c.beginPath(); c.roundRect(b.x0, b.y0, b.x1 - b.x0, b.y1 - b.y0, 3); c.fill();
    c.fillStyle = on ? '#fff' : css(mix(p.color, [255, 255, 255], .55)); c.fillText(p.label, x, y + .5);
    const news = app.newsOf?.(p); if (news === 'bad' || news === 'warn') { c.fillStyle = css(news === 'bad' ? BAD : WARN); c.beginPath(); c.arc(b.x1, b.y0 + 2, 3.5, 0, 7); c.fill(); }
  }
  c.globalAlpha = 1;
  return out;
}

/** Module frames: the levels of the tree whose boxes have a fair size on the screen. */
function frames(V, app, c, z) {
  if (z < (app.s.blocks.size > 3 ? 3.2 : 1.5)) return;
  const taken = []; c.textAlign = 'left'; c.textBaseline = 'alphabetic'; c.font = `500 11px ${FONT}`;
  for (const b of app.s.works) {
    if (b.state !== 'here') continue;
    const go = (i, depth) => {
      const x = b.boxes[i]; if (!x || (state.t !== null && b.firstAt(i) > state.t)) return;
      const X0 = V.sx(x[0]), Y0 = V.sy(x[1]), X1 = V.sx(x[2] + 1), Y1 = V.sy(x[3] + 1), w = X1 - X0, h = Y1 - Y0;
      if (X1 < 0 || Y1 < 0 || X0 > V.w || Y0 > V.h || Math.max(w, h) < 26) return;
      if (b.inst[i].kind !== 'literal' && w < V.w * 2.2 && b.total[i] > 1) {
        const a = clamp((Math.max(w, h) - 26) / 60, 0, 1) * clamp(2.4 - Math.max(w / V.w, h / V.h) * 1.3, .15, 1) * (app.lit ? .5 : 1);
        c.strokeStyle = `rgba(214,222,228,${.26 * a})`; c.lineWidth = 1; c.setLineDash(b.inst[i].kind === 'stack' ? [2, 3] : []); c.strokeRect(Math.round(X0) + .5, Math.round(Y0) + .5, Math.round(w) - 1, Math.round(h) - 1);
        const cell = /\/\d+$/.test(b.inst[i].path), label = b.inst[i].path.split('/').slice(cell ? -2 : -1).join('/'), of = b.inst[i].of && w > 130 && !cell ? '  ' + b.inst[i].of : '', lw = c.measureText(label + of).width;
        const lx = Math.max(X0 + 4, V.inset.l + 30), ly = Y0 - 4;
        if (w > lw * .55 && h > (cell ? 74 : 24) && lx < X1 && a > .3 && !taken.some(t => t[0] < lx + lw + 4 && t[2] > lx - 4 && t[1] < ly + 3 && t[3] > ly - 11)) { taken.push([lx, ly - 11, lx + lw, ly + 3]); for (const q of b.blocks) V.framed.add(q.id + '~' + b.inst[i].path); c.globalAlpha = a; halo(c, label, lx, ly, '#cfd8dd'); if (of) halo(c, of, lx + c.measureText(label).width, ly, 'rgba(150,163,172,.95)'); c.globalAlpha = 1; }
      }
      if (depth < 12) for (const k of b.kids[i]) go(k, depth + 1);
    };
    b.tops.forEach(i => go(i, 0)); c.setLineDash([]);
  }
}

/** Pieces a design has and the map does not: hollow, where they would stand. Amber for those no layout has, grey for those of a layout not pasted. */
function leftOut(V, app, c, z) {
  const t = state.t ?? Infinity, h = state.hover?.type === 'left' ? state.hover : null, mine = app.picked?.block?.w; c.setLineDash(z > 5 ? [4, 3] : []);
  for (const o of app.leftOut()) {
    if (o.w.half > t) continue; const b = o.box, x = V.sx(b[0]), y = V.sy(b[1]), w = Math.max(3, (b[2] - b[0] + 1) * z), hh = Math.max(3, (b[3] - b[1] + 1) * z), pad = Math.min(1.5, w * .08); if (x > V.w || y > V.h || x + w < 0 || y + hh < 0) continue;
    const on = h && h.i === o.i && h.block === o.w.blocks[0].id, dim = app.lit && o.w !== mine; c.strokeStyle = on ? '#fff' : o.layout ? `rgba(190,200,207,${dim ? .3 : .65})` : css(WARN, dim ? .4 : .85); c.lineWidth = z > 5 ? 1.5 : 1; c.beginPath(); c.roundRect(x + pad, y + pad, w - 2 * pad, hh - 2 * pad, Math.min(3, w * .12)); c.stroke();
  }
  c.setLineDash([]);
}
function dark(V, app, c, z) {
  const a = app.areas; if (!a) return;
  c.strokeStyle = css(BAD); c.lineWidth = 2; const s = app.s;
  for (const r of a.dark) { if (s.tick[r] > (state.t ?? Infinity)) continue; const x = V.sx(s.cx(r)), y = V.sy(s.cy(r)); if (x < 0 || y < 0 || x > V.w || y > V.h) continue; const q = Math.max(4, z * .9); c.beginPath(); c.moveTo(x - q, y - q); c.lineTo(x + q, y + q); c.moveTo(x + q, y - q); c.lineTo(x - q, y + q); c.stroke(); }
}

/** A port on an edge or a cell: a wedge that points the way the items go. */
export function wedge(c, x, y, side, inward, size, fill, stroke) {
  const a = { n: 0, e: Math.PI / 2, s: Math.PI, w: -Math.PI / 2 }[side] ?? 0;
  c.save(); c.translate(x, y); c.rotate(a + (inward ? Math.PI : 0)); c.beginPath(); c.moveTo(0, -size); c.lineTo(size * .8, size * .7); c.lineTo(-size * .8, size * .7); c.closePath(); c.fillStyle = fill; c.fill(); if (stroke) { c.strokeStyle = stroke; c.lineWidth = 1.5; c.stroke(); } c.restore();
}
function spot(V, app, e) { // where a net's end is drawn
  if (e.cell && e.cell[2]) { const [x, y, d] = e.cell; return [V.sx(x + .5 + (d === 'e' ? .5 : d === 'w' ? -.5 : 0)), V.sy(y + .5 + (d === 's' ? .5 : d === 'n' ? -.5 : 0)), d]; }
  if (e.row >= 0) return [V.sx(app.s.cx(e.row)), V.sy(app.s.cy(e.row)), null];
  return e.cell ? [V.sx(e.cell[0] + .5), V.sy(e.cell[1] + .5), null] : null;
}
function ports(V, app, c, z) {
  if (z < 2.2) return; const s = clamp(z * .3, 3, 9);
  for (const b of app.s.works) if (b.state === 'here') for (const p of b.ports) {
    if (p.kind !== 'edge' || !p.edge) continue; const out = !b.inst[p.inst] || b.inst[p.inst].parent < 0; if (!out && z < 7) continue;
    const [x, y] = spot(V, app, { cell: p.edge }); if (x < 0 || y < 0 || x > V.w || y > V.h) continue;
    wedge(c, x, y, p.edge[2], p.way === 'in', s, p.way === 'in' ? '#8fc7f2' : '#f2c078', 'rgba(10,12,14,.8)');
  }
}

/** The ends of the lit net: a disc where it is fed, a ring where it is used, red where it falls short, and what limits it. */
function ends(V, app, c, z) {
  const L = app.lit; if (!L.ends) return; const r = clamp(z * .42, 3.5, 8), show = z > 15 && L.ends.length < 400;
  c.font = `500 11px ${FONT}`; c.textAlign = 'left'; c.textBaseline = 'middle';
  for (const e of L.ends) {
    if (e.conn?.out >= 0) continue;      // its piece was left out: the hollow outline says so
    const p = spot(V, app, e); if (!p || p[0] < -20 || p[1] < -20 || p[0] > V.w + 20 || p[1] > V.h + 20) continue;
    const short = e.conn && e.conn.met === false && e.conn.out < 0, col = short ? css(BAD) : e.role === 'driver' ? '#f6f8f9' : css(GOOD);
    if (p[2]) wedge(c, p[0], p[1], p[2], e.role === 'driver', r + 2, col, 'rgba(8,10,12,.9)');
    else { c.beginPath(); c.arc(p[0], p[1], r, 0, 7); c.fillStyle = e.role === 'driver' ? col : 'rgba(10,13,15,.85)'; c.fill(); c.strokeStyle = e.role === 'driver' ? 'rgba(8,10,12,.9)' : col; c.lineWidth = 2; c.stroke(); }
    if (show && e.conn) halo(c, rate(e.conn.carry) + (e.conn.asked ? ' of ' + rate(e.conn.asked) : ''), p[0] + r + 4, p[1], short ? '#ff9b94' : INK);
  }
  for (const q of L.cuts || []) { if (q.row < 0) continue; const s = app.s, x = V.sx(s.cx(q.row)), y = V.sy(s.cy(q.row)), R = Math.max(9, z * .85); c.strokeStyle = css(WARN); c.lineWidth = 2.5; c.beginPath(); c.arc(x, y, R, 0, 7); c.stroke(); c.lineWidth = 1; c.beginPath(); c.arc(x, y, R + 4, 0, 7); c.stroke(); if (z > 3) { c.font = `600 12px ${FONT}`; halo(c, `full at ${rate(q.rate)}/s`, x + R + 8, y, css(WARN)); } }
}

/** Findings as marks. Those that crowd become one mark with a count. */
function findings(V, app, c, z) {
  const groups = new Map(), Q = 26;
  for (const f of app.findingMarks()) { const x = V.sx(f.x), y = V.sy(f.y); if (x < -10 || y < -10 || x > V.w + 10 || y > V.h + 10) continue; const k = Math.floor(f.x * z / Q) + ',' + Math.floor(f.y * z / Q) + f.bad; let g = groups.get(k); if (!g) groups.set(k, g = { x: 0, y: 0, n: 0, bad: f.bad, f }); g.x += x; g.y += y; g.n++; }
  c.textAlign = 'center'; c.textBaseline = 'middle'; c.font = `700 10.5px ${FONT}`;
  for (const g of groups.values()) {
    const x = g.x / g.n, y = g.y / g.n, r = g.n > 1 ? 8 + Math.min(4, Math.log2(g.n)) : 6;
    c.save(); c.translate(x, y); c.rotate(Math.PI / 4); c.beginPath(); c.roundRect(-r * .8, -r * .8, r * 1.6, r * 1.6, 2.5); c.fillStyle = css(g.bad ? BAD : WARN); c.fill(); c.strokeStyle = 'rgba(10,12,14,.9)'; c.lineWidth = 1.5; c.stroke(); c.restore();
    if (g.n > 1) { c.fillStyle = '#14100a'; c.fillText(g.n > 99 ? '99+' : g.n, x, y + .5); }
    V.marks.push({ x, y, r: r + 3, sel: g.f.sel, n: g.n, say: g.f.say });
  }
}

function chosen(V, app, c, z) {
  const R = app.picked; if (!R) return; const s = app.s;
  const frame = (b, pad, w, col, dash) => { c.strokeStyle = 'rgba(8,10,12,.85)'; c.lineWidth = w + 2.5; const x = V.sx(b[0]) - pad, y = V.sy(b[1]) - pad, W = (b[2] - b[0] + 1) * z + 2 * pad, H = (b[3] - b[1] + 1) * z + 2 * pad; if (dash) c.setLineDash(dash); c.beginPath(); c.roundRect(x, y, W, H, 3); c.stroke(); c.strokeStyle = col; c.lineWidth = w; c.stroke(); c.setLineDash([]); };
  if (R.main >= 0) { const k = R.main * 4, b = [s.box[k], s.box[k + 1], s.box[k + 2], s.box[k + 3]]; frame(b, Math.max(2, 6 - z * .3), 2, '#fff'); const m = s.mate[R.main]; if (m >= 0) frame([s.box[m * 4], s.box[m * 4 + 1], s.box[m * 4 + 2], s.box[m * 4 + 3]], 2, 1.5, 'rgba(255,255,255,.7)', [3, 3]); }
  else if (R.box && ['instance', 'block', 'finding', 'paste', 'place', 'left'].includes(R.sel.type)) frame(R.box, 3, 1.75, '#fff', R.sel.type === 'block' || R.sel.type === 'place' ? [7, 5] : null);
}
export { FONT, INK, DIM, pretty };

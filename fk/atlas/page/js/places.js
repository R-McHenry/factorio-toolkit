// What lies under and around the entities: the blocks as shapes with names, the ground, and the areas
// that poles, roboports and beacons reach.
import { TRADES, TRADE, itemColor } from './palette.js';
import { rgb, css, pretty, count, byCount } from './util.js';
import { boxOf } from './data.js';

const QUIET = new Set([TRADE.belt, TRADE.hand, TRADE.pole, TRADE.pipe]);

/** The places of a surface: blocks of a base, or the top modules of a design, or clusters of machines when there is neither. */
export function findPlaces(s) {
  const blocks = [...s.blocks.values()].filter(b => b.rows.length);
  let list = [];
  if (blocks.length > 3) list = blocks.map(b => ({ label: b.label, rows: b.rows, sel: { type: 'block', id: b.id }, block: b.id }));
  else if (blocks.length) {
    for (const b of blocks) {
      if (b.state !== 'here' || !b.inst.length) { list.push({ label: b.label, rows: b.rows, sel: { type: 'block', id: b.id }, block: b.id }); continue; }
      let tops = b.tops; while (tops.length === 1 && b.kids[tops[0]].length > 1) tops = b.kids[tops[0]];
      for (const i of tops) { const rows = b.rowsUnder(i); if (rows.length) list.push({ label: b.inst[i].path.split('/').pop(), rows, sel: { type: 'instance', block: b.id, path: b.inst[i].path }, block: b.id }); }
    }
  } else list = clusters(s);
  list.forEach((p, i) => { p.i = i; Object.assign(p, describe(s, p.rows)); });
  return list;
}

function describe(s, rows) {
  const w = new Map(), xs = [], ys = []; let first = Infinity;
  for (const r of rows) {
    const t = s.nameOf(r).trade, b = r * 4, a = (s.box[b + 2] - s.box[b] + 1) * (s.box[b + 3] - s.box[b + 1] + 1);
    w.set(t, (w.get(t) || 0) + a * (QUIET.has(t) ? 0.04 : 1)); if (s.tick[r] < first) first = s.tick[r];
    if (!QUIET.has(t) || rows.length < 12) { xs.push(s.cx(r)); ys.push(s.cy(r)); }
  }
  if (!xs.length) for (const r of rows) { xs.push(s.cx(r)); ys.push(s.cy(r)); }
  const trade = byCount(w)[0]?.[0] ?? 0, mid = a => a.sort((p, q) => p - q)[a.length >> 1];
  return { trade, color: TRADES[trade].rgb, first, x: mid(xs), y: mid(ys), box: boxOf(s, rows), weight: rows.length };
}

/** Machines of one trade standing together, for a map with no blocks in it. */
function clusters(s) {
  const rows = []; for (let i = 0; i < s.n; i++) { const t = s.nameOf(i).trade; if (![TRADE.belt, TRADE.hand, TRADE.pole, TRADE.pipe, TRADE.store, TRADE.robot, TRADE.heat, TRADE.beacon, TRADE.signal, TRADE.other].includes(t)) rows.push(i); }
  const up = new Map(rows.map(r => [r, r])), root = r => { while (up.get(r) !== r) { up.set(r, up.get(up.get(r))); r = up.get(r); } return r; };
  const cells = new Map(), Q = 8, key = (x, y) => x * 100003 + y;
  for (const r of rows) { const k = key(Math.floor(s.cx(r) / Q), Math.floor(s.cy(r) / Q)); (cells.get(k) || cells.set(k, []).get(k)).push(r); }
  for (const r of rows) { const X = Math.floor(s.cx(r) / Q), Y = Math.floor(s.cy(r) / Q); for (let y = Y - 1; y <= Y + 1; y++) for (let x = X - 1; x <= X + 1; x++) for (const o of cells.get(key(x, y)) || []) if (o > r && s.nameOf(o).trade === s.nameOf(r).trade && Math.max(Math.abs(s.cx(o) - s.cx(r)), Math.abs(s.cy(o) - s.cy(r))) < 9) up.set(root(r), root(o)); }
  const by = new Map(); for (const r of rows) { const k = root(r); (by.get(k) || by.set(k, []).get(k)).push(r); }
  return [...by.values()].filter(g => g.length > 3).sort((a, b) => b.length - a.length).map((g, i) => {
    const t = s.nameOf(g[0]).trade, best = byCount(count(g.map(r => s.recipe(r)).filter(Boolean)))[0];
    const label = best && best[1] >= g.length * 0.3 ? pretty(best[0]) : ({ smelt: 'furnaces', mine: 'drills', sci: 'labs', power: 'power', guard: 'turrets', make: 'assembly', chem: 'oil and chemistry' })[TRADES[t].id] || TRADES[t].label.toLowerCase();
    return { label, rows: g, sel: { type: 'place', i } };
  });
}

/** Give each block a solid shape: grow its cells by three, then shrink by two, keeping what stands. */
export function shapePlaces(s, places) {
  const M = 5, [x0, y0, x1, y1] = s.bounds, w = x1 - x0 + 1 + 2 * M, hh = y1 - y0 + 1 + 2 * M, ids = new Uint16Array(w * hh), dist = new Uint8Array(w * hh);
  let front = [];
  for (const p of places) for (const r of p.rows) { const b = r * 4; for (let y = s.box[b + 1]; y <= s.box[b + 3]; y++) for (let x = s.box[b]; x <= s.box[b + 2]; x++) { const c = (y - y0 + M) * w + x - x0 + M; if (!ids[c]) front.push(c); ids[c] = p.i + 1; } }
  const solid = Uint8Array.from(ids, v => v ? 1 : 0);
  for (let k = 1; k <= 3; k++) { const nx = []; for (const c of front) for (const o of [c - 1, c + 1, c - w, c + w]) if (o >= 0 && o < ids.length && !ids[o]) { ids[o] = ids[c]; dist[o] = k; nx.push(o); } front = nx; }
  let edge = []; const back = new Uint8Array(w * hh);
  for (let c = 0; c < ids.length; c++) if (!ids[c]) { for (const o of [c - 1, c + 1, c - w, c + w]) if (o >= 0 && o < ids.length && ids[o] && !solid[o] && !back[o]) { back[o] = 1; edge.push(o); } }
  for (let k = 2; k <= 2; k++) { const nx = []; for (const c of edge) for (const o of [c - 1, c + 1, c - w, c + w]) if (ids[o] && !solid[o] && !back[o]) { back[o] = 1; nx.push(o); } edge = edge.concat(nx); }
  for (let c = 0; c < ids.length; c++) if (back[c]) ids[c] = 0;
  const data = new Float32Array(Math.max(1, places.length) * 4);
  places.forEach((p, i) => { data[i * 4] = p.color[0] / 255; data[i * 4 + 1] = p.color[1] / 255; data[i * 4 + 2] = p.color[2] / 255; data[i * 4 + 3] = p.first; });
  const rect = [x0 - M, y0 - M, x0 - M + w, y0 - M + hh];
  return { ids, w, h: hh, rect, data, at: (x, y) => { const X = Math.floor(x - rect[0]), Y = Math.floor(y - rect[1]); return X < 0 || Y < 0 || X >= w || Y >= hh ? -1 : ids[Y * w + X] - 1; } };
}

// ---- ground --------------------------------------------------------------
const TILE = { water: '#1d3f5c', deepwater: '#17334c', 'water-green': '#1f4a4a', 'deepwater-green': '#193c3c', 'water-shallow': '#28506a', 'water-mud': '#2c4852', landfill: '#2a2c25', concrete: '#33373a', 'refined-concrete': '#363b40', 'hazard-concrete-left': '#474326', 'stone-path': '#34322e' };
export const GROUND_KINDS = { cliffs: ['Cliffs', '#6d5c48'], trees: ['Trees', '#27402f'], rocks: ['Rocks', '#5e5a53'], nests: ['Nests and worms', '#d8334f'] };
export function bakeGround(g) {
  if (!g) return null;
  const [x0, y0, x1, y1] = g.box, w = x1 - x0 + 1, hh = y1 - y0 + 1, cv = new OffscreenCanvas(w, hh), c = cv.getContext('2d');
  c.fillStyle = '#191d20'; c.fillRect(0, 0, w, hh);
  for (const k in g.tiles || {}) { c.fillStyle = TILE[k] || (/water/.test(k) ? TILE.water : '#22272a'); const a = g.tiles[k]; for (let i = 0; i < a.length; i += 3) c.fillRect(a[i] - x0, a[i + 1] - y0, a[i + 2], 1); }
  const dots = (a, col) => { c.fillStyle = col; for (let i = 0; i < (a || []).length; i += 2) c.fillRect(a[i] - x0, a[i + 1] - y0, 1, 1); };
  c.fillStyle = '#101315'; const no = g.ungenerated || []; for (let i = 0; i < no.length; i += 3) c.fillRect(no[i] - x0, no[i + 1] - y0, no[i + 2], 1);   // ground the game has not made yet
  dots(g.trees, 'rgba(58,98,66,.42)');
  for (const k in g.resources || {}) {
    const a = g.resources[k], col = itemColor(k); let top = 1; for (let i = 2; i < a.length; i += 3) if (a[i] > top) top = a[i];
    const oil = /oil|water|acid|gas/.test(k);
    for (let i = 0; i < a.length; i += 3) { c.fillStyle = css(col, oil ? .9 : .26 + .34 * Math.sqrt(a[i + 2] / top)); oil ? c.fillRect(a[i] - x0 - 1, a[i + 1] - y0 - 1, 3, 3) : c.fillRect(a[i] - x0, a[i + 1] - y0, 1, 1); }
  }
  dots(g.cliffs, GROUND_KINDS.cliffs[1]);
  for (const k in g.rocks || {}) dots(g.rocks[k], GROUND_KINDS.rocks[1]);
  for (const k in g.nests || {}) { const a = g.nests[k]; c.fillStyle = GROUND_KINDS.nests[1]; for (let i = 0; i < a.length; i += 2) c.fillRect(a[i] - x0 - 1, a[i + 1] - y0 - 1, 3, 3); }
  return { cv, rect: [x0, y0, x1 + 1, y1 + 1] };
}

// ---- areas ---------------------------------------------------------------
export const AREAS = [
  { id: 'supply', label: 'Power from poles', color: rgb('#e9cf4f'), i: 0, by: 'pole' },
  { id: 'logistic', label: 'Logistic robots', color: rgb('#f0913c'), i: 1, by: 'roboport' },
  { id: 'construction', label: 'Construction robots', color: rgb('#59c26a'), i: 2, by: 'roboport' },
  { id: 'beacon', label: 'Beacons', color: rgb('#a596ff'), i: 3, by: 'beacon' },
];
/** For each cell the first tick it was reached at. fk's own areas where a block has them, the game's figures elsewhere. */
export function bakeAreas(s) {
  const boxes = [[], [], [], []], own = new Set();
  for (const w of s.works) if (w.cover) AREAS.forEach((A, i) => { for (const a of w.cover[A.id] || []) { if (a[0] < 0) continue; boxes[i].push([s.tick[a[0]], a[1], a[2], a[3], a[4], a[0]]); own.add(a[0]); } });
  for (let r = 0; r < s.n; r++) {
    if (own.has(r)) continue;
    const nm = s.nameOf(r), f = nm.facts, x = s.cx(r), y = s.cy(r), t = s.tick[r], add = (i, R) => boxes[i].push([t, x - R, y - R, x + R, y + R, r]);
    if (nm.kind === 'electric-pole' && f.supply_area_distance) add(0, f.supply_area_distance);
    else if (nm.kind === 'roboport') { if (f.logistic_radius) add(1, f.logistic_radius); if (f.construction_radius) add(2, f.construction_radius); }
    else if (nm.kind === 'beacon') add(3, f.supply_area_distance || 4.5);
  }
  let b = null; for (const l of boxes) for (const a of l) b = b ? [Math.min(b[0], a[1]), Math.min(b[1], a[2]), Math.max(b[2], a[3]), Math.max(b[3], a[4])] : a.slice(1, 5);
  if (!b) return null;
  const x0 = Math.floor(b[0]), y0 = Math.floor(b[1]), w = Math.ceil(b[2]) - x0, hh = Math.ceil(b[3]) - y0, data = new Float32Array(w * hh * 4).fill(3.3e38);
  boxes.forEach((l, i) => { for (const a of l) for (let y = Math.floor(a[2]) - y0; y < Math.ceil(a[4]) - y0; y++) for (let x = Math.floor(a[1]) - x0; x < Math.ceil(a[3]) - x0; x++) { const k = (y * w + x) * 4 + i; if (a[0] < data[k]) data[k] = a[0]; } });
  const at = (x, y, i) => { const X = x - x0, Y = y - y0; return X < 0 || Y < 0 || X >= w || Y >= hh ? 3.3e38 : data[(Y * w + X) * 4 + i]; };
  // Machines that need electricity and touch no pole's area.
  const dark = [];
  if (boxes[0].length) for (let r = 0; r < s.n; r++) {
    const e = s.nameOf(r).facts.energy; if (!e || e.source !== 'electric' || /output/.test(e.priority || '') || s.nameOf(r).kind === 'electric-energy-interface') continue;
    const k = r * 4; let ok = false; for (let y = s.box[k + 1]; y <= s.box[k + 3] && !ok; y++) for (let x = s.box[k]; x <= s.box[k + 2]; x++) if (at(x, y, 0) < 3e38) { ok = true; break; }
    if (!ok) dark.push(r);
  }
  return { data, w, h: hh, rect: [x0, y0, x0 + w, y0 + hh], boxes, at, dark };
}

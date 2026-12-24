// The one shared state of the page, and its copy in the address.
// Every panel reads from here and listens for what it cares about; no panel talks to another.

export const state = {
  surface: null,
  view: { x: 0, y: 0, z: 0 },   // centre in cells, z in CSS pixels a cell
  sel: null,                    // what is selected: {type, ...}, see select.js
  hover: null,                  // the same shape, under the pointer
  peek: null,                   // a selection tried out by pointing at a row of a list
  mode: 'kind',                 // what the colours mean
  layers: { ground: true, areas: false, labels: true, frames: true, ports: false, findings: false, wires: false, ghosts: true, left: true },
  area: 'supply',
  t: null,                      // the clock, in ticks; null is the end
  since: null,                  // show what is newer than this, the rest dimmed
  only: null,                   // a legend entry kept alone
  tab: 'tree',
  pane: null,                   // 'schematic' or null
  charts: false,
};

const subs = new Map(); let scope = null;
export function on(names, fn) { fn.scope = scope; for (const n of names.split(' ')) { if (!subs.has(n)) subs.set(n, []); subs.get(n).push(fn); } }
export function emit(name, arg) { for (const fn of [...subs.get(name) || []]) fn(arg); }
/** Build a part of the page that may be built again: what it listened with the time before is dropped. */
export function scoped(name, build) { for (const [n, l] of subs) subs.set(n, l.filter(f => f.scope !== name)); const was = scope; scope = name; try { return build(); } finally { scope = was; } }

/** set({mode:'load'}) changes the state and tells whoever listens to those names. */
export function set(patch) {
  const changed = [];
  for (const k in patch) if (state[k] !== patch[k]) { state[k] = patch[k]; changed.push(k); }
  for (const k of changed) emit(k, state[k]);
  if (changed.length && !changed.every(k => k === 'hover' || k === 'peek')) save();
}
export function setLayer(name, onOff) { state.layers = { ...state.layers, [name]: onOff }; emit('layers', state.layers); save(); }

const SHOWN = Object.keys(state.layers).filter(k => state.layers[k]).join(',');     // the layers shown when an address names none

// ---- address -------------------------------------------------------------
let timer = 0, last = '', held = false;
/** While an address is being gone to, nothing is written over it. */
export function hold(on) { held = on; clearTimeout(timer); if (!on) { last = ''; save(); } }
/** The panel open on the left when an address names none: none where the window has little room. */
export const homeTab = () => innerWidth < NARROW ? 'none' : 'tree';
export const NARROW = 1100, SLIM = 820;
export function save() {
  clearTimeout(timer); if (held) return;
  timer = setTimeout(() => { const s = encode(); if (s !== last) { last = s; history.replaceState(null, '', '#' + s); } }, 250);
}
export function encode() {
  const s = state, p = new URLSearchParams();
  if (s.surface) p.set('on', s.surface);
  if (!s.whole) p.set('at', `${s.view.x.toFixed(1)},${s.view.y.toFixed(1)},${s.view.z.toFixed(2)}`);
  if (s.mode !== 'kind') p.set('color', s.mode);
  if (s.sel) p.set('sel', packSel(s.sel));
  const L = Object.entries(s.layers).filter(e => e[1]).map(e => e[0]).join(',');
  if (L !== SHOWN) p.set('show', L);
  if (s.layers.areas && s.area !== 'supply') p.set('area', s.area);
  if (s.t !== null) p.set('t', Math.round(s.t));
  if (s.since !== null) p.set('since', Math.round(s.since));
  if (s.only !== null) p.set('only', s.only);
  if (s.tab !== homeTab()) p.set('tab', s.tab);
  if (s.pane) p.set('pane', s.pane);
  if (s.charts) p.set('charts', '1');
  return p.toString().replace(/%2C/g, ',').replace(/%2F/g, '/').replace(/%7E/g, '~').replace(/%3A/g, ':');
}
export function decode(str) {
  const p = new URLSearchParams(str.replace(/^#/, '')), out = {};
  if (p.has('on')) out.surface = p.get('on');
  if (p.has('at')) { const [x, y, z] = p.get('at').split(',').map(Number); if ([x, y, z].every(Number.isFinite) && z > 0) out.view = { x, y, z }; }
  out.mode = p.get('color') || 'kind';
  out.sel = p.has('sel') ? unpackSel(p.get('sel')) : null;
  const L = p.has('show') ? p.get('show').split(',') : SHOWN.split(',');
  out.layers = Object.fromEntries(Object.keys(state.layers).map(k => [k, L.includes(k)]));
  out.area = p.get('area') || 'supply';
  out.t = p.has('t') ? +p.get('t') : null;
  out.since = p.has('since') ? +p.get('since') : null;
  out.only = p.get('only');
  out.tab = p.get('tab') || homeTab();
  out.pane = p.get('pane');
  out.charts = p.get('charts') === '1';
  return out;
}
export const remember = () => { last = encode(); };

const FIELDS = { entity: ['row'], net: ['block', 'net'], instance: ['block', 'path'], block: ['id'], paste: ['i'], line: ['block', 'file', 'line'], finding: ['block', 'code', 'i'], item: ['name'], recipe: ['name'], query: ['q'], trace: ['row', 'way'], place: ['i'], left: ['block', 'i'] };
export function packSel(s) { return [s.type, ...(FIELDS[s.type] || []).map(f => String(s[f] ?? '').replace(/~/g, '~~'))].join('~:'); }
export function unpackSel(str) {
  const [type, ...v] = str.split('~:'), f = FIELDS[type];
  if (!f) return null;
  const s = { type };
  f.forEach((k, i) => { const x = (v[i] ?? '').replace(/~~/g, '~'); s[k] = ['row', 'line', 'i'].includes(k) ? (x === '' ? null : +x) : x; });
  return s;
}
export const sameSel = (a, b) => a === b || (!!a && !!b && packSel(a) === packSel(b));

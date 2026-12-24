// The factory as a graph: one node a recipe, one ribbon an item, as wide as its rate. Top to bottom, raw to finished.
// Inside a judged block the figures are fk's own, by net; anywhere else they are worked out from the machines standing.
import { state, set, on } from '../state.js';
import { h, clear, clamp, css, mix, num, rate, pretty, plural, onFrame, debounce, sum } from '../util.js';
import { icon } from '../icons.js';
import { itemColor } from '../palette.js';
import { SHAPE, DX, DY } from '../data.js';

const FLUID = new Set(['water', 'steam', 'crude-oil', 'heavy-oil', 'light-oil', 'petroleum-gas', 'sulfuric-acid', 'lubricant']);
const FIG = { asked: ['Asked', 'what the design wants to be possible here, a second'], planned: ['Planned', 'what will flow once it settles, a second'], carry: ['Can carry', 'the most each route can bring, a second'], measured: ['Measured', 'what flowed in a test game, a second'], full: ['At full speed', 'every machine working all the time, before modules and beacons, a minute'], now: ['At the clock', 'made and used in the run at the clock\'s moment, a minute'] };
let G_guess = false;
const isGoal = n => /science-pack$/.test(n) || n === 'rocket-part' || n === 'science';

export function schematic(app, el) {
  const head = h('div.chips.wrap'), stage = h('div.stage'), foot = h('p.note'); el.append(head, stage, foot);
  let fig = null, G = null, hot = null;

  /** 'schematic', 'schematic~BLOCK' or 'schematic~BLOCK~NET' */
  const scope = () => { const [, b, n] = (state.pane || '').split('~'), B = b && app.s.blocks.get(b); return { block: B || null, net: B && n ? n : null }; };

  // ---- the machines of a scope, by recipe ----
  let mute = 0;   // machines the bundle names no recipe or ore for
  function groups(rows, t) {
    mute = 0;
    const s = app.s, R = app.bundle.facts.recipes || {}, out = new Map();
    const add = (id, o) => { let g = out.get(id); if (!g) out.set(id, g = { id, n: 0, in: new Map(), out: new Map(), rows: [], ...o }); return g; };
    for (const r of rows) {
      if (!s.stands(r, t)) continue;
      const nm = s.nameOf(r), f = nm.facts, name = app.recipeOf(r);
      if (name && R[name]) { const g = add(name, { kind: 'recipe', name, pic: name }), c = 60 * (f.crafting_speed || 1) / R[name].seconds; g.n++; g.rows.push(r); for (const [i, k] of R[name].in) g.in.set(i, (g.in.get(i) || 0) + k * c); for (const [i, k] of R[name].out) g.out.set(i, (g.out.get(i) || 0) + k * c); }
      else if (nm.shape === SHAPE.drill && s.attr(r).resource) { const i = s.attr(r).resource, g = add('mine:' + i, { kind: 'mine', name: i, pic: i }); g.n++; g.rows.push(r); g.out.set(i, (g.out.get(i) || 0) + 60 * (f.mining_speed || .5) / (i === 'uranium-ore' ? 2 : 1)); }
      else if (nm.kind === 'furnace' || nm.kind === 'assembling-machine' || nm.shape === SHAPE.drill) mute++;
    }
    return out;
  }
  /** Match what is made with what is used, item by item. */
  function fromMachines(rows, whole) {
    const t = state.t ?? Infinity, g = groups(rows, t), nodes = new Map(g), edges = [], run = app.run, live = fig === 'now' && run, i = live ? run.at(state.t) : 0;
    if (live) { // the run's own figures, shared among the groups that make an item by their speed
      const made = new Map(); for (const x of g.values()) for (const [k, v] of x.out) made.set(k, (made.get(k) || 0) + v);
      for (const x of g.values()) { let f = 0; for (const [k, v] of x.out) { const q = run.perMinute('made', k); if (q && made.get(k)) f = Math.max(f, q[i] / made.get(k)); } x.share = f; for (const m of [x.in, x.out]) for (const [k, v] of m) m.set(k, v * f); }
    }
    // Everything on the way to science or the rocket is drawn; what the malls make is gathered in one place.
    const users = new Map(), makers = new Map();
    for (const x of g.values()) { for (const k of x.in.keys()) (users.get(k) || users.set(k, []).get(k)).push(x); for (const k of x.out.keys()) (makers.get(k) || makers.set(k, []).get(k)).push(x); }
    const goals = [...g.values()].filter(x => [...x.out.keys()].some(isGoal)), keep = new Set();
    if (goals.length && g.size > 14) { const go = x => { if (keep.has(x)) return; keep.add(x); for (const k of x.in.keys()) (makers.get(k) || []).forEach(go); }; goals.forEach(go); }
    else g.forEach(x => keep.add(x));
    const goods = [...g.values()].filter(x => !keep.has(x));
    let shop = null;
    if (goods.length > 3) { shop = { id: '#goods', kind: 'goods', name: 'goods', n: sum(goods.map(x => x.n)), rows: goods.flatMap(x => x.rows), in: new Map(), out: new Map(), list: goods.sort((a, b) => b.n - a.n) }; const own = new Set(goods.flatMap(x => [...x.out.keys()])); for (const x of goods) { nodes.delete(x.id); for (const [k, v] of x.in) if (!own.has(k) || [...keep].some(y => y.out.has(k))) shop.in.set(k, (shop.in.get(k) || 0) + v); } nodes.set(shop.id, shop); }
    const labs = whole ? rows.filter(r => app.s.nameOf(r).kind === 'lab' && app.s.stands(r, t)) : [];
    if (labs.length) { const L = { id: '#labs', kind: 'labs', name: 'labs', pic: 'lab', n: labs.length, rows: labs, in: new Map(), out: new Map() }; for (const x of nodes.values()) for (const [k, v] of x.out) if (/science-pack$/.test(k)) L.in.set(k, (L.in.get(k) || 0) + v); nodes.set(L.id, L); }
    if (shop && !live) { // the malls stop when their chests are full: they are drawn with what the rest leaves over
      const left = new Map(); for (const x of nodes.values()) if (x !== shop) { for (const [k, v] of x.out) left.set(k, (left.get(k) || 0) + v); for (const [k, v] of x.in) left.set(k, (left.get(k) || 0) - v); }
      for (const [k, v] of shop.in) if (left.has(k) && makers.has(k)) shop.in.set(k, clamp(left.get(k), 0, v));
    }
    const made = new Map(), used = new Map(); for (const x of nodes.values()) { for (const [k, v] of x.out) made.set(k, (made.get(k) || 0) + v); for (const [k, v] of x.in) used.set(k, (used.get(k) || 0) + v); }
    for (const [k, u] of used) {
      if (!made.has(k)) { const n = { id: 'in:' + k, kind: 'in', name: k, pic: k, n: 0, rows: [], in: new Map(), out: new Map([[k, u]]) }; nodes.set(n.id, n); made.set(k, u); }
      const m = made.get(k), f = m > 0 ? Math.min(1, m / Math.max(u, 1e-9)) : 0;
      for (const p of nodes.values()) { const v = p.out.get(k); if (v === undefined) continue; for (const c of nodes.values()) { const w = c.in.get(k); if (w === undefined || c === p) continue; edges.push({ from: p.id, to: c.id, item: k, v: m > 0 ? w * f * v / m : 0 }); } }
    }
    for (const x of nodes.values()) if (x.kind === 'recipe' || x.kind === 'mine') { const [k, v] = [...x.out][0] || []; x.made = v; const all = made.get(k); x.want = used.has(k) && all > 0 ? used.get(k) * v / all : null; x.short = x.want !== null && fig === 'full' && x.want > v * 1.02; }
    return { mute, nodes: [...nodes.values()], edges, unit: ' a minute', say: x => num(x) };
  }

  // ---- fk's own figures, net by net ----
  function machineOf(r, role) { // the machine behind a connection: itself, or the one its inserter serves
    const s = app.s; if (r < 0) return -1; const nm = s.nameOf(r); if (nm.shape === SHAPE.machine || nm.shape === SHAPE.drill) return r; if (nm.shape !== SHAPE.hand) return -1;
    const R = /long-handed/.test(nm.name) ? 2 : 1, q = role === 'consumer' ? -R : R, t = s.cell(s.box[r * 4] + DX[s.d[r]] * q, s.box[r * 4 + 1] + DY[s.d[r]] * q); return t >= 0 && s.nameOf(t).shape === SHAPE.machine ? t : -1;
  }
  function fromRates(b, only) {
    const nodes = new Map(), edges = [], add = (id, o) => { let n = nodes.get(id); if (!n) nodes.set(id, n = { id, n: 0, rows: [], in: new Map(), out: new Map(), at: new Set(), ...o }); return n; };
    const nodeOf = c => {
      const m = machineOf(c.row, c.role), rec = m >= 0 ? app.recipeOf(m) : '', p = b.ports[c.port], it = (p?.items || []).flat()[0] || [...(b.nets.get(c.net)?.items || [])][0];
      if (rec) { const n = add(rec, { kind: 'recipe', name: rec, pic: rec }); if (!n.at.has(m)) { n.at.add(m); n.rows.push(m); n.n++; } return n; }
      if (only) { const leaf = c.name.replace(/^\./, ''), n = add((c.role === 'driver' ? 'in:' : 'out:') + leaf, { kind: c.role === 'driver' ? 'in' : 'out', name: it, pic: it, label: leaf }); n.n++; if (c.row >= 0) n.rows.push(c.row); return n; }
      const n = add((c.role === 'driver' ? 'in:' : 'out:') + it, { kind: c.role === 'driver' ? 'in' : 'out', name: it, pic: it }); n.n++; if (c.row >= 0) n.rows.push(c.row); return n;
    };
    for (const [net, cs] of b.connOf) {
      if (only && net !== only) continue;
      const real = cs.filter(c => !(b.ports[c.port]?.kind === 'edge' && !c.asked && c.carry === null)), dutyOf = c => { const m = machineOf(c.row, c.role); return m >= 0 ? app.duty(m)?.duty : undefined; };
      const val = c => { const v = c[fig]; if (v || fig !== 'planned' || v === 0) return v || 0; const d = dutyOf(c); if (d === undefined) return 0; G_guess = true; return c.asked * d; };
      const D = real.filter(c => c.role === 'driver'), C = real.filter(c => c.role === 'consumer'), itemsOf = c => (b.ports[c.port]?.items || []).flat(), all = [...(b.nets.get(net)?.items || [])], acc = new Map();
      const from = D.map(c => ({ c, n: nodeOf(c), items: itemsOf(c) })), given = new Set(from.flatMap(f => f.items));
      for (const c of C) {
        const to = nodeOf(c), R = app.bundle.facts.recipes?.[to.kind === 'recipe' ? to.name : ''], own = (itemsOf(c).length ? itemsOf(c) : all).filter(i => !given.size || given.has(i)), items = (R ? own.filter(i => R.in.some(x => x[0] === i)) : own), list = items.length ? items : own.length ? own.slice(0, 1) : all.slice(0, 1);
        for (const i of list) { let src = from.filter(f => !f.items.length || f.items.includes(i)); if (!src.length) src = from; const tot = sum(src.map(f => val(f.c))) || src.length; for (const f of src) { if (f.n === to) continue; const k = f.n.id + '>' + to.id + '>' + i, e = acc.get(k) || { from: f.n.id, to: to.id, item: i, v: 0, net, short: false }; e.v += val(c) / list.length * ((val(f.c) || (tot === src.length ? 1 : 0)) / tot); if (c.met === false && !(c.out >= 0)) e.short = true; acc.set(k, e); } }
      }
      edges.push(...acc.values());
    }
    const E = new Map(); for (const e of edges) { const k = e.from + '>' + e.to + '>' + e.item, o = E.get(k); if (o) { o.v += e.v; o.nets.push(e.net); o.short = o.short || e.short; } else E.set(k, { ...e, nets: [e.net] }); }
    for (const e of E.values()) { nodes.get(e.from).out.set(e.item, (nodes.get(e.from).out.get(e.item) || 0) + e.v); nodes.get(e.to).in.set(e.item, (nodes.get(e.to).in.get(e.item) || 0) + e.v); }
    for (const n of nodes.values()) { n.made = n.out.size ? sum(n.out.values()) : sum(n.in.values()); n.want = null; n.short = [...E.values()].some(e => e.to === n.id && e.short); }
    return { nodes: [...nodes.values()], edges: [...E.values()], unit: '/s', say: x => rate(x) };
  }

  // ---- placing ----
  /** Least squares with a least distance between neighbours. */
  function pool(want, gap) { const B = []; let off = 0; want.forEach((w, i) => { if (i) off += gap[i - 1]; let b = { s: w - off, n: 1 }; while (B.length && B[B.length - 1].s / B[B.length - 1].n > b.s / b.n) { const a = B.pop(); b = { s: a.s + b.s, n: a.n + b.n }; } B.push(b); }); const out = []; for (const b of B) for (let i = 0; i < b.n; i++) out.push(b.s / b.n); off = 0; return out.map((v, i) => { if (i) off += gap[i - 1]; return v + off; }); }
  function layout(g, W, H) {
    const N = new Map(g.nodes.map(n => [n.id, n])), out = new Map(g.nodes.map(n => [n.id, []])), back = new Set(), mark = new Map();
    for (const e of g.edges) out.get(e.from).push(e);
    const dfs = id => { mark.set(id, 1); for (const e of out.get(id)) { const m = mark.get(e.to); if (m === 1) back.add(e); else if (!m) dfs(e.to); } mark.set(id, 2); };
    for (const n of g.nodes) n.level = 0; g.nodes.filter(n => !n.in.size).concat(g.nodes).forEach(n => { if (!mark.get(n.id)) dfs(n.id); });
    const fwd = g.edges.filter(e => !back.has(e)); for (let pass = 0, go = true; go && pass < 60; pass++) { go = false; for (const e of fwd) { const a = N.get(e.from), b = N.get(e.to); if (b.level < a.level + 1) { b.level = a.level + 1; go = true; } } }
    for (const n of g.nodes) if (!fwd.some(e => e.to === n.id)) { const L = fwd.filter(e => e.from === n.id).map(e => N.get(e.to).level); if (L.length) n.level = Math.max(0, Math.min(...L) - 1); }
    const depth = Math.max(0, ...g.nodes.map(n => n.level)); g.nodes.forEach(n => { if (n.kind === 'goods' || n.kind === 'labs') n.level = depth; });
    const top = Math.max(1e-9, ...g.edges.map(e => width0(e))), scale = v => Math.max(1.1, 20 * v / top), rows = Array.from({ length: depth + 1 }, () => []), segs = [];
    g.nodes.forEach(n => { n.w = 48; rows[n.level].push(n); });
    // One trunk for each item a node gives; it thins as takers leave it.
    const trunks = new Map(); for (const e of fwd) { const k = e.from + '|' + e.item; (trunks.get(k) || trunks.set(k, []).get(k)).push(e); }
    for (const es of trunks.values()) {
      const a = N.get(es[0].from), far = Math.max(...es.map(e => N.get(e.to).level)); let from = a;
      for (let L = a.level + 1; L <= far; L++) {
        for (const e of es) { const b = N.get(e.to); if (b.level === L) segs.push({ a: from, b, w: scale(width0(e)), es: [e], item: e.item }); }
        const rest = es.filter(e => N.get(e.to).level > L); if (!rest.length) break;
        const w = scale(sum(rest.map(width0))), v = { via: true, w: Math.max(7, w + 5), level: L }; rows[L].push(v); segs.push({ a: from, b: v, w, es: rest, item: es[0].item }); from = v;
      }
    }
    for (const n of rows.flat()) { n.up = []; n.dn = []; } for (const q of segs) { q.a.dn.push(q); q.b.up.push(q); }
    rows.forEach(r => r.forEach((n, i) => { n.o = i; }));
    for (let k = 0; k < 14; k++) { const down = k % 2 === 0, list = down ? rows : [...rows].reverse(); for (const r of list) { for (const n of r) { const q = down ? n.up : n.dn, w = sum(q.map(s => 1 + Math.sqrt(s.w))); n.b = q.length ? sum(q.map(s => (down ? s.a : s.b).o / Math.max(1, rows[(down ? s.a : s.b).level].length - 1) * (1 + Math.sqrt(s.w)))) / w : n.o / Math.max(1, r.length - 1); } r.sort((a, b) => a.b - b.b); r.forEach((n, i) => { n.o = i; }); } }
    const need = Math.max(...rows.map(r => sum(r.map(n => n.w)) + 4 * r.length)), room = W - 24, tight = clamp(room / need, .72, 1); rows.forEach(r => { const step = room / (r.length + 1); r.forEach((n, i) => { n.x = (i + 1) * step; }); });
    for (let k = 0; k < 40; k++) for (const r of k % 2 ? [...rows].reverse() : rows) { const want = r.map(n => { let a = 0, w = .15; a = w * n.x; for (const q of n.up) { a += q.a.x * q.w; w += q.w; } for (const q of n.dn) { a += q.b.x * q.w; w += q.w; } return a / w; }), gap = r.slice(1).map((n, i) => ((n.w + r[i].w) / 2 + 4) * tight), x = pool(want, gap); r.forEach((n, i) => { n.x = x[i]; }); }
    const lo = Math.min(...rows.flat().map(n => n.x - n.w / 2)), hi = Math.max(...rows.flat().map(n => n.x + n.w / 2)), k = hi > lo ? clamp((W - 24) / (hi - lo), .7, 1.35) : 1, wide = Math.max(W, (hi - lo) * k + 24), shift = (wide - (hi - lo) * k) / 2;
    const rh = clamp((H - 74) / Math.max(1, depth), 70, 128); rows.forEach((r, L) => r.forEach(n => { n.x = (n.x - lo) * k + shift; n.y = 30 + L * rh; }));
    // Where each ribbon leaves and lands, side by side across a node.
    for (const n of rows.flat()) for (const [list, end, other] of [[n.dn, 'ax', 'b'], [n.up, 'bx', 'a']]) { const tot = sum(list.map(q => q.w)) + 2 * (list.length - 1), f = n.via ? 0 : Math.min(1, 38 / Math.max(1, tot)); let at = -tot / 2; for (const q of [...list].sort((p, r) => p[other].x - r[other].x)) { q[end] = n.x + (at + q.w / 2) * f; at += q.w + 2; } }
    return { rows, segs, back: [...back].map(e => ({ a: N.get(e.from), b: N.get(e.to), es: [e], w: scale(width0(e)), item: e.item })), wide, tall: 30 + depth * rh + 50 };
  }
  const width0 = e => FLUID.has(e.item) ? e.v / 10 : e.v;

  // ---- drawing ----
  const NS = 'http://www.w3.org/2000/svg';
  function draw() {
    if (!state.pane || !app.s || !el.clientWidth) { return; }
    const s = app.s, S = scope(), judged = S.block?.rates?.connections.length ? S.block : null;
    let kinds = [], g = null;
    if (judged) { kinds = ['asked', 'planned', 'carry', 'measured'].filter(k => judged.rates.connections.some(c => c[k] > 0)); if (!kinds.includes(fig)) fig = kinds.includes('planned') ? 'planned' : kinds[0] || 'asked'; G_guess = false; g = fromRates(judged, S.net); const m = g.nodes.filter(n => n.kind === 'recipe').length; if (!S.net && m < 2) { g = null; kinds = []; } }
    if (!g) { kinds = app.run && !S.block ? ['full', 'now'] : ['full']; if (!kinds.includes(fig)) fig = kinds[kinds.length - 1]; g = fromMachines(S.block ? S.block.rows : Array.from({ length: s.n }, (_, i) => i), !S.block); }
    G = g;
    const pb = app.picked?.block, pn = app.picked?.net, chip = (label, pane, title) => h('button', { class: state.pane === pane ? 'on' : '', title, onclick: () => set({ pane }) }, label), one = s.blocks.size === 1 ? [...s.blocks.values()][0] : null;
    const show = new Map(); if (!one) show.set('schematic', 'Whole factory'); else show.set('schematic~' + one.id, one.label);
    if (S.block) show.set('schematic~' + S.block.id, S.block.label); if (S.net) show.set(state.pane, 'net ' + S.net);
    if (pb && !one) show.set('schematic~' + pb.id, pb.label); if (pb?.connOf?.has(pn)) show.set(`schematic~${pb.id}~${pn}`, 'net ' + pn);
    clear(head, [...show].map(([p, l]) => chip(l, p)), h('span.gap'), kinds.length > 1 ? kinds.map(k => h('button', { class: k === fig ? 'on' : '', title: FIG[k][1], onclick: () => { fig = k; draw(); } }, FIG[k][0])) : null, h('button', { title: 'Close', onclick: () => set({ pane: null }) }, '\u00d7'));
    foot.textContent = g.nodes.length ? `${FIG[fig][0]}: ${FIG[fig][1]}. A ribbon is as wide as its rate; fluids are drawn at a tenth.${fig === 'planned' && G_guess ? ' Where fk wrote no planned figure: what is asked, times the share of the time the machine runs.' : ''}${fig === 'full' && g.nodes.some(n => n.kind === 'goods') ? ' The malls get what the rest leaves.' : ''}${g.mute ? ` ${plural(g.mute, 'machine')} here ${g.mute === 1 ? 'is' : 'are'} left out: the bundle does not say what ${g.mute === 1 ? 'it makes' : 'they make'}.` : ''}` : '';
    if (!g.nodes.length) { clear(stage, h('div.note', 'Nothing here makes anything from anything: no recipes are set in ' + (S.block ? S.block.label : 'this map') + '.')); return; }
    const W = stage.clientWidth, H = stage.clientHeight, L = layout(g, W, H), svg = document.createElementNS(NS, 'svg'); svg.setAttribute('width', L.wide); svg.setAttribute('height', L.tall);
    G.segs = [...L.segs, ...L.back];
    for (const q of L.segs) { const p = document.createElementNS(NS, 'path'), y0 = q.a.y + (q.a.via ? 0 : 17), y1 = q.b.y - (q.b.via ? 0 : 17), m = (y1 - y0) * .5; p.setAttribute('d', `M${q.ax},${y0}C${q.ax},${y0 + m} ${q.bx},${y1 - m} ${q.bx},${y1}`); q.p = p; }
    for (const q of L.back) { const p = document.createElementNS(NS, 'path'), side = Math.max(q.a.x, q.b.x) + 40; p.setAttribute('d', `M${q.a.x + 18},${q.a.y}C${side},${q.a.y} ${side},${q.b.y} ${q.b.x + 18},${q.b.y}`); q.p = p; }
    for (const q of [...G.segs].sort((a, b) => b.w - a.w)) { q.p.setAttribute('stroke', css(mix(itemColor(q.item), [20, 24, 27], .12))); q.p.setAttribute('stroke-width', q.w); q.p.addEventListener('mouseenter', e => { hot = { seg: q }; light(); say(e, ribbon(q)); }); q.p.addEventListener('mousemove', e => say(e)); q.p.addEventListener('mouseleave', cool); q.p.addEventListener('click', () => { const n = q.es[0].nets; if (n?.length === 1) app.goto({ type: 'net', block: S.block.id, net: n[0] }); else set({ sel: { type: 'item', name: q.item } }); }); svg.append(q.p); }
    const cards = g.nodes.map(n => n.el = card(n, S));
    clear(stage, h('div.sheet', { style: { width: L.wide + 'px', height: L.tall + 'px' } }, svg, cards)); light();
  }
  function card(n, S) {
    const duty = fig === 'now' && n.kind === 'recipe', f = duty ? n.share : fig === 'full' && n.want ? n.made / n.want : null, line2 = S.net && n.label ? h('em', G.say(n.made)) : null, tell = e => say(e, about(n));
    return h('button.node.' + n.kind, { class: n.short ? 'short' : '', style: { left: n.x + 'px', top: n.y + 'px' }, onmouseenter: e => { hot = { node: n }; light(); tell(e); peek(n); }, onmousemove: e => say(e), onmouseleave: cool, onclick: () => pick(n) },
      n.kind === 'goods' ? h('span.many', n.list.slice(0, 4).map(x => icon(x.pic, 15))) : icon(n.pic, 30),
      h('em', n.label || (n.kind === 'goods' ? 'mall goods' : n.kind === 'labs' ? plural(n.n, 'lab') : n.made !== undefined ? G.say(n.made) : '')), line2, f !== null ? h('i.level', { class: duty ? 'duty' : f < .98 ? 'low' : '' }, h('i', { style: { width: clamp(f, 0, 1) * 100 + '%' } })) : null);
  }
  const selOf = n => n.kind === 'recipe' ? { type: 'recipe', name: n.name } : n.kind === 'mine' ? { type: 'query', q: `resource=${n.name}` } : n.kind === 'labs' ? { type: 'query', q: 'kind=lab' } : n.kind === 'goods' ? null : n.rows.length === 1 ? { type: 'entity', row: n.rows[0] } : { type: 'item', name: n.name };
  const peek = n => set({ peek: selOf(n) });
  function pick(n) { const q = selOf(n); if (q) app.goto(q); }
  function cool() { hot = null; set({ peek: null }); app.tip(null); shown = null; light(); }
  let shown = null; const tipBox = () => document.querySelector('.tip');
  function say(e, what) { if (what) shown = what; if (!shown) return; const t = tipBox(); if (what) { app.tip(null); clear(t, what); } t.hidden = false; const w = t.offsetWidth, hh = t.offsetHeight; t.style.transform = `translate(${clamp(e.clientX - w - 14, 4, innerWidth - w - 4)}px,${clamp(e.clientY + 14, 44, innerHeight - hh - 6)}px)`; }
  const ribbon = q => { const a = G.nodes.find(n => n.id === q.es[0].from), to = q.es.map(e => [G.nodes.find(n => n.id === e.to), e.v]).sort((x, y) => y[1] - x[1]); return [h('div.tipName', icon(q.item, 18), pretty(q.item), h('span.quiet', G.say(sum(q.es.map(e => e.v))) + G.unit)), h('div.quiet', `from ${a.label || pretty(a.name)}`), to.slice(0, 7).map(([n, v]) => h('div', `${G.say(v)} to ${n.label || pretty(n.name)}`)), to.length > 7 ? h('div.quiet', `and ${to.length - 7} more`) : null]; };
  const about = n => [h('div.tipName', n.pic ? icon(n.pic, 18) : null, n.label || pretty(n.name)), n.n && n.kind !== 'in' && n.kind !== 'out' ? h('div', plural(n.n, n.kind === 'mine' ? 'drill' : n.kind === 'labs' ? 'lab' : 'machine')) : null, n.kind === 'goods' ? h('div.lanesTip.wrap', n.list.slice(0, 40).map(x => icon(x.pic, 18))) : null, n.kind === 'in' ? h('div', `${G.mute ? 'no machine with a known recipe makes it here' : 'comes in from outside'}, ${G.say(n.made ?? sum(n.out.values()))}${G.unit} used`) : null, n.kind === 'recipe' || n.kind === 'mine' ? [...n.out].map(([i, v]) => h('div', `makes ${G.say(v)}${G.unit}`, n.out.size > 1 ? ' ' + pretty(i) : '')) : null, fig === 'now' && n.share !== undefined ? h('div.quiet', `${Math.round(100 * Math.min(1, n.share))}% of what they can do at full speed`) : n.want ? h('div', { class: n.short ? 'badT' : 'quiet' }, `${G.say(n.want)}${G.unit} is wanted of it`) : null, n.in.size && n.kind !== 'goods' ? h('div.lanesTip.wrap', [...n.in].map(([i, v]) => h('span', icon(i, 16), G.say(v)))) : null];

  /** Light what belongs to the hovered or chosen thing, with all that leads to it and from it. */
  function light() {
    if (!G?.segs) return; const P = app.picked, on_ = new Set(), eds = new Set();
    let from = [], items = null, nets = null;
    if (hot?.node) from = [hot.node]; else if (hot?.seg) { hot.seg.es.forEach(e => eds.add(e)); }
    else if (P) { const rec = P.recipe || (P.sel.type === 'entity' ? app.recipeOf(P.main) : ''), it = P.item || (P.sel.type === 'entity' && !rec ? app.s.attr(P.main).resource : ''); if (rec) from = G.nodes.filter(n => n.id === rec); if (!from.length && P.net) nets = P.net; else if (it) items = it; }
    if (nets) G.edges.forEach(e => { if (e.nets?.includes(nets)) eds.add(e); }); if (items) G.edges.forEach(e => { if (e.item === items) eds.add(e); });
    if (from.length) { const walk = (id, a, b) => { const st = [id], seen = new Set(st); while (st.length) { const q = st.pop(); on_.add(q); for (const e of G.edges) if (e[a] === q) { eds.add(e); if (!seen.has(e[b])) { seen.add(e[b]); st.push(e[b]); } } } }; for (const n of from) { walk(n.id, 'to', 'from'); if (hot?.node) { for (const e of G.edges) if (e.from === n.id) { eds.add(e); on_.add(e.to); } } else walk(n.id, 'from', 'to'); } }
    for (const e of eds) { on_.add(e.from); on_.add(e.to); }
    const some = on_.size > 0; stage.classList.toggle('some', some);
    for (const q of G.segs) q.p.classList.toggle('on', some && q.es.some(e => eds.has(e))); for (const n of G.nodes) { n.el.classList.toggle('on', on_.has(n.id)); n.el.classList.toggle('me', from.includes(n) && !hot); }
  }
  const again = onFrame(draw), soon = debounce(draw, 160);
  on('pane surface insets blocks', again); on('block', soon); on('t', () => { if (state.pane) soon(); }); on('picked', onFrame(() => { if (state.pane) { draw(); } }));
  return { draw };
}

// The page's working memory: the open surface, what is derived from it, and the answers every panel asks for.
import { state, on, set, emit, sameSel } from './state.js';
import { MapView } from './view.js';
import { Paint, paintMode, paintLit, pictureOf } from './modes.js';
import { findPlaces, shapePlaces, bakeGround, bakeAreas } from './places.js';
import { Flow, handEnds } from './flow.js';
import { resolve, netOf, netsOf, netRows, netEnds, findingPlace, outward } from './select.js';
import { debounce, onFrame } from './util.js';
import { SHAPE, openBundle } from './data.js';
import { TRADE, EMPTY } from './palette.js';

export class App {
  constructor(bundle, box, server) {
    this.bundle = bundle; this.server = server || null; this.s = null; this.places = []; this.stamp = 0;
    this.laneItems = new Map(); this.laneLoad = new Map(); this.picked = null; this.lit = null;
    this.view = new MapView(this, box);
    this.repaint = onFrame(() => this.paintNow());
    on('mode', () => this.repaint());
    on('sel', () => this.choose());
    on('peek', () => this.shine());
    on('only', () => this.light());
    on('t', () => { this.freshness(); if (this.ghostsNow() !== this.ghosting) this.repaint(); });
    on('since', () => this.freshness());
    on('layers area', () => { if (state.layers.areas) this.needAreas(); if (state.layers.wires) this.needWires(); });
    on('work', w => this.workCame(w)); on('blocks', () => this.moreWires());
    if (server) { server.onchange = (files, gap) => this.changed(files, gap); server.pump(); }
  }

  async open(name) {
    const turn = this.opening = {}, s = await this.bundle.surface(name), was = this.s; if (turn !== this.opening) return;      // another was asked for meanwhile
    if (was) this.follow(was, s);
    this.s = s; this.stamp++; state.surface = s.name; s.flowOf = () => this.flow;
    this.laneItems = new Map(); this.laneLoad = new Map(); this.areas = null; this.flow_ = null; this.guess = null; this.wired = false; this.pics = null; this.marks_ = null; this.nets_ = null; this.left_ = null;
    const m = this.view.map; m.setSurface(s);
    const g = bakeGround(s.ground); if (g) m.setGround(g.cv, g.rect);
    this.paint = new Paint(s);
    this.lay();
    this.tunnels();
    this.tMax = this.bundle.play ? this.bundle.play.tick[this.bundle.play.tick.length - 1] : Math.max(1, s.lastTick);
    if (s.works.length <= 3) await Promise.all(s.works.filter(w => w.paths.length).map(w => w.load().catch(() => {})));
    this.choose(); this.paintNow(); this.freshness(); this.fetch();
    if (state.layers.areas) this.needAreas(); if (state.layers.wires) this.needWires();
    emit('surface', s);
  }
  /** The designs, a few at a time once the page is up: first what is chosen, then what is in sight, then the big ones. */
  async fetch() {
    const s = this.s, turn = this.turn = {}, mine = () => this.s === s && this.turn === turn;
    const next = () => {
      const v = this.view.seen(); let best = null, top = -1;
      for (const w of s.works) { if (w.state !== 'far' || !w.ready || !w.box || w.missed > 3) continue; const b = w.box, n = (this.picked?.block?.w === w ? 1e9 : 0) + (b[0] < v[2] && b[2] > v[0] && b[1] < v[3] && b[3] > v[1] ? 1e7 : 0) + (w.files[1] ? 1e6 : 0) + w.rows.length; if (n > top) { top = n; best = w; } }
      return best;
    };
    let cut = false; const one = async () => { for (let w; !cut && mine() && (w = next());) try { await w.load(); } catch { cut = true; } };
    await Promise.all(Array.from({ length: 6 }, one)); if (!mine()) return;
    emit('blocks'); if (cut && !this.server?.lost) setTimeout(() => mine() && this.fetch(), 1000);      // a lost server calls again itself when it is back
  }

  // ---- what the server tells ----
  /** Files were written anew. Blocks change in their place; a new map, play or reading opens the bundle again under the same view. */
  async changed(files, gap) {
    const B = this.bundle; if (!this.s) return;
    const { manifest, whole } = await B.look(files);
    if (whole || (gap && manifest.made !== B.manifest.made)) {
      const next = await openBundle(B.address), known = next.manifest.surfaces.map(s => s.name), name = known.includes(state.surface) ? state.surface : known[0];
      if (!name) return; await next.surface(name); this.bundle = next; await this.open(name); emit('bundle', next); return;
    }
    B.manifest = manifest; for (const b of manifest.blocks || []) if (b.state !== 'waiting') this.server?.asked.delete(b.id);
    const s = this.s; let lanes = false; if (gap) for (const w of s.works) w.missed = 0;
    for (const S of B.surfaces.values()) for (const [w, old] of S.renew(manifest, files)) {
      // What was already read stays on the page until its new figures are here.
      if (S === s && old.some(o => o.state === 'here') && w.paths.length) await w.load(true); if (S === s && old.some(o => o.lanes)) lanes = true;
      S.place(w); if (S === s && w.state === 'here' && !lanes) this.fill(w); if (S === s) this.news.add(w);
    }
    if (this.s !== s) return;
    if (lanes) { this.laneItems = new Map(); this.laneLoad = new Map(); this.guess = null; for (const w of s.works) this.fill(w); }
    this.tell(); if (state.sel) this.choose(); emit('manifest', manifest); this.fetch();
  }
  /** A map made anew has other rows: find the chosen piece again by its place and name. */
  follow(was, s) {
    const at = row => { if (row === null || row === undefined || row >= was.all) return -1; const r = s.cell(was.box[row * 4], was.box[row * 4 + 1]); return r >= 0 && s.nameOf(r).name === was.nameOf(row).name ? r : -1; };
    const sel = state.sel; if (sel && 'row' in sel) { const r = was.name === s.name ? at(sel.row) : -1; state.sel = r >= 0 ? { ...sel, row: r } : null; }
    state.hover = state.peek = null;
  }
  want(b) { if (b?.meta.state === 'waiting') this.server?.want(b.id); }

  lay() { this.places = findPlaces(this.s); this.shape = shapePlaces(this.s, this.places); const q = this.shape; this.view.map.setRegion(q.ids, q.w, q.h, q.rect, q.data, this.places.length); }

  news = new Set();
  workCame(w) { if (w.s !== this.s || !w.blocks.some(b => b.w === w)) return; this.fill(w); this.news.add(w); this.tell(); }
  /** What a work's lanes carry. A piece that stands in a judged block of its own goes by that one. */
  fill(w) {
    const L = w.lanes, s = this.s; if (!L) return;
    L.row.forEach((r, i) => {
      const k = L.kind[i]; if (k === 'machine' || r < 0) return; const o = s.blockOf(r)?.w; if (o && o !== w && o.files[2]) return;
      const side = L.lane[i] === 'R' ? 1 : 0, names = this.taken(r, (L.items[i] || []).map(x => L.dict.items[x]));
      if (L.cap[i]) { let f = this.laneLoad.get(r); if (!f) this.laneLoad.set(r, f = [0, 0]); const v = Math.min(1, (L.load[i] || 0) / L.cap[i]); f[side] = v; if (!L.lane[i]) f[1] = v; }
      if (names.length) { let f = this.laneItems.get(r); if (!f) this.laneItems.set(r, f = [[], []]); f[side] = names; if (!L.lane[i]) f[1] = names; }
    });
  }
  /** Tell the panels of the works that came, at most a few times a second while many do. */
  tell() {
    if (this.telling) return;
    this.telling = setTimeout(() => {
      this.telling = 0; this.told = performance.now(); const s = this.s, ws = [...this.news].filter(w => w.s === s); this.news.clear(); if (!ws.length) return;
      this.stamp++; this.nets_ = null; this.marks_ = null; this.left_ = null;
      if (s.blocks.size <= 3) this.lay();
      if (['items', 'load', 'asks', 'duty'].includes(state.mode)) this.paintNow();
      if (state.sel && !(this.picked && !ws.includes(this.picked.block?.w) && ['entity', 'net', 'instance', 'block', 'line', 'finding'].includes(state.sel.type))) this.choose();
      this.moreWires(); this.view.dirty(); emit('block', ws);
    }, Math.max(10, (this.told || 0) + 400 - performance.now()));
  }
  /** Of the items on offer to an inserter, those its machine uses, or makes. */
  taken(r, names) {
    if (names.length < 2 || this.s.nameOf(r).trade !== TRADE.hand) return names;
    const R = this.bundle.facts.recipes || {}, [a, b] = handEnds(this.s, r), use = b >= 0 && R[this.recipeOf(b)]?.in, make = a >= 0 && R[this.recipeOf(a)]?.out, only = (use || make || []).map(x => x[0]), out = names.filter(n => only.includes(n));
    return out.length ? out : names;
  }

  // ---- answers ----
  recipeOf(r) { const a = this.s.attr(r); return a.recipe || this.s.blockOf(r)?.duty?.get(r)?.recipe || ''; }
  product(name) { const r = this.bundle.facts.recipes?.[name]; return r?.out?.[0]?.[0] || name; }
  altIcon(name) { const r = this.bundle.facts.recipes?.[name]; return r?.out?.[0]?.[0] || null; }
  duty(r) { return this.s.blockOf(r)?.duty?.get(r) || null; }
  ask(r) {
    const b = this.s.blockOf(r); if (!b?.rates) return '';
    const c = b.connAt.get(r); if (c) { if (c.some(x => x.met === false && x.out < 0)) return 'short'; return c.some(x => x.asked > 0) ? 'met' : 'join'; }
    let v = ''; for (const n of netsOf(this.s, b, r)) { // a lane whose net carries all it is asked is not short, whatever its ends lack
      const q = b.rateNets.get(n), k = q?.state.id; if (!q) continue; if (k === 'short' || k === 'not-routed' || (k === 'in-part' && q.carry < q.asked * .999)) return 'short';
      if (k === 'in-part') v = 'part'; else if (v !== 'part') v = q.asked > 0 ? 'met' : v || 'join';
    }
    return v;
  }
  get flow() { return this.flow_ || (this.flow_ = new Flow(this.s)); }
  /** Items on lanes: fk's own where a block has them, else worked out from the map. */
  get allItems() {
    if (this.guess && this.guess.stamp === this.laneItems.size) return this.guess.map;
    const g = this.flow.items(this.bundle.facts, this.laneItems), out = new Map(g);
    for (const [r, v] of g) if (this.s.nameOf(r).trade === TRADE.hand) { const q = this.taken(r, v[0]); if (q !== v[0]) out.set(r, [q, q]); }
    for (const [r, v] of this.laneItems) if (v[0].length || v[1].length) out.set(r, v);
    this.guess = { map: out, stamp: this.laneItems.size }; return out;
  }
  itemsAt(r) { const it = this.allItems.get(r), o = it ? [...it[0], ...it[1]] : [], rc = this.bundle.facts.recipes?.[this.recipeOf(r)]; if (rc) o.push(...rc.out.map(x => x[0])); const q = this.s.attr(r).resource; if (q) o.push(q); return [...new Set(o)]; }
  rowsOfItem(name) { const out = [], R = this.bundle.facts.recipes || {}; for (let r = 0; r < this.s.n; r++) { const rc = R[this.recipeOf(r)]; if (this.itemsAt(r).includes(name) || rc?.in.some(i => i[0] === name)) out.push(r); } return out; }
  isDark(r) { this.needAreas(); return !!this.areas && (this.darkSet || (this.darkSet = new Set(this.areas.dark))).has(r); }
  trace(row, way) {
    const b = this.s.blockOf(row), nodes = b?.nodesOf?.get(row), R = this.bundle.facts.recipes || {}, rc = R[this.recipeOf(row)];
    // Only what it uses, or makes: a lane that carries something else is no part of the answer.
    const want = new Set(rc ? (way === 'up' ? rc.in : rc.out).map(x => x[0]) : this.itemsAt(row)), any = l => !want.size || !l?.length || l.some(i => want.has(i));
    const lane = (l, side) => any(l && !l[side]?.length && l[1 - side]?.length ? ['nothing'] : l?.[side]);
    const pass = (r, side) => { const o = this.s.nameOf(r), q = R[this.recipeOf(r)]; if (q) return any((way === 'up' ? q.out : q.in).map(x => x[0])); return o.trade === TRADE.belt || o.trade === TRADE.hand ? lane(this.allItems.get(r), side) : true; };
    if (!nodes) return this.flow.trace(row, way, pass);
    // fk's lane graph inside the block, the map's beyond it.
    const g = b[way], dist = new Map([[row, 0]]), seen = new Set(nodes); let front = nodes, k = 0;
    while (front.length) { k++; const nx = []; for (const v of front) { const r = b.lanes.row[v]; if (r !== row && (r < 0 || b.lanes.kind[v] === 'machine')) continue; for (let e = g.start[v]; e < g.start[v + 1]; e++) { const t = g.to[e]; if (seen.has(t)) continue; seen.add(t); const q = b.lanes.row[t]; if (q < 0 || !pass(q, b.lanes.lane[t] === 'R' ? 1 : 0)) continue; if (!dist.has(q)) dist.set(q, k); nx.push(t); } } front = nx; }
    for (const [r, d] of this.flow.trace(row, way, pass)) if (!dist.has(r)) dist.set(r, d);
    return dist;
  }
  netRows(block, net) { return netRows(this.s.blocks.get(block), net, this.s); }
  /** Every net of the surface with its figures, one row each. */
  netList() {
    if (this.nets_) return this.nets_;
    const out = [], s = this.s;
    for (const w of s.works) for (const b of w.state === 'here' ? [w.blocks[0]] : w.blocks) {
      if (w.state === 'here') for (const o of w.nets.values()) { const q = o.rate; out.push({ block: b.id, net: o.net, items: [...o.items], fluid: o.fluid, rows: o.rows.length, asked: q ? q.asked : undefined, carry: q ? q.carry : undefined, met: q ? q.met : undefined, leaks: q ? q.leaks.length : 0, cut: q?.cut || [], cls: q?.cls || '', bound: q?.bound || '', reason: q?.reason || '', where: q?.where || '', state: q?.state || null, judged: !!q, inner: o.net.includes('/') }); }
      else { const n = new Map(); for (const r of b.rows) if (s.net[r] >= 0) for (const a of s.netParts[s.net[r]].all) n.set(a, (n.get(a) || 0) + 1); for (const [net, rows] of n) out.push({ block: b.id, net, items: [], rows, cut: [], leaks: 0, cls: '', bound: '', reason: '', judged: false }); }
    }
    return this.nets_ = out;
  }
  /** Findings with a place, for the marks. */
  findingMarks() {
    if (!this.marks_) {
      this.marks_ = [];
      for (const w of this.s.works) if (w.rates) w.rates.findings.forEach((f, i) => { const b = w.blocks[0]; const p = findingPlace(b, f); if (!p.box) return; this.marks_.push({ x: (p.box[0] + p.box[2] + 1) / 2, y: (p.box[1] + p.box[3] + 1) / 2, bad: !f.warning && !f.out, code: f.out ? 'left-out' : f.code, say: `${f.code}: ${f.msg}`, sel: { type: 'finding', block: b.id, code: f.code, i } }); });
    }
    return state.findingKind ? this.marks_.filter(m => m.code === state.findingKind) : this.marks_;
  }
  /** The pieces designs place here and nothing has: [{w, i, box, name}]. */
  leftOut() { return this.left_ || (this.left_ = this.s.works.flatMap(w => (w.leftOut || []).map((x, i) => ({ w, i, box: x.box, name: x.name, row: x.row, layout: x.layout })).filter(o => !(o.row >= 0)))); }
  leftAt(x, y) { if (!state.layers.left) return null; const t = state.t ?? Infinity, l = this.leftOut().find(o => x >= o.box[0] && y >= o.box[1] && x <= o.box[2] && y <= o.box[3] && o.w.half <= t); return l ? { type: 'left', block: l.w.blocks[0].id, i: l.i } : null; }
  markAt(p) { const m = (this.view.marks || []).find(m => Math.hypot(m.x - p[0], m.y - p[1]) < m.r); return m ? m.sel : null; }
  newsOf(p) { const b = this.s.blocks.get(p.block); return b && p.sel.type === 'block' ? b.news : ''; }

  // ---- colours ----
  ghostsNow() { return !!this.s?.live && (state.t === null || !this.bundle.play || Math.abs(state.t - this.s.live.tick) < 1800) && this.s.live.tick >= this.s.lastTick; }
  paintNow() {
    const s = this.s, m = this.view.map; if (!s || !this.paint) return;
    this.ghosting = this.ghostsNow();
    this.pics = this.pics || Array.from({ length: s.all }, (_, r) => pictureOf(s, r));
    paintMode(this.paint, state.mode, { iconId: n => m.icons.id(n), pics: this.pics, laneItems: state.mode === 'items' ? this.allItems : this.laneItems, laneLoad: this.laneLoad, product: n => this.product(n), ask: r => this.ask(r), duty: r => this.duty(r), tMax: this.tMax, ghostsFromLive: this.ghosting });
    m.icons.onLearn = debounce(() => this.repaint(), 200);
    for (const k of ['a', 'l', 'r', 'icon']) m.paint(k, this.paint[k]);
    this.light(); emit('painted');
  }
  choose() {
    if (!this.s) return;
    this.picked = resolve(state.sel, this);
    const b = this.picked?.block; if (b) { this.want(b); if (b.state === 'far' && b.w.paths.length) b.load(); }
    this.shine(); emit('picked', this.picked);
  }
  /** Light what is chosen, or what the pointer rests on in a panel. */
  shine() {
    if (!this.s) return;
    const from = state.peek && !sameSel(state.peek, state.sel) ? resolve(state.peek, this) : this.picked;
    this.lit = null;
    if (from && from.dim && from.rows.length) {
      const mask = new Uint8Array(this.s.all); for (const r of from.rows) mask[r] = 255; if (from.main >= 0) mask[from.main] = 255;
      const b = from.block, net = from.net && ['net', 'entity'].includes(from.sel.type) ? from.net : null;
      this.lit = { mask, rows: from.rows, ends: net ? netEnds(b, net) : null, cuts: net ? b?.rateNets?.get(net)?.cut : null, from };
      if (from.trace) { const top = Math.max(1, ...from.trace.values()); for (const [r, d] of from.trace) mask[r] = 255 - 110 * d / top; }
    }
    this.light();
  }
  light() { if (!this.paint) return; paintLit(this.paint, this.lit?.mask || null, state.only); this.view.map.paint('lit', this.paint.lit); this.view.dirty(); emit('lit'); }
  freshness() { this.fresh = state.t !== null && state.since === null ? Math.max(2 * 3600, this.tMax * .012) : 0; this.view.dirty(); }

  needAreas() { if (!this.areas && this.s) { this.areas = bakeAreas(this.s) || { dark: [], boxes: [[], [], [], []], none: true }; this.darkSet = null; if (this.areas.data) this.view.map.setAreas(this.areas.data, this.areas.w, this.areas.h, this.areas.rect); this.view.dirty(); } }
  moreWires = debounce(() => { if (this.wired) { this.wired = false; this.needWires(); emit('painted'); } }, 200);
  needWires() {
    if (this.wired) return; this.wired = true; const s = this.s, seg = [], col = [], opt = [], C = { copper: [222, 128, 74, 190], red: [232, 72, 66, 230], green: [88, 200, 92, 230] };
    this.wireCount = { copper: 0, red: 0, green: 0, blocks: s.works.filter(w => w.design?.wires?.length).flatMap(w => w.blocks).length };
    for (const w of s.works) for (const [p, q, c] of w.design?.wires || []) { if (p < 0 || q < 0) continue; const o = c === 'red' ? -.12 : c === 'green' ? .12 : 0; seg.push(s.cx(p) + o, s.cy(p) + o, s.cx(q) + o, s.cy(q) + o); col.push(...(C[c] || C.copper)); opt.push(1.25, 0, Math.max(s.tick[p], s.tick[q]), 3e38); this.wireCount[c]++; }
    this.view.map.setLines('wires', { seg, col, opt }); this.view.dirty();
  }
  tunnels() {
    const s = this.s, seg = [], col = [], opt = [];
    for (let r = 0; r < s.n; r++) { const m = s.mate[r]; if (m < r) continue; const belt = s.nameOf(r).shape === SHAPE.under; seg.push(s.cx(r), s.cy(r), s.cx(m), s.cy(m)); col.push(...(belt ? [150, 162, 170, 80] : [80, 150, 172, 90])); opt.push(belt ? 2 : 1.5, .5, Math.max(s.tick[r], s.tick[m]), Math.min(s.until[r], s.until[m], 3e38)); }
    this.view.map.setLines('tunnels', { seg, col, opt });
  }

  // ---- moves ----
  frame(sel) { const r = resolve(sel || state.sel, this); if (r?.box) this.view.fit(r.box, { pad: r.rows.length < 4 ? .3 : .82 }); }
  /** Choose a thing and bring it into sight. */
  goto(sel) { set({ peek: null, sel }); const r = this.picked; if (r?.box) this.view.show(r.box); }
  stepOut(under) { const sel = state.sel; if (!sel) { if (under) set({ sel: under }); return; } const o = outward(sel, this); set({ sel: o }); if (o) { const r = this.picked; if (r?.box) this.view.show(r.box); } }
  tip() {}
}
export { netOf, netsOf, TRADE, EMPTY };

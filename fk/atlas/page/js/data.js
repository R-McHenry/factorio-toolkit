// Reading a bundle: the map as typed arrays, and a design's files when it is looked into.
// The format is fk's docs/BUNDLE.md. Rows are the ids of everything here.
// A `Work` is one design with the figures it was judged to; a `Block` is one layout made from it. Most works have one
// block; a design pasted in parts has several, and its nets run through all of them.
import { tradeOf, TRADE } from './palette.js';
import { emit } from './state.js';
import { pretty, plural, rate } from './util.js';

export const SHAPE = { box: 0, belt: 1, under: 2, splitter: 3, hand: 4, machine: 5, pole: 6, pipe: 7, ptg: 8, chest: 9, drill: 10, turret: 11, mine: 12, beacon: 13, port: 14 };
const SHAPES = {
  'transport-belt': 'belt', 'underground-belt': 'under', splitter: 'splitter', inserter: 'hand', 'electric-pole': 'pole', pipe: 'pipe', 'heat-pipe': 'pipe', 'pipe-to-ground': 'ptg',
  container: 'chest', 'logistic-container': 'chest', 'infinity-container': 'chest', 'mining-drill': 'drill', 'ammo-turret': 'turret', 'electric-turret': 'turret', 'fluid-turret': 'turret',
  'land-mine': 'mine', beacon: 'beacon', roboport: 'port', 'assembling-machine': 'machine', furnace: 'machine', lab: 'machine', 'rocket-silo': 'machine', wall: 'box',
};
const DIRECTED = new Set(['transport-belt', 'underground-belt', 'splitter', 'inserter', 'pipe-to-ground', 'mining-drill']);
/** Which kinds a pipe joins on to. */
const WET = new Set(['pipe', 'pipe-to-ground', 'storage-tank', 'pump', 'offshore-pump', 'boiler', 'generator', 'infinity-pipe', 'valve']);
const HOT = new Set(['heat-pipe', 'reactor', 'boiler']);

export const DX = { 0: 0, 4: 1, 8: 0, 12: -1 }, DY = { 0: -1, 4: 0, 8: 1, 12: 0 };

async function json(url, optional) {
  let r = await fetch(url);
  for (let k = 0; r.status === 503 && k < 8; k++) { await new Promise(ok => setTimeout(ok, 120)); r = await fetch(url); }   // the server is writing it
  if (!r.ok) { if (optional) return null; throw new Error(`${r.status} for ${url}`); }
  return r.json();
}

export async function openBundle(address) {
  const base = new URL(address.endsWith('/') ? address : address + '/', location.href);
  const manifest = await json(new URL('manifest.json', base));
  const b = new Bundle(base, manifest, address);
  const jobs = [json(b.url(manifest.facts || 'facts.json'), true).then(f => { b.facts = f || { entities: {}, recipes: {} }; })];
  if (manifest.play) jobs.push(json(b.url(manifest.play), true).then(p => { b.play = p; }));
  b.liveReady = Promise.all((manifest.live || []).map(l => json(b.url(l.file), true)));
  await Promise.all(jobs);
  return b;
}

export class Bundle {
  constructor(base, manifest, address) { this.base = base; this.manifest = manifest; this.address = address; this.surfaces = new Map(); this.blocks = new Map(); this.play = null; this.facts = null; }
  url(p) { return new URL(p, this.base); }
  missing(part) { return (this.manifest.missing || []).find(m => m.part === part); }

  async surface(name) {
    if (this.surfaces.has(name)) return this.surfaces.get(name);
    const m = this.manifest.surfaces.find(s => s.name === name) || this.manifest.surfaces[0];
    const [map, past, ground, lives] = await Promise.all([json(this.url(m.map)), m.past ? json(this.url(m.past), true) : null, m.ground ? json(this.url(m.ground), true) : null, this.liveReady]);
    const s = new Surface(this, m, past?.n ? withPast(map, past) : map, ground);
    s.lives = (lives || []).filter(l => l && l.surface === m.name).sort((a, b) => a.tick - b.tick);
    if (s.lives.length) s.setLive(s.lives.length - 1);
    this.surfaces.set(name, s);
    return s;
  }
  /** The manifest as it is now, and whether more than the figures of blocks changed since this one. */
  async look(files) {
    const m = await json(this.url('manifest.json')), one = o => JSON.stringify([o.facts, o.play, o.live, o.surfaces, (o.blocks || []).map(b => b.id)]);
    const whole = [this.manifest.facts || 'facts.json', this.manifest.play, ...(this.manifest.live || []).map(l => l.file), ...this.manifest.surfaces.flatMap(s => [s.map, s.past, s.ground])];
    return { manifest: m, whole: one(m) !== one(this.manifest) || files.some(f => whole.includes(f)) };
  }
}

/** The map with the pieces since taken away after it: rows from `map.n` on, which stand only at the times they did. */
function withPast(map, past) {
  const D = map.dict, P = past.dict, dict = { ...D }, one = (list, key) => { const at = new Map(list.map((v, i) => [key(v), i])); return v => { const k = key(v); let i = at.get(k); if (i === undefined) { at.set(k, i = list.length); list.push(v); } return i; }; };
  const turn = {}; for (const [k, key] of [['names', v => v.name], ['nets', v => v], ['attrs', v => JSON.stringify(v)], ['pastes', v => v]]) { dict[k] = D[k].slice(); const f = one(dict[k], key); turn[k] = P[k].map(f); }
  const by = (a, t) => a.map(v => v < 0 ? -1 : t[v]), out = { ...map, dict, gone: past.gone };
  for (const k of ['key', 'at', 'box', 'd', 'tick', 'built']) out[k] = map[k].concat(past[k]);
  out.name = map.name.concat(by(past.name, turn.names)); out.net = map.net.concat(by(past.net, turn.nets)); out.attrs = map.attrs.concat(by(past.attrs, turn.attrs)); out.paste = map.paste.concat(by(past.paste, turn.pastes));
  out.block = map.block.concat(past.block.map(v => v < 0 ? -1 : D.blocks.indexOf(P.blocks[v])));
  return out;
}

export class Surface {
  /** `n` is how many pieces stand; `all` counts the ones since taken away too, whose rows follow. */
  constructor(bundle, meta, map, ground) {
    this.bundle = bundle; this.meta = meta; this.name = meta.name; this.ground = ground;
    const n = this.n = map.n, all = this.all = map.key.length, D = this.dict = map.dict; this.gone = map.gone || [];
    this.key = map.key; this.at = map.at;
    this.box = Int16Array.from(map.box);
    this.nameId = Uint16Array.from(map.name);
    this.net = Int32Array.from(map.net);
    this.attrs = Int32Array.from(map.attrs);
    this.blockId = Int32Array.from(map.block);
    this.paste = Int32Array.from(map.paste);
    this.tick = Float32Array.from(map.tick, v => v ?? -1);
    this.built = Float32Array.from(map.built, v => v ?? -1);
    this.d = Int8Array.from(map.d);

    const facts = bundle.facts.entities || {};
    this.names = D.names.map(o => ({ ...o, trade: tradeOf(o.name, o.kind), shape: SHAPE[SHAPES[o.kind] || (['generator', 'boiler', 'reactor', 'storage-tank', 'accumulator', 'solar-panel', 'radar', 'cargo-landing-pad', 'electric-energy-interface', 'offshore-pump', 'pump'].includes(o.kind) ? 'machine' : 'box')], facts: facts[o.name] || {} }));
    // A layout leaves out a direction of north, so a belt, an inserter or a drill with none points north.
    for (let i = 0; i < all; i++) if (this.d[i] < 0 && DIRECTED.has(this.names[this.nameId[i]].kind)) this.d[i] = 0;

    let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    const reach = i => { const b = i * 4; if (this.box[b] < x0) x0 = this.box[b]; if (this.box[b + 1] < y0) y0 = this.box[b + 1]; if (this.box[b + 2] > x1) x1 = this.box[b + 2]; if (this.box[b + 3] > y1) y1 = this.box[b + 3]; };
    for (let i = 0; i < n; i++) reach(i);
    this.bounds = n ? [x0, y0, x1, y1] : (meta.box || ground?.box || [0, 0, 1, 1]);
    if (!n) [x0, y0, x1, y1] = this.bounds; for (let i = n; i < all; i++) reach(i);
    this.gx = x0 - 6; this.gy = y0 - 6; this.gw = x1 - x0 + 13; this.gh = y1 - y0 + 13;
    this.buildGrid();
    this.buildJoins();
    this.blocks = this.makeBlocks();
    this.netParts = D.nets.map(splitNet);
    this.lastTick = this.tick.reduce((a, b) => Math.max(a, b), this.gone.reduce((a, b) => Math.max(a, b), -1));
    this.live = null;
  }

  nameOf(r) { return this.names[this.nameId[r]]; }
  attr(r) { return this.attrs[r] < 0 ? {} : this.dict.attrs[this.attrs[r]]; }
  netName(r) { return this.net[r] < 0 ? '' : this.dict.nets[this.net[r]]; }
  blockName(r) { return this.blockId[r] < 0 ? '' : this.dict.blocks[this.blockId[r]]; }
  pasteName(r) { return this.paste[r] < 0 ? '' : this.dict.pastes[this.paste[r]]; }
  recipe(r) { return this.attr(r).recipe || ''; }
  cx(r) { return (this.box[r * 4] + this.box[r * 4 + 2] + 1) / 2; }
  cy(r) { return (this.box[r * 4 + 1] + this.box[r * 4 + 3] + 1) / 2; }

  /** What stands in each cell. Where a later paste replaced a piece, the later one, and `until` says when the first went. */
  buildGrid() {
    const { n, gw, gh, gx, gy, box, tick } = this, g = this.grid = new Int32Array(gw * gh).fill(-1);
    this.until = new Float32Array(this.all).fill(Infinity);
    this.under = new Map();
    this.gone.forEach((t, k) => { const i = n + k; this.until[i] = t; for (let y = box[i * 4 + 1]; y <= box[i * 4 + 3]; y++) for (let x = box[i * 4]; x <= box[i * 4 + 2]; x++) { const c = (y - gy) * gw + x - gx; (this.under.get(c) || this.under.set(c, []).get(c)).push(i); } });
    for (let i = 0; i < n; i++) for (let y = box[i * 4 + 1]; y <= box[i * 4 + 3]; y++) for (let x = box[i * 4]; x <= box[i * 4 + 2]; x++) {
      const c = (y - gy) * gw + x - gx, o = g[c];
      if (o < 0) { g[c] = i; continue; }
      const [old, now] = tick[o] <= tick[i] ? [o, i] : [i, o];
      g[c] = now;
      if (tick[now] > tick[old]) this.until[old] = Math.min(this.until[old], tick[now]);
      if (!this.under.has(c)) this.under.set(c, []);
      if (!this.under.get(c).includes(old)) this.under.get(c).push(old);
    }
  }
  cell(x, y) { const X = x - this.gx, Y = y - this.gy; return X < 0 || Y < 0 || X >= this.gw || Y >= this.gh ? -1 : this.grid[Y * this.gw + X]; }
  /** Is it on the map at a time? */
  stands(r, t) { return this.tick[r] <= t && (t < this.until[r] || this.until[r] === Infinity); }
  /** What stood in a cell at a time. */
  pick(x, y, t = Infinity) {
    const r = this.cell(x, y);
    if (r >= 0 && this.tick[r] <= t) return r;
    const u = this.under.get((y - this.gy) * this.gw + x - this.gx);
    if (u) for (const o of u) if (this.tick[o] <= t && t < this.until[o]) return o;
    return -1;
  }

  /** Belts that turn, pipes that join, undergrounds with their other end: what the drawing and the tracing need. */
  buildJoins() {
    const { n, all, box, d } = this, form = this.form = new Uint8Array(all), mate = this.mate = new Int32Array(all).fill(-1);
    const out = (r, x, y) => { // does the belt-like r put items into cell x,y?
      const k = this.nameOf(r).kind, f = d[r];
      if (k === 'transport-belt' || (k === 'underground-belt' && this.attr(r).ug === 'out')) return box[r * 4] + DX[f] === x && box[r * 4 + 1] + DY[f] === y;
      if (k === 'splitter') { for (let Y = box[r * 4 + 1]; Y <= box[r * 4 + 3]; Y++) for (let X = box[r * 4]; X <= box[r * 4 + 2]; X++) if (X + DX[f] === x && Y + DY[f] === y) return true; }
      return false;
    };
    for (let i = 0; i < all; i++) {
      const nm = this.nameOf(i), k = nm.kind, x = box[i * 4], y = box[i * 4 + 1], f = d[i];
      if (k === 'transport-belt') {
        if (f % 4) continue;
        const at = g => { const r = this.cell(x + DX[g], y + DY[g]); return r >= 0 && r !== i && out(r, x, y); };
        if (!at((f + 8) % 16)) { const L = at((f + 12) % 16), R = at((f + 4) % 16); if (L !== R) form[i] = L ? 1 : 2; }
      } else if (k === 'underground-belt') {
        const isIn = this.attr(i).ug === 'in';
        form[i] = isIn ? 1 : 2;
        if (isIn && i < n) { const far = nm.facts.max_distance || 9; for (let s = 1; s <= far; s++) { const r = this.cell(x + DX[f] * s, y + DY[f] * s); if (r >= 0 && this.nameId[r] === this.nameId[i] && d[r] === f) { if (this.attr(r).ug === 'out') { mate[i] = r; mate[r] = i; } break; } } }
      } else if (k === 'pipe-to-ground') {
        const g = (f + 8) % 16, far = nm.facts.max_distance || 10;
        if (mate[i] < 0 && i < n) for (let s = 1; s <= far; s++) { const r = this.cell(x + DX[g] * s, y + DY[g] * s); if (r >= 0 && this.nameId[r] === this.nameId[i]) { if (d[r] === g) { mate[i] = r; mate[r] = i; } if (d[r] % 8 === f % 8) break; } }
      } else if (k === 'pipe' || k === 'heat-pipe') {
        const set = k === 'pipe' ? WET : HOT;
        [0, 4, 8, 12].forEach((g, bit) => {
          const r = this.cell(x + DX[g], y + DY[g]);
          if (r < 0) return;
          const kk = this.nameOf(r).kind;
          if (kk === 'pipe-to-ground' ? k === 'pipe' && d[r] === (g + 8) % 16 : set.has(kk) || (k === 'pipe' && /^(chemical-plant|oil-refinery)$/.test(this.nameOf(r).name))) form[i] |= 1 << bit;
        });
      }
    }
  }

  makeBlocks() {
    const all = new Map();
    for (const b of this.bundle.manifest.blocks || []) if (b.surface === this.name) { const B = new Block(this, b); all.set(b.id, B); this.bundle.blocks.set(b.id, B); }
    const rows = this.dict.blocks.map(() => []);
    for (let i = 0; i < this.n; i++) if (this.blockId[i] >= 0) rows[this.blockId[i]].push(i);
    this.dict.blocks.forEach((id, i) => {
      if (!all.has(id)) { const B = new Block(this, { id, surface: this.name, entities: rows[i].length }); all.set(id, B); }
      all.get(id).rows = rows[i];
    });
    this.works = sameWork([...all.values()]).map(bs => new Work(this, bs));
    for (const w of this.works) w.take();
    return all;
  }
  /** The blocks as a newer manifest says them. Returns the works to put in the place of those that changed: [new, the old ones]. */
  renew(manifest, files) {
    const hit = new Set(files), was = new Map([...this.blocks.values()].map(b => [b.id, b.w]));
    for (const m of manifest.blocks || []) { const b = this.blocks.get(m.id); if (b) b.meta = m; }
    const out = [];
    for (const bs of sameWork([...this.blocks.values()])) {
      if (bs.every(b => b.meta.state === 'waiting' && was.get(b.id).rates)) continue;      // judged again: the figures of before stay until the new ones come
      const w = new Work(this, bs), old = [...new Set(bs.map(b => was.get(b.id)))], o = old[0];
      if (old.length === 1 && o.sign === w.sign && !o.paths.some(p => hit.has(p))) continue;
      out.push([w, old]);
    }
    return out;
  }
  /** Put a work in the place of others. */
  place(w) { const gone = new Set(w.blocks.map(b => b.w)); w.take(); this.works = this.works.filter(o => !gone.has(o) || o.blocks.some(b => b.w === o)); this.works.push(w); }
  blockOf(r) { return this.blockId[r] < 0 ? null : this.blocks.get(this.dict.blocks[this.blockId[r]]); }

  setLive(i) {
    const L = this.live = this.lives[i] || null;
    if (!L) return;
    const w = L.dict.doing, st = L.dict.state;
    L.word = r => (L.state[r] >= 0 && st[L.state[r]] === 'ghost' ? 'ghost' : L.doing[r] >= 0 && L.doing[r] !== null ? w[L.doing[r]] : null);
    L.isGhost = r => L.state[r] >= 0 && st[L.state[r]] === 'ghost';
    L.held = r => { const a = L.holds[r]; if (!a) return []; const o = []; for (let k = 0; k < a.length; k += 3) o.push({ place: L.dict.place[a[k]], item: L.dict.items[a[k + 1]], n: a[k + 2] }); return o; };
  }
}

/** 'a|b' is a on the left lane and b on the right; 'a+b' is both on both. */
export function splitNet(name) {
  const lanes = String(name).split('|');
  const L = lanes[0].split('+'), R = (lanes[1] ?? lanes[0]).split('+');
  return { L, R, all: [...new Set([...L, ...R])], split: lanes.length > 1 };
}

const PARTS = ['design', 'rates', 'lanes', 'cover'];
/** Pieces by a short name: 3 drills, 1 medium electric pole, 5 pieces. */
export function pieces(list) {
  const names = new Set(list.map(x => x.name)); return plural(list.length, list.every(x => /mining-drill$/.test(x.name)) ? 'drill' : names.size === 1 ? pretty([...names][0]) : 'piece');
}
/** Pieces a design places and its layouts lack, in words: 3 drills left out, 2 chests of another paste. */
export const fateOf = x => x.row >= 0 ? 'row' : x.layout ? 'layout' : 'gone';
export function lacking(list) {
  const say = { gone: 'left out', layout: 'not pasted', row: 'of another paste' };
  return Object.keys(say).map(k => [k, list.filter(x => fateOf(x) === k)]).filter(([, l]) => l.length).map(([k, l]) => `${pieces(l)} ${say[k]}`).join(' and ');
}
/** The ends of a net that fk could not join: their names as far as it lists them, and how many there are. */
function looseEnds(net, findings) {
  const f = findings.find(x => x.code === 'partly-connected' && x.where === net.net), text = (f ? f.msg.replace(/^not connected: /, '') : net.reason || '').replace(/ \.\.\. (\d+) more$/, ''), more = f ? +(/ \.\.\. (\d+) more$/.exec(f.msg)?.[1] || 0) : 0;
  const names = text.split('; ').map(p => /^(\S+?) ?-> ?(\S+?):/.exec(p)).filter(Boolean).map(m => m[1] === '*' ? m[2] : m[1]); return { names, n: names.length + more };
}
/** What fk found of a net, in words: {id, word, long, cls, say}. A net can carry all it is asked and still have ends that nothing joins. */
function netState(n, conns, findings, left) {
  const full = !(n.asked > 0) || n.carry >= n.asked * .999, rest = full ? `The rest gets the full ${rate(n.asked)}/s.` : n.carry > 0 ? `${rate(n.carry)} of the ${rate(n.asked)}/s asked arrives.` : 'Nothing arrives.';
  if (n.met !== false) return n.leaks?.length ? { id: 'leaks', word: 'Leaks', long: 'Leaks', cls: 'bad', say: `${rate(n.asked)}/s is asked and can come, and it runs into ${plural(n.leaks.length, 'place')} where it should not.` } : n.asked > 0 ? { id: 'met', word: 'Met', long: 'Met', cls: 'ok', say: '' } : { id: 'joined', word: 'Joined', long: 'Joined', cls: 'dim', say: '' };
  if (n.routed === false) return { id: 'not-routed', word: 'Not routed', long: 'Not routed', cls: 'bad', say: `${rate(n.asked)}/s is asked and no route is there to carry it.` };
  if (n.connected === false) {
    const unmet = conns.filter(c => c.met === false), out = [...new Set(unmet.filter(c => c.out >= 0).map(c => c.out))].map(i => left[i]);
    if (unmet.length && unmet.every(c => c.out >= 0)) return { id: 'left-out', word: 'Left out', long: `Joined but for ${lacking(out)}`, cls: 'warn', say: rest };
    const L = looseEnds(n, findings), k = L.n || unmet.length;
    return { id: 'in-part', word: 'In part', long: 'Joined only in part', cls: 'bad', say: `${k} of its ${plural(conns.length, 'end')} ${k === 1 ? 'is' : 'are'} not joined${k <= 3 && L.names.length === k ? ' (' + L.names.join(', ') + ')' : ''}. ${rest}` };
  }
  return { id: 'short', word: 'Short', long: 'Short', cls: 'bad', say: `${rate(n.carry)} of the ${rate(n.asked)}/s asked can come.` };
}

/** Blocks gathered by the files they share. */
function sameWork(blocks) {
  const by = new Map(); for (const b of blocks) { const k = b.meta.design || '#' + b.id; (by.get(k) || by.set(k, []).get(k)).push(b); }
  return [...by.values()].map(bs => bs.sort((a, b) => (b.meta.design || '').includes(`/${b.id}/`) - (a.meta.design || '').includes(`/${a.id}/`) || b.rows.length - a.rows.length));
}

/** Pieces of a design on the map, by the instance each belongs to: all of a work's, or one block's. */
class Pieces {
  /** The tick its first piece stood. */
  get since() { let t = this.since_; if (t === undefined) { t = Infinity; for (const r of this.rows) if (this.s.tick[r] < t) t = this.s.tick[r]; this.since_ = t; } return t; }
  /** The tick from which half of it stood. */
  get half() { let t = this.half_; if (t === undefined) { const l = Array.from(this.rows, r => this.s.tick[r]).sort((a, b) => a - b); this.half_ = t = l.length ? l[l.length >> 1] : Infinity; } return t; }
  /** Find the instance of each row: the longest instance path its key starts with. */
  sort(s, w) {
    this.instOf = new Map(); this.instRows = w.inst.map(() => []); this.routed = []; this.covered = []; this.first = new Map();
    for (const r of this.rows) {
      const key = s.key[r];
      let p = key, i = -1;
      while (i < 0) { const f = w.byPath.get(p); if (f !== undefined) { i = f; break; } const c = p.lastIndexOf('/'); if (c < 0) break; p = p.slice(0, c); }
      this.instOf.set(r, i);
      if (i >= 0) this.instRows[i].push(r); else if (key[0] === '~') this.routed.push(r); else this.covered.push(r);
    }
    this.total = w.inst.map((x, i) => this.instRows[i].length);
    for (let i = w.inst.length - 1; i >= 0; i--) if (w.inst[i].parent >= 0 && w.inst[i].parent < i) this.total[w.inst[i].parent] += this.total[i];
    // Boxes for the instances that have none: around what they hold.
    this.boxes = w.inst.map(x => x.box ? x.box.slice() : null);
    for (let i = w.inst.length - 1; i >= 0; i--) if (!this.boxes[i]) { let b = boxOf(s, this.instRows[i]); for (const k of w.kids[i]) b = join(b, this.boxes[k]); this.boxes[i] = b; }
  }
  /** The tick its first piece stood. */
  firstAt(i) { let t = this.first.get(i); if (t === undefined) { t = Infinity; for (const r of this.rowsUnder(i)) if (this.s.tick[r] < t) t = this.s.tick[r]; this.first.set(i, t); } return t; }
  rowsUnder(i) { const out = [], go = k => { for (const r of this.instRows[k]) out.push(r); this.kids[k].forEach(go); }; go(i); return out; }
}

export class Block extends Pieces {
  constructor(surface, meta) { super(); this.s = surface; this.meta = meta; this.id = meta.id; this.rows = []; this.w = null; }
  get label() { return this.id.replace(/_/g, ' '); }
  has(part) { return !!this.meta[part]; }
  load() { return this.w.load().catch(() => {}); }
  portRow(i) { return this.w.portRow(i); }
  portCell(i) { return this.w.portCell(i); }
  /** The block its design's figures are listed under. */
  get lead() { return this.w.blocks[0]; }
  /** fk's word on it: {key, word, cls, say, how, brief}, or null where the bundle says nothing. */
  get verdict() {
    const m = this.meta, v = /^(?:verdict: )?(\w+)\s*(?:\((.*)\))?/.exec(m.verdict || ''), W = this.w, known = W?.state === 'here' && !!W.rates;
    if (v) {
      const parts = (v[2] || '').split(', ').filter(x => x && !/^0 /.test(x));
      // Short by nothing but pieces that were left out: known from the rates, and until they are read from fk's count of what is wrong.
      const but = v[1] !== 'short' ? '' : known ? W.but && lacking(W.but) : m.left_out && parts.every(p => / unresolved$/.test(p)) ? plural(m.left_out, 'piece') + ' left out' : '';
      if (but) return { key: 'left-out', word: `Complete but for ${but}`, cls: 'warn', say: 'every other ask is met', brief: but };
      const say = (known && v[1] === 'short' && W.wrong) || parts.map(p => p.replace(/^1 unresolved$/, '1 net not joined in full').replace(/^(\d+) unresolved$/, '$1 nets not joined in full')).join(', ') || (v[1] === 'complete' ? 'every ask is met' : '');
      return { key: v[1], word: v[1][0].toUpperCase() + v[1].slice(1), cls: { complete: 'ok', short: 'bad' }[v[1]] || 'warn', say, brief: say };
    }
    if (m.state === 'waiting') return { key: 'waiting', word: 'Waiting', cls: 'wait', say: 'fk has yet to judge it' };
    if (m.state === 'none') return { key: 'not-judged', word: 'Not judged', cls: 'none', say: m.why || '', how: m.how || '' };
    return null;
  }
  get news() { return this.verdict?.cls || ''; }
}
// What a block's design knows is the work's: every block of it answers with the same.
for (const k of [...PARTS, 'state', 'inst', 'byPath', 'kids', 'tops', 'ports', 'portByPath', 'rateNets', 'connOf', 'connAt', 'duty', 'nets', 'pathNet', 'nodesOf', 'down', 'up', 'lit', 'wrote', 'faults', 'leftOut'])
  Object.defineProperty(Block.prototype, k, { get() { return this.w[k]; }, set(v) { this.w[k] = v; } });

export class Work extends Pieces {
  constructor(surface, blocks) {
    super(); this.s = surface; this.blocks = blocks; this.state = 'far';
    this.rows = blocks.length === 1 ? blocks[0].rows : blocks.flatMap(b => b.rows);
    const m = blocks[0].meta; this.files = PARTS.map(p => m[p] || null); this.paths = this.files.filter(Boolean);
    this.sign = JSON.stringify([blocks.map(b => b.id), this.files, m.state || 'ready']);
  }
  /** Become the work of its blocks. */
  take() { for (const b of this.blocks) { b.w = this; if (this.state === 'here') this.share(b); } }
  share(b) { if (this.blocks.length === 1) for (const k of ['instOf', 'instRows', 'routed', 'covered', 'total', 'boxes', 'first']) b[k] = this[k]; else b.sort(this.s, this); }
  /** Is there something to fetch that will not soon be written anew? */
  get ready() { return this.paths.length > 0 && this.blocks[0].meta.state !== 'waiting'; }
  get box() { return this.box_ || (this.box_ = boxOf(this.s, this.rows)); }
  /** Fetch the design's files once; everybody waiting is told with 'work'. */
  load(quiet) {
    if (this.job) return this.job;
    this.state = 'loading';
    const b = this.s.bundle;
    return this.job = Promise.all(this.files.map(p => p ? json(b.url(p), true) : null)).then(([design, rates, lanes, cover]) => {
      this.design = design; this.rates = rates; this.lanes = lanes; this.cover = cover;
      this.index();
      this.state = 'here';
      for (const x of this.blocks) if (x.w === this) this.share(x);
      if (!quiet) emit('work', this);
      return this;
    }).catch(e => { this.state = 'far'; this.job = null; this.missed = (this.missed || 0) + 1; throw e; });      // cut off: it can be asked for again
  }
  index() {
    const s = this.s, D = this.design;
    this.inst = D?.instances || [];
    this.byPath = new Map(this.inst.map((x, i) => [x.path, i]));
    this.kids = this.inst.map(() => []);
    this.tops = [];
    this.inst.forEach((x, i) => (x.parent >= 0 ? this.kids[x.parent] : this.tops).push(i));
    this.ports = D?.ports || [];
    this.portByPath = new Map(this.ports.map((p, i) => [p.path, i]));
    this.sort(s, this);

    // Rates by net, by row and by port.
    const R = this.rates;
    this.rateNets = new Map(); this.connOf = new Map(); this.connAt = new Map(); this.duty = new Map();
    if (R) {
      for (const n of R.nets) this.rateNets.set(n.net, n);
      R.connections.forEach(c => {
        if (!this.connOf.has(c.net)) this.connOf.set(c.net, []);
        this.connOf.get(c.net).push(c);
        const m = this.portRow(c.port);
        c.row = m;
        if (m >= 0) { if (!this.connAt.has(m)) this.connAt.set(m, []); this.connAt.get(m).push(c); }
      });
      for (const m of R.machines) if (m.row >= 0) this.duty.set(m.row, m);
    }
    this.indexWrong(D, R);
    // Nets as the design names them, gathered under the name they go by when joined.
    this.nets = new Map();
    const net = k => { if (!this.nets.has(k)) this.nets.set(k, { net: k, paths: [], items: new Set(), rows: [], fluid: false, rate: this.rateNets.get(k) || null }); return this.nets.get(k); };
    for (const n of D?.nets || []) { const o = net(n.joined || n.path); o.paths.push(n); if (n.fluid) o.fluid = true; for (const c of n.connections || []) for (const i of (c.items || []).flat()) o.items.add(i); }
    for (const k of this.rateNets.keys()) net(k);
    this.pathNet = new Map(); for (const o of this.nets.values()) { this.pathNet.set(o.net, o.net); for (const p of o.paths) this.pathNet.set(p.path, o.net); }
    for (const r of this.rows) if (s.net[r] >= 0) for (const a of s.netParts[s.net[r]].all) { const o = net(this.pathNet.get(a) || a); o.rows.push(r); this.pathNet.set(a, o.net); }

    this.indexLanes();
  }

  /** What is wrong, net by net, with the ends of pieces the layout does not have told from the rest. */
  indexWrong(D, R) {
    const left = this.leftOut = D?.left_out || []; this.but = null; this.wrong = ''; if (!R) return;
    for (const c of R.connections) c.out = this.ports[c.port]?.left_out ?? -1;
    for (const n of R.nets) n.state = netState(n, this.connOf.get(n.net) || [], R.findings, left);
    for (const f of R.findings) f.out = !f.warning && (f.code === 'partly-connected' ? this.rateNets.get(f.where)?.state.id === 'left-out' : (this.ports[this.portByPath.get(f.where)]?.left_out ?? -1) >= 0);
    const unmet = R.connections.filter(c => c.met === false), of = id => R.nets.filter(n => n.state.id === id), tell = (id, one, many) => { const l = of(id); return l.length === 1 ? `net ${l[0].net} ${one}` : l.length ? `${l.length} nets ${many}` : ''; };
    if (unmet.length && unmet.every(c => c.out >= 0) && !['not-routed', 'in-part', 'short', 'leaks'].some(id => of(id).length)) this.but = [...new Set(unmet.map(c => c.out))].map(i => left[i]);
    this.wrong = [tell('not-routed', 'is not routed', 'not routed'), tell('in-part', 'is joined only in part', 'joined only in part'), tell('short', 'is short', 'short'), tell('leaks', 'leaks', 'leak')].filter(Boolean).join(', ');
  }

  indexLanes() {
    const L = this.lanes;
    this.nodesOf = new Map();
    if (!L) return;
    L.row.forEach((r, i) => { if (r < 0) return; if (!this.nodesOf.has(r)) this.nodesOf.set(r, []); this.nodesOf.get(r).push(i); });
    const m = L.row.length, E = L.edges, ne = E.length / 3;
    const csr = (a, b) => { const start = new Int32Array(m + 1); for (let i = 0; i < ne; i++) start[E[i * 3 + a] + 1]++; for (let i = 0; i < m; i++) start[i + 1] += start[i]; const at = start.slice(), to = new Int32Array(ne); for (let i = 0; i < ne; i++) to[at[E[i * 3 + a]]++] = E[i * 3 + b]; return { start, to }; };
    this.down = csr(0, 1); this.up = csr(1, 0);
  }

  /** The entity behind a port: its machine, or what stands in its first cell or at its edge. */
  portRow(i) {
    const p = this.ports[i];
    if (!p) return -1;
    if (p.machine >= 0 && p.machine !== null) return p.machine;
    const c = this.portCell(i);
    return c ? this.s.cell(c[0], c[1]) : -1;
  }
  portCell(i) {
    const p = this.ports[i];
    if (!p) return null;
    if (p.edge) return [p.edge[0], p.edge[1], p.edge[2]];
    if (p.cells && p.cells.length) { const c = p.cells[(p.cells.length / 2) | 0]; return [c[0], c[1]]; }
    return null;
  }
}

export const join = (a, b) => !a ? b : !b ? a : [Math.min(a[0], b[0]), Math.min(a[1], b[1]), Math.max(a[2], b[2]), Math.max(a[3], b[3])];
export function boxOf(s, rows) {
  if (!rows || !rows.length) return null;
  let a = 1e9, b = 1e9, c = -1e9, d = -1e9; const B = s.box;
  for (const r of rows) { const k = r * 4; if (B[k] < a) a = B[k]; if (B[k + 1] < b) b = B[k + 1]; if (B[k + 2] > c) c = B[k + 2]; if (B[k + 3] > d) d = B[k + 3]; }
  return [a, b, c, d];
}
export { TRADE };

// The lane graph read off the map itself: which lane hands on to which. A block with lanes.json has fk's own graph,
// and that one is used there; this one serves every block and base that has none, and the ways between blocks.
import { DX, DY, SHAPE } from './data.js';
import { TRADE } from './palette.js';

/** Nodes are row*2 (left lane, or the whole of a machine) and row*2+1 (right lane). */
export class Flow {
  constructor(s) {
    this.s = s;
    const from = [], to = [], E = (a, b) => { from.push(a); to.push(b); };
    const { box, d } = s, two = r => { const h = s.nameOf(r).shape; return h === SHAPE.belt || h === SHAPE.under || h === SHAPE.splitter; };
    this.two = two;
    const give = (r, x, y, f) => { // a belt end of r, facing f, reaches cell x,y
      const t = s.cell(x, y); if (t < 0 || t === r || !two(t)) return;
      const g = d[t], sh = s.nameOf(t).shape;
      if ((g + 8) % 16 === f) return;
      if (g === f) { if (sh === SHAPE.under && s.form[t] === 2) return; E(r * 2, t * 2); E(r * 2 + 1, t * 2 + 1); return; }
      if (sh === SHAPE.splitter) return;
      if (sh === SHAPE.belt && s.form[t]) { E(r * 2, t * 2); E(r * 2 + 1, t * 2 + 1); return; }
      const left = f === (g + 4) % 16;            // it comes from t's left when it moves to t's right
      E(r * 2, t * 2 + (left ? 0 : 1)); E(r * 2 + 1, t * 2 + (left ? 0 : 1));
    };
    for (let r = 0; r < s.n; r++) {
      const nm = s.nameOf(r), k = r * 4, f = d[r], x = box[k], y = box[k + 1];
      if (nm.shape === SHAPE.belt || (nm.shape === SHAPE.under && s.form[r] === 2)) give(r, x + DX[f], y + DY[f], f);
      else if (nm.shape === SHAPE.under) { if (s.mate[r] >= 0) { E(r * 2, s.mate[r] * 2); E(r * 2 + 1, s.mate[r] * 2 + 1); } }
      else if (nm.shape === SHAPE.splitter) { for (let Y = y; Y <= box[k + 3]; Y++) for (let X = x; X <= box[k + 2]; X++) give(r, X + DX[f], Y + DY[f], f); }
      else if (nm.shape === SHAPE.hand) {
        const R = /long-handed/.test(nm.name) ? 2 : 1, p = s.cell(x + DX[f] * R, y + DY[f] * R), q = s.cell(x - DX[f] * R, y - DY[f] * R);
        if (p >= 0) { E(p * 2, r * 2); if (two(p)) E(p * 2 + 1, r * 2); }
        if (q >= 0) {
          if (!two(q)) E(r * 2, q * 2);
          else { const g = d[q], m = (f + 8) % 16;     // m: the way the item moves
            if (g === m) E(r * 2, q * 2 + 1); else if (g === f) E(r * 2, q * 2); else E(r * 2, q * 2 + (g === (m + 4) % 16 ? 0 : 1)); }   // the far lane
        }
      } else if (nm.shape === SHAPE.drill && nm.name !== 'pumpjack') {
        const mx = (x + box[k + 2]) >> 1, my = (y + box[k + 3]) >> 1;
        const X = f === 4 ? box[k + 2] + 1 : f === 12 ? x - 1 : mx, Y = f === 8 ? box[k + 3] + 1 : f === 0 ? y - 1 : my, q = s.cell(X, Y);
        if (q >= 0) { if (!two(q)) E(r * 2, q * 2); else { const g = d[q]; if (g % 8 === f % 8) { E(r * 2, q * 2); E(r * 2, q * 2 + 1); } else E(r * 2, q * 2 + (g === (f + 4) % 16 ? 1 : 0)); } }   // the near lane
      }
    }
    const m = s.n * 2, csr = (a, b) => { const st = new Int32Array(m + 1); for (const v of a) st[v + 1]++; for (let i = 0; i < m; i++) st[i + 1] += st[i]; const at = st.slice(), o = new Int32Array(a.length); for (let i = 0; i < a.length; i++) o[at[a[i]]++] = b[i]; return { start: st, to: o }; };
    this.down = csr(from, to); this.up = csr(to, from); this.edges = from.length;
  }

  /** Everything a row feeds ('down') or is fed by ('up'), with the number of steps. Stops at machines and chests.
      pass(row, side) leaves out lanes that carry something else. */
  trace(row, way, pass = () => true) {
    if (row >= this.s.n) return new Map([[row, 0]]);      // it no longer stands
    const g = this[way], s = this.s, dist = new Map(), seen = new Set([row * 2, row * 2 + 1]); let front = [...seen], k = 0;
    dist.set(row, 0);
    while (front.length) {
      const nx = []; k++;
      for (const v of front) {
        const r = v >> 1; if (r !== row && this.ends(r)) continue;
        for (let e = g.start[v]; e < g.start[v + 1]; e++) { const t = g.to[e]; if (seen.has(t)) continue; seen.add(t); if (!pass(t >> 1, t & 1)) continue; if (!dist.has(t >> 1)) dist.set(t >> 1, k); nx.push(t); }
      }
      front = nx;
    }
    return dist;
  }
  /** Rows reached from many at once. */
  reach(rows, way) {
    const g = this[way], src = new Set(rows), seen = new Uint8Array(this.s.n * 2), out = new Set(rows); let front = []; for (const r of rows) { front.push(r * 2, r * 2 + 1); seen[r * 2] = seen[r * 2 + 1] = 1; }
    while (front.length) { const nx = []; for (const v of front) { const r = v >> 1; if (!src.has(r) && this.ends(r)) continue; for (let e = g.start[v]; e < g.start[v + 1]; e++) { const t = g.to[e]; if (!seen[t]) { seen[t] = 1; out.add(t >> 1); nx.push(t); } } } front = nx; }
    return out;
  }
  /** What lies on the way from some rows to others. With nothing to start from, all that leads there. */
  between(from, to) { const U = this.reach(to, 'up'); if (!from.length) return U; const D = this.reach(from, 'down'), out = new Set(); for (const r of D) if (U.has(r)) out.add(r); return out; }
  ends(r) { const t = this.s.nameOf(r).trade; return t !== TRADE.belt && t !== TRADE.hand; }

  /** Items on each lane, worked out from what drills, machines and chests put on: row -> [left names, right names]. */
  items(facts, given) {
    const s = this.s, on = new Map(), queue = [], R = facts.recipes || {}, smelt = new Map();
    for (const k in R) if (/-plate$|^stone-brick$/.test(k) && R[k].in?.length === 1) smelt.set(R[k].in[0][0], k);
    const put = (v, item) => { let q = on.get(v); if (!q) on.set(v, q = []); if (q.includes(item) || q.length >= 6) return; q.push(item); queue.push([v, item]); };
    const outs = r => { const a = s.attr(r), rc = R[a.recipe]; return rc ? rc.out.map(o => o[0]) : []; };
    const emitFrom = (r, items) => { for (let e = this.down.start[r * 2]; e < this.down.start[r * 2 + 1]; e++) for (const i of items) put(this.down.to[e], i); };
    const ore = oreUnder(s);
    for (let r = 0; r < s.n; r++) {
      const nm = s.nameOf(r), a = s.attr(r);
      if (nm.shape === SHAPE.drill) { const o = a.resource || ore(r); if (o) emitFrom(r, [o]); }
      else if (nm.shape === SHAPE.machine) { const o = outs(r); if (o.length) emitFrom(r, o); }
      else if (nm.shape === SHAPE.chest) { const w = wants(a); if (w.length) emitFrom(r, w); }
    }
    if (given) for (const [r, it] of given) { it[0].forEach(i => put(r * 2, i)); it[1].forEach(i => put(r * 2 + 1, i)); }
    let guard = 0;
    while (queue.length && guard++ < 4e6) {
      const [v, item] = queue.pop(), r = v >> 1, nm = s.nameOf(r);
      if (!this.two(r) && nm.shape !== SHAPE.hand) {                       // it has arrived
        if (nm.kind === 'furnace' && !s.recipe(r) && smelt.has(item)) emitFrom(r, [smelt.get(item)]);
        else if (nm.shape === SHAPE.chest && !wants(s.attr(r)).length) emitFrom(r, [item]);
        continue;
      }
      if (nm.shape === SHAPE.hand) { const f = filters(s.attr(r)); if (f && !f.includes(item)) continue; }
      for (let e = this.down.start[v]; e < this.down.start[v + 1]; e++) {
        const t = this.down.to[e], q = t >> 1;
        if (nm.shape === SHAPE.hand && !this.two(q)) { const rc = R[s.recipe(q)]; if (rc && !rc.in.some(i => i[0] === item)) continue; }
        if (this.two(r) && s.nameOf(q).shape === SHAPE.hand) {             // a hand takes only what its machine can use
          let use = false; for (let k = this.down.start[q * 2]; k < this.down.start[q * 2 + 1]; k++) { const m = this.down.to[k] >> 1, rc = R[s.recipe(m)]; if (!rc || rc.in.some(i => i[0] === item)) use = true; }
          if (!use) continue;
        }
        put(t, item);
      }
    }
    const out = new Map();
    for (const [v, q] of on) { const r = v >> 1; if (!this.two(r) && s.nameOf(r).shape !== SHAPE.hand) continue; if (!out.has(r)) out.set(r, [[], []]); const o = out.get(r); if (this.two(r)) o[v & 1] = q; else { o[0] = q; o[1] = q; } }
    return out;
  }
}
/** What an inserter takes from and gives to: two rows, -1 for nothing there. */
export function handEnds(s, r) { const R = /long-handed/.test(s.nameOf(r).name) ? 2 : 1, x = s.box[r * 4], y = s.box[r * 4 + 1], f = s.d[r]; return [s.cell(x + DX[f] * R, y + DY[f] * R), s.cell(x - DX[f] * R, y - DY[f] * R)]; }
export function filters(a) { if (!a.filters || a.use_filters === 'false') return null; try { return JSON.parse(a.filters).map(f => f.name).filter(Boolean); } catch { return null; } }
export function wants(a) { if (!a.request_filters) return []; try { return (JSON.parse(a.request_filters).sections || []).flatMap(q => (q.filters || []).map(f => f.name)).filter(Boolean); } catch { return []; } }

/** Which ore lies under a drill, from the ground when the map does not say. */
function oreUnder(s) {
  const res = s.ground?.resources; if (!res) return () => null;
  const at = new Map(); for (const k in res) { const a = res[k]; for (let i = 0; i < a.length; i += 3) at.set(a[i] * 100003 + a[i + 1], k); }
  return r => { const n = {}, b = r * 4; let best = null; for (let y = s.box[b + 1]; y <= s.box[b + 3]; y++) for (let x = s.box[b]; x <= s.box[b + 2]; x++) { const k = at.get(x * 100003 + y); if (k) { n[k] = (n[k] || 0) + 1; if (!best || n[k] > n[best]) best = k; } } return best; };
}

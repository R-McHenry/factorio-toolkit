// What the colours mean. Each mode gives every entity a colour, two lane colours, a picture and a class;
// the legend is the list of classes, counted over what is in view.
import { TRADES, TRADE, CHEST, tierOf, itemColor, loadColor, EMPTY, NONE, GOOD, WARN, BAD, statusOf, ageColor } from './palette.js';
import { rgb, mix, pretty, time, clamp } from './util.js';
import { SHAPE } from './data.js';

export const MODES = [
  { id: 'kind', label: 'Kind', hint: 'What each piece is' },
  { id: 'items', label: 'Items', hint: 'What each lane carries and each machine makes' },
  { id: 'load', label: 'Load', hint: 'How full each lane is, against the most it can carry', needs: 'lanes' },
  { id: 'asks', label: 'Asks', hint: 'Which connections get the rate they ask for', needs: 'rates' },
  { id: 'duty', label: 'Duty', hint: 'The share of the time each machine will run', needs: 'rates' },
  { id: 'live', label: 'Live', hint: 'What each piece was doing when the game was read', needs: 'live' },
  { id: 'age', label: 'Age', hint: 'When each piece was pasted', needs: 'play' },
];

const PLAIN = rgb('#5d666d'), QUIET = rgb('#414a50');
const isLane = sh => sh === SHAPE.belt || sh === SHAPE.under || sh === SHAPE.splitter;
const isMachine = nm => [TRADE.smelt, TRADE.make, TRADE.chem, TRADE.sci, TRADE.space].includes(nm.trade);

export class Paint {
  constructor(s) {
    const n = s.all; this.s = s;
    this.a = new Uint8Array(n * 4); this.l = new Uint8Array(n * 4); this.r = new Uint8Array(n * 4); this.icon = new Uint16Array(n * 4); this.lit = new Uint8Array(n * 4); this.cls = new Int16Array(n);
    this.classes = [];
  }
  put(arr, r, c, a = 1) { const k = r * 4; arr[k] = c[0]; arr[k + 1] = c[1]; arr[k + 2] = c[2]; arr[k + 3] = a * 255; }
}

/** Which picture stands for an entity: its recipe, what it mines, or itself. */
export function pictureOf(s, r) {
  const nm = s.nameOf(r), at = s.attr(r);
  if (at.recipe) return at.recipe;
  if (nm.kind === 'mining-drill' && at.resource) return at.resource;
  if (nm.kind === 'logistic-container' && at.request_filters) { try { const f = JSON.parse(at.request_filters).sections?.[0]?.filters?.[0]?.name; if (f) return f; } catch { /* not a filter list */ } }
  if ([SHAPE.pole, SHAPE.pipe, SHAPE.ptg, SHAPE.mine, SHAPE.hand, SHAPE.belt, SHAPE.under, SHAPE.splitter, SHAPE.port, SHAPE.beacon].includes(nm.shape)) return '';
  return nm.name;
}

/** Fill the paint for a mode. env: {iconId, laneItems, live, tMax} */
export function paintMode(p, mode, env) {
  const s = p.s, list = [], index = new Map();
  const cls = (id, label, color, extra) => { let i = index.get(id); if (i === undefined) { i = list.length; index.set(id, i); list.push({ id: String(id), label, color, ...extra }); } return i; };
  p.l.fill(0); p.r.fill(0); p.icon.fill(0);
  const pic = env.pics || (env.pics = s.names.length ? Array.from({ length: s.all }, (_, r) => pictureOf(s, r)) : []);
  for (let r = 0; r < s.all; r++) { const k = r * 4; p.icon[k] = env.iconId(pic[r]); p.lit[k] = 255; p.lit[k + 1] = 0; p.lit[k + 2] = 255; }
  const both = (r, c, a) => { p.put(p.l, r, c, a); p.put(p.r, r, c, a); };

  if (mode === 'items') {
    const NOITEM = cls('none', 'Not known', PLAIN);
    for (let r = 0; r < s.all; r++) {
      const nm = s.nameOf(r), k = r * 4, it = env.laneItems.get(r); let main = '';
      if (it && (it[0].length || it[1].length)) {
        const n = s.box[k] + s.box[k + 1], pickOf = a => a.length ? a[((n % a.length) + a.length) % a.length] : '';
        const L = pickOf(it[0]), R = pickOf(it[1]);
        main = L || R;
        if (isLane(nm.shape)) { p.put(p.l, r, L ? itemColor(L) : EMPTY, L ? .85 : 0); p.put(p.r, r, R ? itemColor(R) : EMPTY, R ? .85 : 0); p.icon[k + 1] = env.iconId(L); p.icon[k + 2] = env.iconId(R); }
      } else if (isLane(nm.shape)) both(r, EMPTY, .1);
      if (!main && (isMachine(nm) || nm.kind === 'mining-drill') && pic[r] !== nm.name) main = env.product(pic[r]);
      if (main) { p.put(p.a, r, itemColor(main)); p.cls[r] = cls(main, pretty(main), itemColor(main), { icon: main }); }
      else { p.put(p.a, r, QUIET); p.cls[r] = NOITEM; }
    }
  } else if (mode === 'load') {
    const B = [cls('full', 'Full', loadColor(1)), cls('high', '85% and over', loadColor(.9)), cls('mid', '50 to 85%', loadColor(.66)), cls('low', 'Under 50%', loadColor(.3)), cls('empty', 'Nothing flows', EMPTY), cls('none', 'No figure', NONE)];
    for (let r = 0; r < s.all; r++) {
      const nm = s.nameOf(r), f = env.laneLoad.get(r);
      if (!f) { p.put(p.a, r, NONE); both(r, NONE, .25); p.cls[r] = B[5]; continue; }
      const m = Math.max(f[0], f[1]);
      p.put(p.a, r, m > 0 ? loadColor(m) : EMPTY);
      p.put(p.l, r, f[0] > 0 ? loadColor(f[0]) : EMPTY, f[0] > 0 ? .25 + .75 * Math.min(1, f[0]) : .05);
      p.put(p.r, r, f[1] > 0 ? loadColor(f[1]) : EMPTY, f[1] > 0 ? .25 + .75 * Math.min(1, f[1]) : .05);
      p.cls[r] = B[m >= .995 ? 0 : m >= .85 ? 1 : m >= .5 ? 2 : m > 0 ? 3 : 4];
    }
  } else if (mode === 'asks') {
    const S = cls('short', 'Short of its ask', BAD), P = cls('part', 'Gets its ask, on a net joined only in part', WARN), M = cls('met', 'Gets what it asks', GOOD), J = cls('join', 'Joined, asks for no rate', rgb('#6b8f9c')), N = cls('none', 'Asks for nothing', NONE);
    for (let r = 0; r < s.all; r++) { const v = env.ask(r); const c = v === 'short' ? BAD : v === 'part' ? WARN : v === 'met' ? GOOD : v === 'join' ? rgb('#6b8f9c') : NONE; p.put(p.a, r, c); both(r, c, v ? .6 : .2); p.cls[r] = v === 'short' ? S : v === 'part' ? P : v === 'met' ? M : v === 'join' ? J : N; }
  } else if (mode === 'duty') {
    const ramp = ['#2a4a66', '#2f6f9c', '#4a9bd0', '#8cc9ee', '#dff1fc'].map(rgb), lab = ['Under 20%', '20 to 40%', '40 to 60%', '60 to 80%', '80% and over'];
    const C = lab.map((l, i) => cls('d' + i, l, ramp[i])).reverse().reverse(), N = cls('none', 'No figure', NONE);
    for (let r = 0; r < s.all; r++) {
      const m = env.duty(r);
      if (!m) { p.put(p.a, r, NONE); both(r, NONE, .25); p.cls[r] = N; continue; }
      const i = clamp(Math.floor(m.duty * 5), 0, 4); p.put(p.a, r, ramp[i]); p.put(p.l, r, ramp[4]); p.lit[r * 4 + 2] = Math.round(clamp(m.duty, 0, 1) * 254); p.cls[r] = C[i];
    }
  } else if (mode === 'live' && s.live) {
    const L = s.live;
    for (let r = 0; r < s.all; r++) {
      const w = L.word(r), nm = s.nameOf(r), k = r * 4;
      if (w === null) { p.put(p.a, r, NONE); p.cls[r] = cls('unread', 'Not read', NONE); continue; }
      if (isLane(nm.shape) && w !== 'ghost') {
        const on = [null, null], n = [0, 0];
        for (const x of L.held(r)) { const m = /^lane(\d)$/.exec(x.place); if (m) { const q = (m[1] - 1) % 2; n[q] += x.n; if (!on[q]) on[q] = x.item; } }
        [p.l, p.r].forEach((arr, q) => { p.put(arr, r, on[q] ? itemColor(on[q]) : EMPTY, on[q] ? .35 + .65 * Math.min(1, n[q] / 4) : .05); p.icon[k + 1 + q] = on[q] ? env.iconId(on[q]) : 0; });
        const any = on[0] || on[1]; p.put(p.a, r, any ? mix(itemColor(any), PLAIN, .35) : QUIET);
        p.cls[r] = any ? cls('carry', 'Belt with items on it', rgb('#9aa6ad')) : cls('bare', 'Belt, empty', QUIET);
        continue;
      }
      const [label, color] = statusOf(w), c = rgb(color);
      p.put(p.a, r, c); p.cls[r] = cls(w || 'standing', label, c);
      if (L.progress[r] !== null && L.progress[r] !== undefined && isMachine(nm)) { p.put(p.l, r, c); p.lit[k + 2] = Math.round(clamp(L.progress[r], 0, 1) * 254); }
    }
  } else if (mode === 'age') {
    const last = Math.max(1, env.tMax), step = [1, 2, 5, 10, 15, 30, 60, 120, 180, 240, 360, 720].map(m => m * 3600).find(m => last / m <= 8) || 1440 * 3600;
    for (let r = 0; r < s.all; r++) {
      const t = s.tick[r];
      if (t < 0) { p.put(p.a, r, NONE); both(r, NONE, .25); p.cls[r] = cls('none', 'Not in the record', NONE); continue; }
      const c = ageColor(t / last), b = Math.floor(t / step); p.put(p.a, r, c); both(r, c, .6);
      p.cls[r] = cls('a' + b, `${b ? time(b * step) : 'start'} to ${time((b + 1) * step)}`, ageColor(Math.min(1, (b + .5) * step / last)), { order: b });
    }
    list.forEach((c, i) => { c.at = i; });
  } else {
    for (let r = 0; r < s.all; r++) {
      const nm = s.nameOf(r), t = nm.trade;
      let c = TRADES[t].rgb; if (CHEST[nm.name]) c = CHEST[nm.name];
      if (t === TRADE.belt) { const q = tierOf(nm.name); c = mix(c, q, .18); both(r, mix(PLAIN, q, .3), .55); }
      p.put(p.a, r, c); p.cls[r] = cls(TRADES[t].id, TRADES[t].label, TRADES[t].rgb, { order: t });
    }
  }
  p.classes = list;
  // Ghosts of the reading, when the map stands at the reading's moment.
  if (env.ghostsFromLive && s.live) for (let r = 0; r < s.all; r++) if (s.live.isGhost(r)) p.lit[r * 4 + 1] = 255;
}

/** Light what belongs to the selection, or to one class of the legend; everything else goes grey. */
export function paintLit(p, mask, only) {
  const n = p.s.all; let i = only === null ? -1 : p.classes.findIndex(c => c.id === only);
  for (let r = 0; r < n; r++) p.lit[r * 4] = mask ? mask[r] : i >= 0 ? (p.cls[r] === i ? 255 : 0) : 255;
}

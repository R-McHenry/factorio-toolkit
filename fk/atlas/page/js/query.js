// Search: names and conditions. `inserter status=no_power`, `net met=no`, `recipe=pipe`, `duty<0.5 block=steelworks`.
import { TRADES } from './palette.js';
import { netOf } from './select.js';
import { splitNet } from './data.js';

const norm = v => String(v ?? '').toLowerCase().replace(/[\s_]+/g, '-');

/** What can be asked of an entity. `list` fields may hold several values. */
export const FIELDS = {
  name: { say: 'the piece', get: (a, r) => a.s.nameOf(r).name },
  kind: { say: 'its type', get: (a, r) => [a.s.nameOf(r).kind, TRADES[a.s.nameOf(r).trade].label] },
  recipe: { say: 'what it makes', get: (a, r) => a.recipeOf(r) },
  item: { say: 'an item made, mined or carried', get: (a, r) => a.itemsAt(r) },
  net: { say: 'its net', get: (a, r) => { const n = a.s.netName(r); return n ? [n, ...splitNet(n).all] : []; } },
  block: { say: 'its block', get: (a, r) => a.s.blockName(r) },
  verdict: { say: "fk's word on its block: complete, left-out, short, unchecked, waiting, not-judged", get: (a, r) => { const v = a.s.blockOf(r)?.verdict; return v ? [v.key, v.word] : ''; } },
  paste: { say: 'the paste that placed it', get: (a, r) => a.s.pasteName(r) },
  key: { say: 'its path in the design', get: (a, r) => a.s.key[r], loose: true },
  status: { say: 'what it was doing', get: (a, r) => a.s.live?.word(r) },
  holds: { say: 'an item in it', get: (a, r) => a.s.live ? a.s.live.held(r).map(x => x.item) : [] },
  lacks: { say: 'an item it waits for', get: (a, r) => (a.s.live?.awaits?.[r] || []).map(x => x[0]) },
  module: { say: 'a module in it', get: (a, r) => modules(a.s.attr(r)) },
  met: { say: 'its asks met: yes, no', get: (a, r) => { const v = a.ask(r); return v === 'short' || v === 'part' ? 'no' : v === 'met' ? 'yes' : ''; } },
  limit: { say: 'what limits the machine', get: (a, r) => a.duty(r)?.limit },
  duty: { say: 'share of the time it runs, 0 to 1', num: true, get: (a, r) => a.duty(r)?.duty },
  load: { say: 'how full its fuller lane is, 0 to 1', num: true, get: (a, r) => { const f = a.laneLoad.get(r); return f ? Math.max(f[0], f[1]) : undefined; } },
  x: { say: 'column', num: true, get: (a, r) => a.s.at[r * 2] }, y: { say: 'row', num: true, get: (a, r) => a.s.at[r * 2 + 1] },
  minute: { say: 'the minute it was pasted', num: true, get: (a, r) => a.s.tick[r] < 0 ? undefined : a.s.tick[r] / 3600 },
  power: { say: 'reached by a pole: yes, no', get: (a, r) => a.isDark(r) ? 'no' : 'yes' },
};
export const modules = a => { if (!a.items) return []; try { return JSON.parse(a.items).map(i => i.id?.name || i.name).filter(Boolean); } catch { return []; } };

export const NET_FIELDS = {
  name: { get: n => n.net }, block: { get: n => n.block }, item: { get: n => n.items }, met: { get: n => n.met === true ? 'yes' : n.met === false ? 'no' : '' },
  state: { get: n => n.state?.id || '' }, asked: { num: true, get: n => n.asked }, carry: { num: true, get: n => n.carry }, limit: { get: n => [n.bound, n.cls, n.cut.length ? 'full' : ''] }, leaks: { num: true, get: n => n.leaks }, pieces: { num: true, get: n => n.rows },
};

export function parse(q) {
  const terms = []; let kind = 'entity';
  for (const tok of String(q).match(/"[^"]*"|\S+/g) || []) {
    const m = /^([a-z]+)(!=|<=|>=|=|<|>|:)(.*)$/i.exec(tok.replace(/"/g, ''));
    if (m) terms.push({ f: m[1].toLowerCase(), op: m[2], v: m[3].split(',').map(norm) });
    else if (!terms.length && /^nets?$/i.test(tok)) kind = 'net';
    else terms.push({ word: norm(tok.replace(/"/g, '')) });
  }
  return { kind, terms, bad: terms.filter(t => t.f && !(kind === 'net' ? NET_FIELDS : FIELDS)[t.f]).map(t => t.f) };
}
function test(field, t, got) {
  if (field.num) { const v = parseFloat(t.v[0]); if (got === undefined || got === null) return false; return t.op === '<' ? got < v : t.op === '>' ? got > v : t.op === '<=' ? got <= v : t.op === '>=' ? got >= v : t.op === '!=' ? got !== v : Math.abs(got - v) < 1e-9; }
  const all = (Array.isArray(got) ? got : [got]).filter(x => x !== undefined && x !== null && x !== '').map(norm);
  const hit = all.some(g => t.v.some(v => t.op === ':' || field.loose ? g.includes(v) : v.includes('*') ? new RegExp('^' + v.replace(/[.+?^${}()|[\]\\]/g, '\\$&').replace(/\*/g, '.*') + '$').test(g) : g === v));
  return t.op === '!=' ? !hit : hit;
}

const memo = new WeakMap();
export function runQuery(q, app) {
  let m = memo.get(app.s); if (!m || m.stamp !== app.stamp) memo.set(app.s, m = { stamp: app.stamp, map: new Map() });
  if (m.map.has(q)) return m.map.get(q);
  const P = parse(q), rows = [], nets = [], s = app.s;
  if (P.terms.length && !P.bad.length) {
    if (P.kind === 'net') {
      for (const n of app.netList()) if (P.terms.every(t => t.word ? norm(n.net + ' ' + n.block + ' ' + n.items.join(' ')).includes(t.word) : test(NET_FIELDS[t.f], t, NET_FIELDS[t.f].get(n)))) nets.push(n);
      const set = new Set(); for (const n of nets) for (const r of app.netRows(n.block, n.net)) set.add(r); rows.push(...set);
    } else {
      const words = P.terms.filter(t => t.word), conds = P.terms.filter(t => t.f);
      const nameHit = words.map(w => s.names.map(n => norm(n.name).includes(w.word) || norm(TRADES[n.trade].label).includes(w.word)));
      for (let r = 0; r < s.n; r++) {
        let ok = true;
        for (let i = 0; i < words.length && ok; i++) ok = nameHit[i][s.nameId[r]] || norm(app.recipeOf(r)).includes(words[i].word) || norm(s.blockName(r)).includes(words[i].word) || norm(netOf(s, null, r) || '').includes(words[i].word);
        for (let i = 0; i < conds.length && ok; i++) { const F = FIELDS[conds[i].f]; ok = test(F, conds[i], F.get(app, r)); }
        if (ok) rows.push(r);
      }
    }
  }
  const out = { rows, nets, kind: P.kind, bad: P.bad };
  m.map.set(q, out);
  return out;
}

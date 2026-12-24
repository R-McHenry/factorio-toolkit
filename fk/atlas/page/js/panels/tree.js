// Blocks, then the modules inside them. Pointing at a row lights it on the map, clicking selects it.
import { state, set, on } from '../state.js';
import { h, clear, css, onFrame, plural } from '../util.js';
import { TRADES } from '../palette.js';
import { findingPlace } from '../select.js';

export function treePanel(app, el) {
  const open = new Set(), list = h('div.list'); el.append(list);
  let rowOf = new Map();

  /** Short ends inside each module, carried up to its parents. */
  const faults = b => {
    if (b.faults) return b.faults; const n = new Int32Array(b.inst.length);
    const bump = i => { while (i >= 0 && i !== undefined) { n[i]++; i = b.inst[i].parent; } };
    for (const c of b.rates?.connections || []) if (c.met === false && c.out < 0) bump(b.ports[c.port]?.inst ?? -1);
    for (const f of b.rates?.findings || []) if (!f.warning && !f.out && f.code !== 'short') bump(findingPlace(b, f).inst);
    return b.faults = n;
  };
  const row = (id, depth, o) => {
    const kids = o.kids, r = h('div.row', { class: o.sel && isSel(o.sel) ? 'on' : '', style: { '--d': depth }, onmouseenter: () => o.sel && set({ peek: o.sel }), onclick: e => { if (kids && (e.target.closest('.tw') || !o.sel)) { flip(id); return; } app.goto(o.sel); }, ondblclick: () => o.sel && app.frame(o.sel), title: o.title || '' },
      h('span.tw', kids ? (open.has(id) ? '▾' : '▸') : ''), o.color ? h('i.chip', { style: { background: css(o.color) } }) : null, h('span.name', o.label, o.of ? h('em', o.of) : null, o.wait ? h('em.wait', o.wait) : null), o.bad ? h('span.badN', { title: `${plural(o.bad, 'end')} short or at fault inside` }, o.bad) : null, h('span.n', o.n?.toLocaleString('en') ?? ''));
    if (o.sel) rowOf.set(keyOf(o.sel), r);
    return r;
  };
  const keyOf = s => s.type + ':' + (s.block ?? '') + ':' + (s.path ?? s.id ?? s.i ?? '');
  const isSel = s => { const p = app.picked; if (!p) return false; if (s.type === 'instance') return p.block?.id === s.block && p.inst >= 0 && p.block.inst[p.inst]?.path === s.path; if (s.type === 'block') return p.block?.id === s.id && p.inst < 0; return p.sel.type === s.type && p.sel.i === s.i; };
  const flip = id => { open.has(id) ? open.delete(id) : open.add(id); draw(); };

  const block = (b, depth, out) => {
    const id = 'b:' + b.id, inner = b.has('design'), v = b.verdict, short = b.state === 'here' && b.rates ? b.rates.connections.filter(c => c.met === false && c.out < 0 && (c.row >= 0 ? app.s.blockOf(c.row) : b.lead) === b).length : 0; const P = app.places.find(p => p.block === b.id && p.sel.type === 'block');
    out.push(row(id, depth, { label: b.label, n: b.rows.length, color: P?.color, sel: { type: 'block', id: b.id }, kids: inner, bad: short, wait: v?.cls === 'wait' && (app.server?.now?.now.includes(b.lead.id) ? 'being judged' : 'waiting'), title: v ? `${v.word}${v.say ? ': ' + v.say : ''}` : '' }));
    if (!open.has(id)) return; app.want(b); if (b.state !== 'here') { b.load(); out.push(h('div.note', { style: { '--d': depth + 1 } }, 'reading…')); return; }
    modules(b, depth + 1, out);
  };
  const modules = (b, depth, out) => {
    const F = faults(b);
    const go = (i, d) => {
      const x = b.inst[i], id = b.id + '/' + x.path, kids = b.kids[i].filter(k => b.total[k] > 0);
      out.push(row(id, d, { label: x.path.split('/').pop(), of: x.kind === 'stack' ? `${x.of || ''} ×${kids.length}` : x.of && !/\.ent$/.test(x.of) ? x.of : '', n: b.total[i], kids: kids.length > 0, bad: F[i], sel: { type: 'instance', block: b.id, path: x.path } }));
      if (open.has(id)) for (const k of kids) go(k, d + 1);
    };
    for (const i of b.tops) if (b.total[i] > 0) go(i, depth);
    for (const [k, rows, say] of [['routed', b.routed, 'Routes'], ['covered', b.covered, 'Poles and cover']]) if (rows.length) out.push(row(b.id + '~' + k, depth, { label: say, of: 'placed by fk', n: rows.length, sel: { type: 'query', q: `block=${b.id} key:${k === 'routed' ? '~' : '+'}` } }));
  };

  function draw() {
    if (el.hidden || !app.s) return;
    rowOf = new Map(); const out = [], s = app.s, B = [...s.blocks.values()].filter(b => b.rows.length);
    if (B.length > 12) {
      const by = new Map(); for (const p of app.places) if (p.sel.type === 'block') (by.get(p.trade) || by.set(p.trade, []).get(p.trade)).push(p);
      for (const [t, ps] of [...by].sort((a, b) => sumN(b[1]) - sumN(a[1]))) { const id = 't:' + t; out.push(row(id, 0, { label: TRADES[t].label, color: TRADES[t].rgb, of: plural(ps.length, 'block'), n: sumN(ps), kids: true })); if (open.has(id)) for (const p of ps.sort((a, b) => b.weight - a.weight)) block(s.blocks.get(p.block), 1, out); }
    } else if (B.length > 1) B.forEach(b => block(b, 0, out));
    else if (B.length === 1) { const b = B[0]; if (b.state === 'here') { out.push(row('b:' + b.id, 0, { label: b.label, n: b.rows.length, sel: { type: 'block', id: b.id } })); modules(b, 0, out); } }
    else { out.push(h('div.note', noBlocks(app))); app.places.forEach(p => out.push(row('p' + p.i, 0, { label: p.label, n: p.weight, color: p.color, sel: p.sel }))); }
    const y = list.scrollTop; clear(list, out); list.scrollTop = y;
  }
  const sumN = ps => ps.reduce((a, p) => a + p.weight, 0);
  /** Open the way to what is selected and bring its row into sight. */
  const reveal = () => {
    const p = app.picked; if (el.hidden) return;
    if (p?.block) { const b = p.block, P = app.places.find(q => q.block === b.id && q.sel.type === 'block'); if (P && app.s.blocks.size > 12) open.add('t:' + P.trade); if (p.inst >= 0) { open.add('b:' + b.id); let i = b.inst[p.inst].parent; while (i >= 0) { open.add(b.id + '/' + b.inst[i].path); i = b.inst[i].parent; } } }
    draw(); const r = list.querySelector('.row.on'); r?.scrollIntoView({ block: 'nearest' });
  };
  list.addEventListener('mouseleave', () => set({ peek: null }));
  const again = onFrame(draw); let name = null; on('surface', s => { if (s.name !== name) open.clear(); name = s.name; again(); }); on('blocks block manifest server', again); on('picked', onFrame(reveal));
  return { show: reveal };
}
export function noBlocks(app) { const m = app.bundle.missing('blocks'); return m ? `Places worked out from the map: ${m.why}. To have blocks, ${m.how}.` : 'Places worked out from the map.'; }

// fk's word on the blocks: a bar of how many are complete, short, unchecked, waiting or not judged, and the lists behind it.
import { state, set } from '../state.js';
import { h, plural } from '../util.js';

const ORDER = ['bad', 'warn', 'none', 'wait', 'ok'];
const LONG = { waiting: 'Waiting for fk to judge them', 'left-out': 'Complete but for pieces left out' };

/** The works of a surface by fk's word: [{key, word, cls, n (blocks), works}], the bad ones first. */
export function byVerdict(s) {
  const by = new Map();
  for (const w of s.works) { const v = w.blocks[0].verdict; if (!v || !w.rows.length) continue; let g = by.get(v.key); if (!g) by.set(v.key, g = { key: v.key, word: LONG[v.key] || v.word, cls: v.cls, n: 0, works: [] }); g.n += w.blocks.length; g.works.push(w); }
  return [...by.values()].sort((a, b) => ORDER.indexOf(a.cls) - ORDER.indexOf(b.cls) || b.n - a.n);
}
export const queryOf = g => ({ type: 'query', q: 'verdict=' + g.key });

/** The bar. A part of it lights its blocks. */
export function tally(app, G, onpick) {
  return h('div.tally', G.map(g => h('button.' + g.cls, { style: { flexGrow: g.n }, title: `${g.word}: ${plural(g.n, 'block')}`, 'aria-label': `${g.word}: ${plural(g.n, 'block')}`, onmouseenter: () => set({ peek: queryOf(g) }), onmouseleave: () => set({ peek: null }), onclick: () => onpick(g) })));
}
export const words = G => h('div.tallyWords', G.map(g => h('span.' + g.cls, h('i.mark'), `${g.n} ${g.key === 'left-out' ? g.word.toLowerCase() : g.key.replace('-', ' ')}`)));

const names = w => w.blocks.map(b => b.label).join(', ');
export const nowOf = (app, w) => { const now = app.server?.now?.now || []; return w.blocks.some(b => now.includes(b.id)); };

/** The list for the faults panel: a line a verdict, opened to its designs. */
export function verdictList(app, open, again) {
  const s = app.s, G = byVerdict(s); if (!G.length) return [];
  const flip = g => { const k = 'v:' + g.key; open.has(k) ? open.delete(k) : open.add(k); again(); };
  const out = [tally(app, G, g => { open.add('v:' + g.key); again(); })];
  for (const g of G) {
    const isOpen = open.has('v:' + g.key);
    out.push(h('div.group', { class: g.cls, onclick: () => flip(g), onmouseenter: () => set({ peek: queryOf(g) }) }, h('span.tw', isOpen ? '▾' : '▸'), h('i.mark'), h('span.name', g.word), h('span.n', plural(g.n, 'block'))));
    if (!isOpen) continue;
    const by = new Map(); for (const w of g.works) { const v = w.blocks[0].verdict, k = g.cls === 'none' ? v.say : ''; (by.get(k) || by.set(k, []).get(k)).push(w); }
    for (const [say, ws] of by) {
      if (say) out.push(h('div.say', say));
      for (const w of ws.sort((a, b) => b.rows.length - a.rows.length).slice(0, 80)) { const b = w.blocks[0], v = b.verdict, sel = { type: 'block', id: b.id }; out.push(h('div.item', { class: state.sel?.type === 'block' && w.blocks.some(x => x.id === state.sel.id) ? 'on' : '', title: names(w), onmouseenter: () => set({ peek: sel }), onclick: () => app.goto(sel) }, h('span', names(w)), g.cls === 'none' || g.cls === 'ok' ? null : h('em', g.cls === 'wait' ? (nowOf(app, w) ? 'being judged' : '') : v.brief))); }
    }
  }
  return out;
}
/** One block's verdict, written out. */
export function verdictBox(app, b, named) {
  const v = b.verdict; if (!v) return null; const say = v.cls === 'wait' ? b.rates ? 'Its design changed and fk judges it again. The figures here are from before' : (nowOf(app, b.w) ? 'fk is judging it now' : 'fk has yet to judge it. Opening it here puts it next') : v.say;
  return h('div.verdict', { class: v.cls, onclick: named ? () => app.goto({ type: 'block', id: b.id }) : null, onmouseenter: named ? () => set({ peek: { type: 'block', id: b.id } }) : null, onmouseleave: named ? () => set({ peek: null }) : null }, h('b', v.word), named ? h('span', ' ' + b.label) : null, say ? h('div', say) : null, v.how ? h('div', v.how) : null);
}

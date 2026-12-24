// Does it work, and where not: the judge's findings by kind, machines no pole reaches, and what the reading saw go wrong.
import { state, set, setLayer, on, emit } from '../state.js';
import { h, clear, onFrame, plural, pretty, count, byCount } from '../util.js';
import { statusOf } from '../palette.js';
import { icon } from '../icons.js';
import { verdictList, verdictBox } from './verdicts.js';

/** fk's codes in plain words. A code not listed shows as it is. */
const SAY = {
  'left-out': 'Ends of pieces left out of the layout', short: 'Gets less than it asks', 'short-by-design': 'Asks for more than its design gives', unserved: 'Nothing gives what it asks', unchecked: 'Belts on no net, not checked', 'port-off-edge': 'Port away from the edge', 'power-short': 'Too little power', 'not-one-network': 'Power in separate networks', unrouted: 'Not routed', 'sushi-end': 'Mixed belt that ends full',
  leak: 'Runs into another net', 'partly-connected': 'Joined only in part', unmated: 'Port joined to nothing', 'no-rate': 'Asks for no rate, only to be joined',
  'lead-in': 'Belt with nothing before it', unpowered: 'No power', 'not-routed': 'Not routed', overlap: 'Two pieces in one cell',
};
const QUIET = new Set(['working', 'normal', '', 'fully_charged', 'charging', 'discharging', 'waiting_for_target_to_be_built', 'waiting_for_source_items', 'waiting_for_space_in_destination', 'full_output', 'disabled_by_control_behavior', 'ghost']);

export function faultsPanel(app, el) {
  const open = new Set(['v:short']), list = h('div.list'); el.append(list);
  function draw() {
    if (el.hidden || !app.s) return;
    const s = app.s, out = [], judged = [...s.blocks.values()].filter(b => b.meta.verdict), told = s.works.filter(w => w.blocks[0].verdict);
    if (told.length > 3) out.push(...verdictList(app, open, draw)); else for (const w of told) out.push(verdictBox(app, w.blocks[0], true));
    if (judged.length && judged.length < s.blocks.size && ![...s.blocks.values()].some(b => b.meta.state)) out.push(h('div.note', `fk judged ${judged.length} of the ${s.blocks.size} blocks here. What follows says nothing of the others.`));
    if (!judged.length && !told.length) out.push(h('div.note', 'No block here was judged. ' + (h => h[0].toUpperCase() + h.slice(1) + (/[.!]$/.test(h) ? '' : '.'))(app.bundle.missing('blocks')?.how || 'fk compile judges a design.')));

    // Findings, gathered by code; the faults before the notes.
    const kinds = new Map();
    for (const w of s.works) (w.rates?.findings || []).forEach((f, i) => { const b = w.blocks[0], k = f.out ? 'left-out' : f.code; let g = kinds.get(k); if (!g) kinds.set(k, g = { code: k, bad: false, list: [] }); g.bad ||= !f.warning && !f.out; g.list.push({ b, f, i }); });
    const K = [...kinds.values()].sort((a, b) => (b.bad - a.bad) || b.list.length - a.list.length);
    if (K.length) out.push(h('h4', 'What fk found', h('button.link', { onclick: () => { setLayer('findings', !state.layers.findings); draw(); } }, state.layers.findings ? 'take the marks off the map' : 'mark them on the map')));
    for (const g of K) {
      const id = g.code, isOpen = open.has(id), solo = state.findingKind === id;
      out.push(h('div.group', { class: (g.bad ? 'bad' : 'warn') + (solo ? ' solo' : ''), onclick: () => { isOpen ? open.delete(id) : open.add(id); state.findingKind = isOpen ? null : id; if (!isOpen) setLayer('findings', true); emit('layers', state.layers); draw(); } }, h('span.tw', isOpen ? '▾' : '▸'), h('i.mark'), h('span.name', SAY[id] || id, SAY[id] && id !== 'left-out' ? h('em', id) : null), h('span.n', g.list.length)));
      if (isOpen) {
        const by = new Map(); for (const x of g.list) { const t = tail(x.f); (by.get(t) || by.set(t, []).get(t)).push(x); }
        for (const [t, xs] of [...by].slice(0, 60)) { if (by.size > 1 || xs.length > 3) out.push(h('div.say', t, xs.length > 1 ? h('em', ` ${xs.length} places`) : null)); for (const { b, f, i } of xs.slice(0, 80)) { const sel = { type: 'finding', block: b.id, code: f.code, i }; out.push(h('div.item', { class: state.sel?.type === 'finding' && state.sel.i === i && state.sel.block === b.id ? 'on' : '', onmouseenter: () => set({ peek: sel }), onclick: () => app.goto(sel), title: f.msg + (f.advice ? '\n' + f.advice : '') }, h('span', f.where || f.msg), f.line ? h('em', 'line ' + f.line) : null)); } if (xs.length > 80) out.push(h('div.note', `and ${xs.length - 80} more like it`)); }
      }
    }
    // Power.
    app.needAreas();
    if (app.areas && !app.areas.none) { const n = app.areas.dark.length, supplied = app.areas.boxes[0].length;
      if (supplied) out.push(h('h4', 'Power'), h('div.group', { class: n ? 'bad' : 'fine', onmouseenter: () => n && set({ peek: { type: 'query', q: 'power=no' } }), onclick: () => { setLayer('areas', true); set({ area: 'supply' }); if (n) app.goto({ type: 'query', q: 'power=no' }); } }, h('span.tw'), h('i.mark'), h('span.name', n ? 'Machines no pole reaches' : 'A pole reaches every machine'), h('span.n', n || ''))); }
    // The reading.
    if (s.live) {
      const n = new Map(); for (let r = 0; r < s.n; r++) { const w = s.live.word(r); if (w !== null && !QUIET.has(w)) n.set(w, (n.get(w) || 0) + 1); }
      const waits = byCount(count(Object.values(s.live.awaits || {}).flatMap(a => a.map(x => x[0]))));
      out.push(h('h4', 'When the game was read')); if (!n.size) out.push(h('div.note', 'Nothing was in trouble.'));
      for (const [w, k] of byCount(n)) { const q = { type: 'query', q: 'status=' + w }; out.push(h('div.group', { onmouseenter: () => set({ peek: q }), onclick: () => { set({ mode: 'live' }); app.goto(q); } }, h('span.tw'), h('i.mark', { style: { background: statusOf(w)[1] } }), h('span.name', statusOf(w)[0]), h('span.n', k))); }
      if (waits.length) { out.push(h('h4', 'Asked of the robots and not there')); for (const [i, k] of waits.slice(0, 14)) { const q = { type: 'query', q: 'lacks=' + i }; out.push(h('div.group', { onmouseenter: () => set({ peek: q }), onclick: () => app.goto(q) }, h('span.tw'), icon(i, 18), h('span.name', pretty(i)), h('span.n', plural(k, 'chest')))); } }
    }
    const y = list.scrollTop; clear(list, out); list.scrollTop = y;
  }
  const tail = f => f.msg.replace(/^.*?(neither mates|consumer of net|asks|gets|is dropped|reaches)/, '$1').replace(/\d+(\.\d+)?/g, '…').replace(/net \S+/, 'net …').slice(0, 130);
  list.addEventListener('mouseleave', () => set({ peek: null }));
  const again = onFrame(draw); on('surface block blocks picked layers manifest server', again);
  return { show: draw };
}

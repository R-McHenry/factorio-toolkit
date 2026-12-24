// The legend: only what is in view, with counts. A class can be kept alone. Below it, what else is drawn.
import { state, set, setLayer, on } from '../state.js';
import { h, clear, css, onFrame, debounce, plural } from '../util.js';
import { MODES } from '../modes.js';
import { AREAS, GROUND_KINDS } from '../places.js';
import { itemColor } from '../palette.js';
import { icon } from '../icons.js';

export function legend(app, el) {
  const head = h('h3'), classes = h('div.classes'), more = h('div.layers'); el.append(head, classes, more);
  let full = false, hovering = null;

  /** Count each class over the open part of the map, at the clock's moment. */
  function counts() {
    const s = app.s, p = app.paint, v = app.view.seen(), n = new Int32Array(p.classes.length), t = state.t ?? Infinity; let all = 0;
    for (let r = 0; r < s.all; r++) { const k = r * 4; if (s.box[k] > v[2] || s.box[k + 2] < v[0] || s.box[k + 1] > v[3] || s.box[k + 3] < v[1] || !s.stands(r, t)) continue; n[p.cls[r]]++; all++; }
    return { n, all };
  }
  function draw() {
    if (!app.s || !app.paint) return;
    const m = MODES.find(x => x.id === state.mode), { n, all } = counts();
    clear(head, m.label, h('em', all === app.s.n ? plural(all, 'piece') : `${all.toLocaleString('en')} in view`));
    let list = app.paint.classes.map((c, i) => ({ ...c, n: n[i] })).filter(c => c.n || c.id === state.only);
    list.sort(list.some(c => c.order !== undefined) ? (a, b) => (a.order ?? 99) - (b.order ?? 99) : ['load', 'asks', 'duty'].includes(state.mode) ? () => 0 : (a, b) => (a.id === 'none') - (b.id === 'none') || b.n - a.n);
    const cut = full ? 80 : 12, rest = list.length - cut; const tail = rest > 1 ? list.slice(cut) : []; if (tail.length) list = list.slice(0, cut);
    clear(classes, list.map(c => h('button.cls', { class: state.only === c.id ? 'on' : state.only ? 'off' : '', title: state.only === c.id ? 'Show everything again' : 'Show these alone', onclick: () => set({ only: state.only === c.id ? null : c.id }) }, c.icon ? icon(c.icon, 16) : null, h('i.chip', { style: { background: css(c.color) } }), h('span', c.label), h('em', c.n.toLocaleString('en')))),
      tail.length ? h('button.link', { onclick: () => { full = true; draw(); } }, `${tail.length} more`) : full && list.length > 12 ? h('button.link', { onclick: () => { full = false; draw(); } }, 'fewer') : null, state.mode === 'items' && app.guess && app.guess.map.size > app.laneItems.size ? h('p.note', app.laneItems.size ? 'From the design where it has figures; elsewhere worked out from the map.' : 'Worked out from the map: what drills and machines put on.') : null);
    layers();
  }
  function layers() {
    const s = app.s, L = state.layers, g = s.ground, M = app.bundle;
    const row = (id, label, extra, no) => h('label.layer', { class: no ? 'no' : '', title: no || '' }, h('input', { type: 'checkbox', checked: L[id] && !no, disabled: !!no, onchange: e => setLayer(id, e.target.checked) }), h('span', label), extra || null);
    const wires = app.wireCount, left = app.leftOut().length, some = p => (M.manifest.blocks || []).some(b => b[p]);
    clear(more,
      row('ground', 'Ground', g ? h('span.ores', Object.keys(g.resources || {}).map(k => h('i.chip', { title: k.replace(/-/g, ' '), style: { background: css(itemColor(k)) } })), Object.keys(GROUND_KINDS).filter(k => (Array.isArray(g[k]) ? g[k].length : Object.keys(g[k] || {}).length)).map(k => h('i.chip', { title: GROUND_KINDS[k][0], style: { background: GROUND_KINDS[k][1] } }))) : null, g ? '' : 'No ground: ' + (M.missing('ground') ? `${M.missing('ground').why}. ${M.missing('ground').how}` : 'none was given')),
      row('areas', 'Reach', h('span.areas', AREAS.map(a => h('button', { class: L.areas && state.area === a.id ? 'on' : '', style: { '--c': css(a.color) }, title: a.label, onclick: e => { e.preventDefault(); if (L.areas && state.area === a.id) setLayer('areas', false); else { set({ area: a.id }); setLayer('areas', true); } } }, { supply: 'power', logistic: 'logistic', construction: 'build', beacon: 'beacon' }[a.id])))),
      row('labels', 'Block shapes and names'), row('frames', 'Module frames', null, some('design') ? '' : 'No design here'), row('ports', 'Ports on edges', null, some('rates') ? '' : 'No design with ports here'),
      row('findings', 'Findings', null, some('rates') ? '' : 'Nothing was judged here'),
      row('wires', 'Wires', wires && L.wires ? h('em', { title: 'Only blocks whose design lists its wires have them here' }, `${wires.copper + wires.red + wires.green} in ${wires.blocks} of ${plural(s.blocks.size, 'block')}`) : null, some('design') && s.dict.blocks.length ? '' : 'No wires in this bundle'),
      left ? row('left', 'Left-out pieces', h('em', { title: 'Pieces a design places and nothing stands for, as hollow outlines: amber when its layout does not have them, grey when they are in a layout not pasted here' }, left)) : null,
      s.live || s.lastTick >= 0 ? row('ghosts', 'Ghosts') : null);
  }
  const soon = debounce(draw, 90), again = onFrame(draw);
  on('view insets t', soon); on('painted only layers area surface manifest block', again);
  return { draw, hovering };
}

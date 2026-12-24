// Search: a box in the bar, and the list of what it found. Everything found is lit on the map.
import { state, set, on } from '../state.js';
import { h, clear, debounce, onFrame, plural, pretty, count, byCount, rate } from '../util.js';
import { runQuery, FIELDS } from '../query.js';
import { icon } from '../icons.js';
import { statusOf } from '../palette.js';

export function searchBox(app) {
  const run = q => { q = q.trim(); if (!q) { if (state.sel?.type === 'query') set({ sel: null }); return; } set({ peek: null, sel: { type: 'query', q }, tab: 'found' }); };
  const soon = debounce(run, 260);
  const box = h('input', { type: 'search', placeholder: 'Search: pipe, status=no_power, net met=no', spellcheck: false, 'aria-label': 'Search', oninput: e => soon(e.target.value), onkeydown: e => { if (e.key === 'Enter') { run(box.value); app.frame(); } }, onfocus: () => { if (!box.value) set({ tab: 'found' }); } });
  on('sel', s => { if (s?.type === 'query') { if (document.activeElement !== box) box.value = s.q; } else if (document.activeElement !== box) box.value = ''; });
  return h('div.search', box);
}

/** Searches worth a click in this very bundle, with how much each finds. */
function ideas(app) {
  const s = app.s, q = [];
  const recipes = byCount(count(Array.from({ length: s.n }, (_, r) => app.recipeOf(r)).filter(Boolean))).map(x => x[0]);
  const add = (say, ...list) => { const l = list.map(t => { const f = runQuery(t, app); return { q: t, n: f.kind === 'net' ? f.nets.length : f.rows.length, net: f.kind === 'net' }; }).filter(x => x.n); if (l.length) q.push([say, l]); };
  add('Not working as asked', 'net met=no', 'net state=left-out', 'met=no', 'net limit=full', 'net leaks>0', 'load>=0.99', 'duty<0.3', 'power=no');
  if (s.live) add('When it was read', ...byCount(count(Array.from({ length: s.n }, (_, r) => s.live.word(r)).filter(w => w && !['working', 'normal'].includes(w)))).slice(0, 7).map(([w]) => 'status=' + w), 'inserter status=no_power');
  add('What it makes', ...recipes.slice(0, 7).map(r => 'recipe=' + r));
  add('Carried or made', ...recipes.slice(0, 4).map(r => 'item=' + app.product(r)));
  if (s.lastTick > 0) add('By the clock', `minute<30`, `minute>${Math.floor(s.lastTick / 3600 * .9)}`);
  add('Pieces', ...byCount(count(Array.from({ length: s.n }, (_, r) => s.nameOf(r).name))).slice(0, 6).map(([n]) => 'name=' + n));
  return q;
}

export function foundPanel(app, el) {
  const list = h('div.list'); el.append(list); let cache = null, stamp = -1;
  function draw() {
    if (el.hidden || !app.s) return;
    const S = state.sel;
    if (S?.type !== 'query') {
      if (stamp !== app.stamp) { cache = ideas(app); stamp = app.stamp; }
      clear(list, h('div.note', 'Type a name, or a condition: a field, then = != < > or : for a part of a word.'), cache.map(([say, l]) => [h('h4', say), h('div.chips.wrap', l.map(x => h('button', { onmouseenter: () => set({ peek: { type: 'query', q: x.q } }), onclick: () => app.goto({ type: 'query', q: x.q }) }, x.q, h('em', x.n.toLocaleString('en')))))]),
        h('h4', 'Fields'), h('dl.fields', Object.entries(FIELDS).map(([k, f]) => [h('dt', k), h('dd', f.say)])));
      return;
    }
    const R = runQuery(S.q, app), s = app.s, out = [];
    if (R.bad.length) out.push(h('div.note', `There is no field called ${R.bad.join(', ')}. The fields are ${Object.keys(FIELDS).join(', ')}.`));
    else if (R.kind === 'net') { out.push(h('div.total', h('b', plural(R.nets.length, 'net')), ` with ${plural(R.rows.length, 'piece')}`)); for (const n of R.nets.slice(0, 300)) { const sel = { type: 'net', block: n.block, net: n.net }; out.push(h('div.item', { onmouseenter: () => set({ peek: sel }), onclick: () => app.goto(sel) }, h('span', n.net, h('em', n.block)), n.judged ? h('em', { class: { bad: 'badT', warn: 'warnT' }[n.state.cls] || '' }, ['not-routed', 'in-part', 'left-out'].includes(n.state.id) ? n.state.long : `${rate(n.carry)} of ${rate(n.asked)}/s`) : null)); } }
    else {
      out.push(h('div.total', h('b', plural(R.rows.length, 'piece')), R.rows.length ? h('button.link', { onclick: () => app.frame(S) }, 'show all') : null));
      const by = byCount(count(R.rows.map(r => s.nameOf(r).name + '|' + app.recipeOf(r))));
      if (by.length > 1) for (const [k, n] of by.slice(0, 14)) { const [name, rec] = k.split('|'), q = `name=${name}${rec ? ' recipe=' + rec : ''}`; out.push(h('div.group', { onmouseenter: () => set({ peek: { type: 'query', q: S.q + ' ' + q } }), onclick: () => app.goto({ type: 'query', q: S.q + ' ' + q }) }, icon(rec || name, 18), h('span.name', pretty(name), rec ? h('em', pretty(rec)) : null), h('span.n', n))); }
      if (R.rows.length) out.push(h('h4', 'One by one'));
      const places = R.rows.slice(0, 250).map(r => { const sel = { type: 'entity', row: r }, w = s.live && s.live.word(r); return h('div.item', { onmouseenter: () => set({ peek: sel }), onclick: () => app.goto(sel) }, icon(app.recipeOf(r) || s.nameOf(r).name, 16), h('span', s.blocks.size > 1 ? s.blockName(r) + ' ' : '', h('em', s.key[r])), w ? h('i.dot', { title: statusOf(w)[0], style: { background: statusOf(w)[1] } }) : null, h('em', `${s.at[r * 2]}, ${s.at[r * 2 + 1]}`)); });
      out.push(...places); if (R.rows.length > 250) out.push(h('div.note', `and ${(R.rows.length - 250).toLocaleString('en')} more, all lit on the map`));
    }
    clear(list, out); list.scrollTop = 0;
  }
  list.addEventListener('mouseleave', () => set({ peek: null }));
  const again = onFrame(draw); on('sel surface', again); on('blocks', again);
  return { show: draw };
}

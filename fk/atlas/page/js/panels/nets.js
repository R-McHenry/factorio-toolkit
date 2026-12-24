// Every net with what it is asked and what it can carry. A row lights its net on the map.
import { state, set, on } from '../state.js';
import { h, clear, rate, onFrame, plural } from '../util.js';
import { icon } from '../icons.js';

export function netsPanel(app, el) {
  let sort = 'state', only = 'all';
  const head = h('div.chips'), list = h('div.list'); el.append(head, list);
  const COLS = [['net', 'Net'], ['asked', 'Asked'], ['carry', 'Can carry'], ['state', '']];
  /** The block a net is listed under: the first of those its design was made into. */
  const home = b => b?.state === 'here' ? b.lead.id : b?.id;
  const RANK = ['not-routed', 'short', 'in-part', 'leaks', 'left-out'], rank = n => { const k = RANK.indexOf(n.state?.id); return k >= 0 ? k : n.judged ? 8 : 9; }, is = (...ids) => n => ids.includes(n.state?.id);
  function draw() {
    if (el.hidden || !app.s) return;
    const all = app.netList().filter(n => n.rows || n.judged), many = app.s.blocks.size > 1, short = all.filter(is('short')), apart = all.filter(is('not-routed', 'in-part')), left = all.filter(is('left-out')), judged = all.filter(n => n.judged), leaks = all.filter(n => n.leaks);
    const F = { all, short, apart, left, judged, leaks }; if (!F[only].length) only = 'all';
    clear(head, [['all', 'All'], ['judged', 'With figures'], ['short', 'Short'], ['apart', 'Not joined'], ['left', 'Left out'], ['leaks', 'Leaking']].filter(([k]) => k === 'all' || (F[k].length && F[k].length !== all.length)).map(([k, l]) => h('button', { class: only === k ? 'on' : '', onclick: () => { only = k; draw(); } }, `${l} ${F[k].length}`)));
    const show = F[only].slice().sort(sort === 'net' ? (a, b) => a.net.localeCompare(b.net) || a.block.localeCompare(b.block) : sort === 'asked' || sort === 'carry' ? (a, b) => (b[sort] ?? -1) - (a[sort] ?? -1) : (a, b) => rank(a) - rank(b) || (b.asked ?? 0) - (a.asked ?? 0) || b.rows - a.rows);
    const max = Math.max(1e-9, ...show.map(n => Math.max(n.asked || 0, Math.min(n.carry || 0, 4 * (n.asked || 1e9)))));
    const own = app.s.works.length > 3, top = n => own ? Math.max(1e-9, n.asked || 0, n.carry || 0) : max;   // over a base each net has its own scale: how much of its ask it can bring
    const p = app.picked, on_ = n => p?.net === n.net && home(p.block) === n.block;
    if (!show.length) { clear(list, h('div.note', 'No nets here. ' + (app.bundle.missing('blocks')?.how || ''))); return; }
    clear(list, h('div.netHead', COLS.map(([k, l]) => h('button', { class: sort === k ? 'on' : '', onclick: () => { sort = k; draw(); } }, l))),
      show.slice(0, 500).map(n => { const S = n.state, off = S && ['not-routed', 'in-part', 'left-out'].includes(S.id), low = off ? S.id !== 'left-out' && n.carry < n.asked * .999 : S?.id === 'short', sel = { type: 'net', block: n.block, net: n.net }; return h('div.net', { class: on_(n) ? 'on' : '', onmouseenter: () => set({ peek: sel }), onclick: () => app.goto(sel), ondblclick: () => app.frame(sel), 'data-net': n.block + '~' + n.net, title: S?.id === 'left-out' ? '' : n.reason || (n.leaks ? plural(n.leaks, 'leak') : '') },
        h('span.name', h('span', n.net), many ? h('em', n.block) : null, h('span.icons', n.items.slice(0, 4).map(i => icon(i, 16)), n.items.length > 4 ? h('em', '+' + (n.items.length - 4)) : null)),
        h('span.v', n.judged ? rate(n.asked) : ''), h('span.v', { class: low ? 'badT' : '' }, n.judged ? rate(n.carry) : ''), h('span.w.' + (S?.cls || 'dim'), S?.word || ''),
        n.judged ? h('span.bars', h('i.ask', { style: { width: 100 * Math.min(1, (n.asked || 0) / top(n)) + '%' } }), h('i.can', { class: low ? 'short' : '', style: { width: 100 * Math.min(1, (n.carry || 0) / top(n)) + '%' } })) : null, off ? h('span.why', S.id === 'left-out' ? S.long + '.' : S.say) : null); }),
      show.length > 500 ? h('div.note', `and ${show.length - 500} more: search for them with "net name"`) : null);
    list.querySelector('.net.on')?.scrollIntoView({ block: 'nearest' });
  }
  list.addEventListener('mouseleave', () => set({ peek: null }));
  const mark = () => { const p = app.picked, k = p?.net ? home(p.block) + '~' + p.net : ''; for (const x of list.querySelectorAll('.net')) x.classList.toggle('on', x.dataset.net === k); if (k) list.querySelector('.net.on')?.scrollIntoView({ block: 'nearest' }); };
  on('surface block blocks', onFrame(draw)); on('picked', mark);
  return { show: draw };
}

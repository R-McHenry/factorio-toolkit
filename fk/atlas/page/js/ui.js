// The frame of the page: the bar on top, the two docks, the pointer's card, and which panel is open.
import { state, set, setLayer, on, emit, save, scoped, homeTab, NARROW, SLIM } from './state.js';
import { h, clear, pretty, pct, rate, time, plural, onFrame, css } from './util.js';
import { MODES } from './modes.js';
import { icon } from './icons.js';
import { resolve, netsOf, lineOf } from './select.js';
import { statusOf } from './palette.js';
import { treePanel } from './panels/tree.js';
import { netsPanel } from './panels/nets.js';
import { faultsPanel } from './panels/faults.js';
import { sourcePanel } from './panels/source.js';
import { foundPanel, searchBox } from './panels/found.js';
import { inspector } from './panels/inspector.js';
import { legend } from './panels/legend.js';
import { timeStrip } from './panels/time.js';
import { planPanel } from './panels/plan.js';
import { schematic } from './panels/schematic.js';

const TABS = [
  { id: 'tree', label: 'Blocks', wide: 340, make: treePanel },
  { id: 'nets', label: 'Nets', wide: 392, make: netsPanel },
  { id: 'faults', label: 'Faults', wide: 340, make: faultsPanel },
  { id: 'source', label: 'Source', wide: 540, make: sourcePanel },
  { id: 'plan', label: 'Plan', wide: 460, make: planPanel, when: app => !!app.bundle.play },
  { id: 'found', label: 'Found', wide: 340, make: foundPanel, when: () => state.tab === 'found' || state.sel?.type === 'query' },
];

export function buildUI(app, root, mapBox) {
  // ---- top bar
  const modes = h('div.seg', { role: 'group', 'aria-label': 'Colour the map by' });
  const drawModes = () => clear(modes, MODES.map(m => { const no = lacks(app, m); return h('button', { class: state.mode === m.id ? 'on' : '', disabled: !!no, title: no || m.hint, onclick: () => set({ mode: m.id, only: null }) }, m.label); })) && clear(modePick, MODES.map(m => { const no = lacks(app, m); return h('option', { value: m.id, disabled: !!no, selected: state.mode === m.id, title: no || m.hint }, m.label); }));
  const modePick = h('select.pickMode', { title: 'Colour the map by', 'aria-label': 'Colour the map by', onchange: e => set({ mode: e.target.value, only: null }) });
  const surfaces = h('select.pickSurface', { title: 'The surface to look at', onchange: async e => { set({ sel: null, only: null }); await app.open(e.target.value); app.view.fit(app.s.bounds, { now: true }); } }), title = h('b'), status = h('button.judging', { hidden: true, onclick: () => set({ tab: 'faults' }) });
  const name = () => { const M = app.bundle.manifest; title.textContent = M.title || M.name; document.title = `${M.title || M.name} · Atlas`; surfaces.hidden = M.surfaces.length < 2; clear(surfaces, M.surfaces.map(s => h('option', { value: s.name, selected: s.name === state.surface }, s.name))); };
  /** How far fk has judged the blocks, or why the page stands still. */
  const tell = () => {
    const S = app.server, w = S?.now; status.hidden = !S || !(S.lost || S.trouble || w?.waiting); if (status.hidden) return;
    status.className = 'judging ' + (S.lost ? 'lost' : S.trouble ? 'trouble' : '');
    if (S.lost) { clear(status, 'fk atlas has stopped'); status.title = 'The page shows what it had. When the server runs again, it goes on by itself.'; }
    else if (S.trouble) { clear(status, 'An input cannot be read'); status.title = S.trouble + '\nThe page shows what it had.'; }
    else { const all = w.done + w.waiting; clear(status, h('span.prog', h('i', { style: { width: 100 * w.done / all + '%' } })), h('span.words', `${w.done} of ${all} judged`)); status.title = `${w.done} of ${all} blocks judged` + (w.now?.length ? '\nBeing judged: ' + w.now.join(', ') : ''); }
  };
  const scheme = h('button.plain', { title: 'The factory as a graph of what makes what', onclick: () => set({ pane: state.pane ? null : app.s.blocks.size === 1 ? 'schematic~' + [...app.s.blocks.keys()][0] : 'schematic' }) }, 'Schematic');
  // In a slim window the right dock lies over the map and is opened by this button, or by choosing something.
  let side = false, bySel = false; const more = h('button.plain.more', { title: 'What is selected, the legend and the layers', onclick: () => { side = !side; bySel = false; if (side && !fits()) set({ tab: 'none' }); insets(); } }, 'Details');
  const top = h('header.top',
    h('div.title', { onclick: () => { set({ sel: null }); app.view.fit(app.s.bounds); }, title: 'Show the whole factory' }, title), surfaces,
    h('span.lab', 'Colour by'), modes, modePick, h('div.gap'), status, searchBox(app), scheme, more);

  // ---- left dock
  const tabs = h('nav.tabs'), body = h('div.dockBody'), left = h('aside.dock.left', tabs, body), made = {};
  const openTab = () => {
    const T = TABS.find(t => t.id === state.tab) || TABS[0];
    left.classList.toggle('shut', state.tab === 'none'); left.style.width = state.tab === 'none' ? '' : T.wide + 'px';
    clear(tabs, TABS.filter(t => !t.when || t.when(app)).map(t => h('button', { class: t.id === state.tab ? 'on' : '', onclick: () => set({ tab: state.tab === t.id ? 'none' : t.id }), title: state.tab === t.id ? 'Close this panel' : '' }, t.label, badge(app, t.id))));
    for (const k in made) made[k].el.hidden = k !== state.tab;
    if (state.tab !== 'none') { if (!made[T.id]) { const el = h('section.panel.' + T.id); body.append(el); made[T.id] = { el, ...scoped('tab:' + T.id, () => T.make(app, el)) }; } made[T.id].el.hidden = false; made[T.id].show?.(); }
    insets();
  };
  // ---- right dock
  const insp = h('section.inspector'), leg = h('section.legend'), right = h('aside.dock.right', insp, leg);
  // ---- below and beside
  let strip = h('footer.time'); const pane = h('div.pane'), tip = h('div.tip', { hidden: true });
  root.append(mapBox, pane, top, left, right, strip, tip);

  /** The clock's strip belongs to a play: a play that went on, or another bundle, has another strip. */
  function clockStrip() {
    emit('halt'); const was = strip; strip = h('footer.time'); was.replaceWith(strip); const play = app.bundle.play; strip.hidden = !play; app.run = null; app.curve = null;
    scoped('strip', () => { if (play) timeStrip(app, strip); });
  }
  /** Is there room for both docks and some map between them? */
  const fits = () => innerWidth - (state.tab === 'none' ? 0 : left.offsetWidth) - 318 >= 160;
  let width = innerWidth;
  function insets() {
    const slim = innerWidth < SLIM; document.body.classList.toggle('narrow', innerWidth < NARROW); document.body.classList.toggle('slim', slim);
    right.classList.toggle('shut', slim && !side); more.classList.toggle('on', slim && side);
    const l = state.tab === 'none' ? 0 : left.offsetWidth, r = right.offsetWidth;
    const i = { l: innerWidth < NARROW && innerWidth - l - r < 240 ? 0 : l, r: slim && innerWidth - r < 240 ? 0 : r, t: top.offsetHeight, b: strip.hidden ? 0 : strip.offsetHeight };
    document.body.style.setProperty('--below', i.b + 'px'); document.body.style.setProperty('--left', i.l + 'px');
    if (state.pane) { // beside the map, or over all of it where there is no room for both: the map's own view then stays as it is
      const room = innerWidth - i.l - i.r, all = room < 760, x = Math.round(i.l + (all ? 0 : room * .5)); pane.style.left = x + 'px'; pane.style.right = i.r + 'px'; pane.style.paddingTop = state.tab === 'none' && x < left.offsetWidth ? left.offsetHeight + 'px' : ''; if (!all) i.r = innerWidth - x;
    }
    app.view.inset = i; app.view.dirty(); emit('insets', i);
  }
  app.insets = insets;
  /** The open part of the map is about to change: keep what is in its middle there, or the whole when the whole is in sight. */
  app.reframe = turn => {
    const was = app.view.seen(), b = app.s?.bounds; turn(); if (!b || !state.view.z) return;
    if (was[0] <= b[0] && was[1] <= b[1] && was[2] >= b[2] && was[3] >= b[3]) { app.view.fit(b); return; }
    const now = app.view.seen(), v = state.view; app.view.go({ ...v, x: v.x + (was[0] + was[2] - now[0] - now[2]) / 2, y: v.y + (was[1] + was[3] - now[1] - now[3]) / 2 });
  };

  // ---- the pointer's card
  let last = '';
  app.tip = (sel, p) => {
    if (!sel || !p) { tip.hidden = true; last = ''; return; }
    const id = JSON.stringify(sel) + (state.t ?? '');
    if (id !== last) { last = id; clear(tip, tipFor(app, sel)); }
    tip.hidden = false;
    const w = tip.offsetWidth, hh = tip.offsetHeight, x = p[0] + 18 + w > innerWidth - app.view.inset.r ? p[0] - w - 14 : p[0] + 18, y = Math.min(p[1] + 16, innerHeight - app.view.inset.b - hh - 8);
    tip.style.transform = `translate(${Math.max(4, x)}px,${Math.max(44, y)}px)`;
  };

  on('mode', drawModes); on('tab', () => {
    if (state.tab !== 'none' && innerWidth < SLIM && innerWidth - 318 - 330 < 160) side = false; openTab();
    const v = app.view, b = app.s?.bounds, now = b && v.seen(); if (v.whole && innerWidth >= NARROW && (now[0] > b[0] || now[2] < b[2] + 1)) v.fit(b);      // the panel came to lie over a part of the whole
  });
  on('sel', sel => { if (innerWidth >= SLIM) return; if (sel ? !side && fits() : side && bySel) { side = !!sel; bySel = !!sel; insets(); } }); on('surface', () => { drawModes(); openTab(); });
  on('block manifest', onFrame(() => { drawModes(); if (state.tab !== 'none') openTab(); }));
  on('server', tell); on('surface', () => { surfaces.value = state.surface; });
  on('bundle', () => { name(); clockStrip(); if (made.plan) { made.plan.el.remove(); delete made.plan; } insets(); drawModes(); openTab(); });
  let back = null, wasPane = !!state.pane;
  on('pane', () => {
    const open = !!state.pane, turn = () => { pane.hidden = !open; scheme.classList.toggle('on', open); insets(); };
    if (open === wasPane) turn(); else { wasPane = open; app.reframe(turn); }
  });
  addEventListener('resize', () => {
    // A window that became narrow puts the left panel away, and one that grew brings it back.
    if (width >= NARROW && innerWidth < NARROW) { back = state.tab; if (state.tab !== 'none') set({ tab: 'none' }); } else if (width < NARROW && innerWidth >= NARROW) { if (state.tab === 'none') set({ tab: back || homeTab() }); }
    width = innerWidth; insets(); if (app.view.whole) app.view.fit(app.s.bounds, { now: true });
  });
  addEventListener('keydown', e => {
    if (/INPUT|SELECT|TEXTAREA/.test(document.activeElement?.tagName) && e.key !== 'Escape') return;
    if (e.key === 'Escape') { document.activeElement?.blur?.(); if (state.sel) set({ sel: null }); else if (state.only) set({ only: null }); else if (state.pane) set({ pane: null }); }
    else if (e.key === '/') { e.preventDefault(); top.querySelector('input').focus(); }
    else if (e.key === 'f' && state.sel) app.frame(); else if (e.key === 'h') app.view.fit(app.s.bounds);
    else if (e.key === ' ' && app.bundle.play) { e.preventDefault(); emit('playpause'); }
    else if ((e.key === 'ArrowRight' || e.key === 'ArrowLeft') && app.bundle.play) { e.preventDefault(); emit('step', e.key === 'ArrowRight' ? 1 : -1); }
    else if (e.key >= '1' && e.key <= '7') { const m = MODES[e.key - 1]; if (!lacks(app, m)) set({ mode: m.id, only: null }); }
  });
  strip.hidden = !app.bundle.play; pane.hidden = !state.pane;
  insets();
  return {
    ready() {
      name(); tell(); drawModes(); inspector(app, insp); legend(app, leg); clockStrip(); schematic(app, pane); openTab(); scheme.classList.toggle('on', !!state.pane); insets();
      emit('picked', app.picked); emit('painted'); emit('t', state.t); emit('pane', state.pane);
    },
  };
}

function badge(app, id) {
  if (!app.s) return null;
  if (id === 'faults') { let n = 0; for (const b of app.s.works) n += b.rates ? b.rates.findings.filter(f => !f.warning && !f.out).length : 0; return n ? h('i.bad', n > 999 ? '999+' : n) : null; }
  if (id === 'nets') { const n = app.netList().filter(x => x.state?.cls === 'bad').length; return n ? h('i.bad', n) : null; }
  return null;
}

/** Why a mode has nothing to show, or '' when it has. */
export function lacks(app, m) {
  const M = app.bundle.manifest, how = p => { const x = app.bundle.missing(p); return x ? `${x.why}. ${x.how}` : ''; };
  if (m.needs === 'lanes' || m.needs === 'rates') return (M.blocks || []).some(b => b[m.needs]) ? '' : 'No figures here: ' + (how(m.needs) || how('blocks') || how('design') || 'the design was not judged. fk compile writes them');
  if (m.needs === 'live') return app.s?.live ? '' : 'No reading here: ' + (how('live') || 'fk read writes one');
  if (m.needs === 'play') return app.s && app.s.lastTick >= 0 ? '' : 'No run here: ' + (how('play') || 'fk sim play writes one');
  return '';
}

function tipFor(app, sel) {
  const s = app.s;
  if (sel.type === 'entity') {
    const r = sel.row, nm = s.nameOf(r), rows = [h('div.tipName', icon(app.pics?.[r] || nm.name, 18), pretty(nm.name))];
    const line = lineOf(app, r); if (line.length) rows.push(h('div', line.join(' · ')));
    const f = app.laneLoad.get(r); if (f && state.mode === 'load') rows.push(h('div', nm.shape === 4 ? `hand ${pct(f[0])} busy` : `left ${pct(f[0])}, right ${pct(f[1])} full`));
    const it = state.mode === 'items' ? app.allItems.get(r) : app.laneItems.get(r); if (it && (it[0].length || it[1].length) && nm.shape !== 4) rows.push(h('div.lanesTip', ['left', 'right'].map((q, i) => it[i].length ? h('span', q + ' ', it[i].slice(0, 5).map(n => icon(n, 16))) : null)));
    const d = app.duty(r); if (d) rows.push(h('div', `runs ${pct(d.duty)} of the time`));
    const w = s.live && app.ghostsNow() ? s.live.word(r) : null; if (w) rows.push(h('div', h('i.dot', { style: { background: statusOf(w)[1] } }), statusOf(w)[0]));
    if (s.key[r]) rows.push(h('div.quiet', (s.blockName(r) && s.blocks.size > 1 ? s.blockName(r) + ': ' : '') + s.key[r]));
    return rows;
  }
  if (sel.type === 'finding') { const f = s.blocks.get(sel.block)?.rates?.findings[sel.i]; if (!f) return []; return [h('div.tipName', f.code), h('div', f.msg), h('div.quiet', f.where)]; }
  const R = resolve(sel, app); if (!R) return [];
  if (sel.type === 'left') return [h('div.tipName', icon(R.left.name, 18), R.title), h('div', R.left.layout ? 'in a layout not pasted here' : 'left out of the layout'), h('div.quiet', R.left.key)];
  const top = R.rows.length ? topOf(app, R.rows) : [], v = R.block?.verdict;
  return [h('div.tipName', R.title), h('div', plural(R.rows.length, 'piece')), top.length ? h('div.lanesTip', h('span.quiet', 'machines'), top.map(([n, k]) => h('span', icon(n, 16), k))) : null, v ? h('div.quiet', v.word + (v.say ? ': ' + v.say : '')) : null];
}
/** What a set of machines makes, most first. */
export function topOf(app, rows, max = 5) { const n = new Map(); for (const r of rows) { const k = app.recipeOf(r); if (k) n.set(k, (n.get(k) || 0) + 1); } return [...n].sort((a, b) => b[1] - a[1]).slice(0, max); }
export { netsOf, rate, time, css, save, setLayer };

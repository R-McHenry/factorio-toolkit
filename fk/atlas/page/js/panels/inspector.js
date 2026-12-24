// Everything known about what is selected, under the name of where it comes from.
import { fateOf } from '../data.js';
import { state, set, on, packSel } from '../state.js';
import { h, clear, pretty, rate, pct, num, time, watts, plural, css, onFrame, count, byCount } from '../util.js';
import { icon } from '../icons.js';
import { netsOf, netEnds } from '../select.js';
import { statusOf, loadColor, itemColor, TRADES, EMPTY } from '../palette.js';
import { topOf } from '../ui.js';
import { modules } from '../query.js';
import { wants, filters } from '../flow.js';
import { byVerdict, tally, words, verdictBox } from './verdicts.js';

const WAY = { 0: 'north', 4: 'east', 8: 'south', 12: 'west' };

export function inspector(app, el) {
  const go = sel => app.goto(sel), peek = sel => ({ onmouseenter: () => set({ peek: sel }), onmouseleave: () => set({ peek: null }) });
  const link = (text, sel, cls = '') => h('button.link', { class: cls, onclick: () => go(sel), ...peek(sel) }, text);
  const part = (title, from, ...kids) => { kids = kids.flat(3).filter(Boolean); return kids.length ? h('div.part', h('h4', title, from ? h('em', from) : null), kids) : null; };
  const kv = (k, v) => v === null || v === undefined || v === '' || v === false ? null : h('div.kv', h('span', k), h('span', v));
  const list = (pairs, max = 12) => pairs.length ? h('div.bill', pairs.slice(0, max).map(([n, k, q, say]) => h('button', { title: say || pretty(n), onclick: () => q && go(q), ...(q ? peek(q) : {}) }, icon(n, 20), h('em', typeof k === 'number' ? num(k) : k))), pairs.length > max ? h('em', `+${pairs.length - max}`) : null) : null;

  function crumbs(b, inst, leaf) {
    if (!b) return null; const out = []; let i = inst;
    while (i >= 0) { const p = b.inst[i].path; out.unshift(link(p.split('/').pop(), { type: 'instance', block: b.id, path: p })); i = b.inst[i].parent; }
    out.unshift(link(b.label, { type: 'block', id: b.id }));
    return h('div.crumbs', out.flatMap((x, k) => k ? [h('i', '›'), x] : [x]), leaf ? [h('i', '›'), leaf] : null);
  }
  function sourceLine(ref) {
    if (!ref) return null; const t = app.s.blocks.get(ref.block)?.design?.files?.[ref.file]?.split('\n')[ref.line - 1]; if (t === undefined) return null;
    return part('Source', `${ref.file}, line ${ref.line}`, h('button.srcline', { onclick: () => set({ tab: 'source' }), title: 'Open the source here' }, t.trim()));
  }

  // ---- the four figures, always by name ----
  const FOUR = [['asked', 'Asked', 'what the design wants to be possible here'], ['planned', 'Planned', 'what will flow here on average once it settles'], ['carry', 'Can carry', 'the most the route can bring, with the other ends drawing too'], ['measured', 'Measured', 'what flowed in a test game']];
  const four = c => { const max = Math.max(1e-9, ...FOUR.map(([k]) => c[k] || 0)); return h('div.four', FOUR.map(([k, l, say]) => h('div', { class: k + (c[k] === null || c[k] === undefined ? ' none' : '') + (k === 'carry' && c.met === false && c.out < 0 ? ' short' : ''), title: say }, h('span', l), h('b', h('i', { style: { width: 100 * (c[k] || 0) / max + '%' } })), h('em', c[k] === null || c[k] === undefined ? 'no figure' : rate(c[k]) + '/s')))); };
  const dots = (b, cs, max) => { const X = v => 4 + 92 * Math.min(1, v / max); return cs.map(c => { const sel = c.out >= 0 && !(b.leftOut[c.out].row >= 0) ? { type: 'left', block: b.id, i: c.out } : c.out >= 0 ? { type: 'entity', row: b.leftOut[c.out].row } : c.row >= 0 ? { type: 'entity', row: c.row } : null; return h('div.end', { class: c.out >= 0 ? 'gone' : c.met === false ? 'short' : '', onclick: () => sel && go(sel), title: FOUR.map(([k, l]) => `${l} ${c[k] === null || c[k] === undefined ? 'no figure' : rate(c[k]) + '/s'}`).join('\n'), ...(sel ? peek(sel) : {}) }, h('span', c.name.replace(/^\./, '')), h('b', h('i.carry', { style: { width: X(c.carry || 0) + '%' } }), c.asked ? h('i.asked', { style: { left: X(c.asked) + '%' } }) : null, c.planned !== null ? h('i.planned', { style: { left: X(c.planned) + '%' } }) : null, c.measured !== null ? h('i.measured', { style: { left: X(c.measured) + '%' } }) : null), h('em', c.out >= 0 ? { gone: 'left out', layout: 'not pasted', row: 'other paste' }[fateOf(b.leftOut[c.out])] : rate(c.carry))); }); };
  const key4 = () => h('div.key4', h('span', h('i.asked'), 'asked'), h('span', h('i.planned'), 'planned'), h('span', h('i.carry'), 'can carry'), h('span', h('i.measured'), 'measured'));

  function lanePart(r) {
    const b = app.s.blockOf(r), nodes = b?.nodesOf?.get(r); if (!nodes) return null; const L = b.lanes, own = nodes.filter(v => L.kind[v] !== 'machine'); if (!own.length) return null;
    return part(own[0] !== undefined && L.kind[own[0]] === 'inserter' ? 'Hand' : 'Lanes', 'load with the supplies open', own.map(v => { const f = L.cap[v] ? (L.load[v] || 0) / L.cap[v] : 0; return h('div.lane', h('span', { L: 'left', R: 'right' }[L.lane[v]] || ''), h('b', h('i', { style: { width: Math.min(100, f * 100) + '%', background: css(f > 0 ? loadColor(Math.min(1, f)) : EMPTY) } })), h('em', `${rate(L.load[v] || 0)} of ${rate(L.cap[v])}/s`), h('span.icons', (L.items[v] || []).map(i => icon(L.dict.items[i], 16)))); }));
  }
  function recipePart(r) {
    const s = app.s, name = app.recipeOf(r), R = app.bundle.facts.recipes?.[name], f = s.nameOf(r).facts; if (!R) return null;
    const speed = f.crafting_speed, item = ([n, k]) => h('button', { title: `${k} ${pretty(n)}`, onclick: () => go({ type: 'item', name: n }), ...peek({ type: 'item', name: n }) }, icon(n, 24), h('em', num(k)));
    return part('Recipe', pretty(name), h('div.recipe', R.in.map(item), h('i', '→'), R.out.map(item)), speed ? h('div.quiet', `${rate(R.seconds / speed)} s a craft, ${rate(R.out[0][1] * speed / R.seconds)}/s made at full speed, before modules and beacons`) : h('div.quiet', `${R.seconds} s a craft at speed 1`));
  }
  function livePart(r) {
    const L = app.s.live; if (!L) return null; const w = L.word(r), held = L.held(r), req = L.requests?.[r], lack = L.awaits?.[r]; if (w === null && !held.length) return null;
    const by = new Map(); for (const x of held) { const p = x.place.replace(/_/g, ' '); (by.get(p) || by.set(p, []).get(p)).push([x.item, Math.round(x.n * 10) / 10, { type: 'item', name: x.item }]); }
    const p = L.progress[r];
    return part('Then', `read at ${time(L.tick)}`, w !== null ? h('div.status', h('i.dot', { style: { background: statusOf(w)[1] } }), statusOf(w)[0], w && w !== 'ghost' ? h('em', w) : null) : null, p !== null && p !== undefined && p >= 0 ? h('div.lane', h('span', 'craft'), h('b', h('i', { style: { width: p * 100 + '%', background: statusOf(w)[1] } })), h('em', pct(p))) : null,
      [...by].map(([k, v]) => h('div.held', h('span', k), list(v, 8))), req ? h('div.held', h('span', 'asks robots for'), list(req.map(([n, k]) => [n, k, { type: 'item', name: n }]))) : null, lack ? h('div.held.badT', h('span', 'waits for'), list(lack.map(([n, k]) => [n, k, { type: 'item', name: n }]))) : null, kv('robot network', L.network?.[r]), kv('power grid', L.grid?.[r]));
  }
  function builtPart(r) {
    const s = app.s; if (s.tick[r] < 0) return null; const name = s.pasteName(r), acts = app.bundle.play?.actions || [], i = acts.findIndex(a => (a.by ?? a.name) === name && a.pasted), a = acts[i];
    return part('Built', a ? `plan line ${a.line}` : '', kv('paste', i >= 0 ? link(name, { type: 'paste', i }) : name), kv('pasted at', h('button.link', { onclick: () => set({ t: s.tick[r] }), title: 'Set the clock here' }, time(s.tick[r]))), kv('all of it up', s.built[r] >= 0 ? (s.built[r] > s.tick[r] ? `by ${time(s.built[r])}` : 'at once') : 'never'), s.until[r] < Infinity ? kv('taken away', h('button.link', { onclick: () => set({ t: s.until[r] }), title: 'Set the clock here' }, time(s.until[r]))) : null);
  }
  function settings(r) {
    const a = app.s.attr(r), out = [], m = modules(a); if (m.length || a.items) { let n = []; try { n = JSON.parse(a.items).map(i => [i.id?.name || i.name, i.items?.in_inventory?.length || i.count || 1]); } catch { /* shown raw below */ } if (n.length) out.push(h('div.held', h('span', 'modules'), list(n))); }
    const w = wants(a); if (w.length) { let q = []; try { q = JSON.parse(a.request_filters).sections.flatMap(x => x.filters || []).map(f => [f.name, f.count, { type: 'item', name: f.name }]); } catch { /* none */ } out.push(h('div.held', h('span', 'requests'), list(q))); }
    const f = filters(a); if (f?.length) out.push(h('div.held', h('span', 'only takes'), list(f.map(x => [x, '', { type: 'item', name: x }]))));
    for (const [k, l] of [['circuit_condition', 'runs while'], ['logistic_condition', 'runs while stock']]) if (a[k]) { try { const c = JSON.parse(a[k]); if (c.first_signal) out.push(h('div.held', h('span', l), h('span.cond', icon(c.first_signal.name, 18), ` ${c.comparator || '<'} ${c.second_signal?.name ? pretty(c.second_signal.name) : num(c.constant ?? 0)}`))); } catch { /* odd text */ } }
    out.push(kv('fuel', a.fuel ? [icon(a.fuel, 18), ' ' + pretty(a.fuel)] : ''), kv('mines', a.resource && [icon(a.resource, 18), ' ' + pretty(a.resource)]), kv('priority', [a.input_priority && 'in ' + a.input_priority, a.output_priority && 'out ' + a.output_priority].filter(Boolean).join(', ')));
    return part('Settings', '', out);
  }

  // ---- one entity ----
  function entity(P) {
    const s = app.s, r = P.main, nm = s.nameOf(r), b = P.block, f = nm.facts, k = r * 4, nets = netsOf(s, b, r), conns = b?.connAt?.get(r) || [], d = app.duty(r), size = [s.box[k + 2] - s.box[k] + 1, s.box[k + 3] - s.box[k + 1] + 1];
    return [
      h('div.head', icon(app.pics?.[r] || nm.name, 36), h('div', h('h2.cap', pretty(nm.name)), h('div.quiet', `${s.at[r * 2]}, ${s.at[r * 2 + 1]}`, s.d[r] >= 0 && WAY[s.d[r]] && [1, 2, 3, 10].includes(nm.shape) ? `, ${nm.shape === 10 ? 'drops' : 'runs'} ${WAY[s.d[r]]}` : '', nm.shape === 4 ? `, picks up from the ${WAY[s.d[r]]}` : '', size[0] * size[1] > 1 ? `, ${size[0]} by ${size[1]}` : ''))),
      crumbs(b, P.inst, s.key[r].split('/').pop()),
      h('div.acts', h('button', { onclick: () => go({ type: 'trace', row: r, way: 'up' }), ...peek({ type: 'trace', row: r, way: 'up' }), title: 'Everything that reaches it' }, '◂ What feeds it'), h('button', { onclick: () => go({ type: 'trace', row: r, way: 'down' }), ...peek({ type: 'trace', row: r, way: 'down' }), title: 'Everything it reaches' }, 'What it feeds ▸'), h('button', { onclick: () => app.frame(P.sel) }, 'Frame')),
      nets.length ? part('Net', '', nets.map(n => { const q = b?.rateNets?.get(n); return h('div.kv', link(n, { type: 'net', block: b?.id, net: n }), h('span', q ? (q.state.cls === 'bad' || q.state.cls === 'warn' ? h('span.' + q.state.cls + 'T', q.state.id === 'short' ? `short: ${rate(q.carry)} of ${rate(q.asked)}/s` : q.state.long.toLowerCase()) : q.asked > 0 ? `${rate(q.asked)}/s asked, met` : 'joined') : 'no figure')); })) : null,
      recipePart(r),
      d ? part('Duty', 'of the rate plan', h('div.lane', h('span', 'runs'), h('b', h('i', { style: { width: pct(d.duty), background: '#4a9bd0' } })), h('em', pct(d.duty))), kv('held back by', { output: 'what its output can take', full: 'nothing: it runs all the time', input: 'what comes in' }[d.limit] || d.limit)) : null,
      lanePart(r),
      conns.map(c => part(`${c.role === 'driver' ? 'Gives' : 'Takes'} ${c.net}`, c.name.replace(/^\./, ''), four(c))),
      livePart(r), settings(r), builtPart(r), sourceLine(P.ref),
      part('Figures', 'of the game', kv('belt', f.belt_speed && rate(f.belt_speed * 480) + '/s both lanes'), kv('speed', f.crafting_speed || f.mining_speed), kv('power', f.energy?.usage_w ? watts(f.energy.usage_w) + (f.energy.source !== 'electric' ? ` of ${f.energy.source === 'burner' ? 'fuel' : f.energy.source}` : '') : ''), kv('gives', f.energy?.output_w && watts(f.energy.output_w)), kv('wire reach', f.max_wire_distance), kv('underground reach', f.max_distance)),
    ];
  }
  // ---- a net ----
  function net(P) {
    const b = P.block, o = b.nets?.get(P.net), q = b.rateNets?.get(P.net), ends = netEnds(b, P.net), con = ends.filter(e => e.role === 'consumer'), dr = ends.filter(e => e.role === 'driver');
    const cs = (b.connOf?.get(P.net) || []).slice().sort((x, y) => (x.met === false && x.out < 0 ? 0 : 1) - (y.met === false && y.out < 0 ? 0 : 1) || (y.asked || 0) - (x.asked || 0)), C = cs.filter(c => c.role === 'consumer'), D = cs.filter(c => c.role === 'driver'), most = l => { const v = l.map(c => Math.max(c.asked || 0, c.planned || 0, c.measured || 0, Math.min(c.carry || 0, 3 * (c.asked || 1e9)))).sort((x, y) => x - y); return Math.max(1e-9, Math.min(v[v.length - 1] || 0, 2.2 * (v[Math.floor(v.length * .7)] || 1e9))); };
    const kinds = topOf(app, P.rows, 6);
    return [
      h('div.head', o?.items.size ? icon([...o.items][0], 36) : null, h('div', h('h2', P.net), h('div.quiet', `net of ${b.label}, ${plural(P.rows.length, 'piece')}`))), crumbs(b, -1),
      o?.items.size ? h('div.bill', [...o.items].map(i => h('button', { title: pretty(i), onclick: () => go({ type: 'item', name: i }) }, icon(i, 20)))) : null,
      q ? h('div.verdict', { class: q.state.cls }, h('b', q.state.long), q.state.say ? h('div', q.state.say) : ` ${rate(q.asked)}/s asked, can carry ${rate(q.carry)}/s`, q.reason && !['left-out', 'met', 'joined'].includes(q.state.id) ? h('div.quiet', q.reason) : null) : h('div.note', 'fk wrote no figures for this net.'),
      q?.cut.length ? part('Full here', 'what limits it', q.cut.slice(0, 12).map(c => h('div.kv', link(`${{ hand: 'inserter', lane: 'lane', splitter: 'splitter' }[c.kind] || c.kind}${c.lane ? { L: ', left', R: ', right' }[c.lane] : ''} at ${c.cell.join(', ')}`, { type: 'entity', row: c.row }), h('span', rate(c.rate) + '/s')))) : null,
      q?.leaks.length ? part('Runs into', plural(q.leaks.length, 'place'), q.leaks.slice(0, 8).map(l => h('div.say', l)), q.leaks.length > 8 ? h('div.note', `and ${q.leaks.length - 8} more`) : null) : null,
      C.length ? part(plural(C.length, 'taker'), 'items a second', key4(), dots(b, C.slice(0, 60), most(C)), C.length > 60 ? h('div.note', `and ${C.length - 60} more`) : null) : con.length ? part(plural(con.length, 'taker'), '', con.slice(0, 20).map(e => h('div.kv', e.row >= 0 ? link(e.name, { type: 'entity', row: e.row }) : e.name))) : null,
      D.length ? part(plural(D.length, 'giver'), 'items a second', dots(b, D.slice(0, 40), most(D)), D.length > 40 ? h('div.note', `and ${D.length - 40} more`) : null) : dr.length ? part(plural(dr.length, 'giver'), '', dr.slice(0, 20).map(e => h('div.kv', e.row >= 0 ? link(e.name, { type: 'entity', row: e.row }) : e.name))) : null,
      kinds.length ? part('Machines on it', '', list(kinds.map(([n, k]) => [n, k, { type: 'recipe', name: n }]))) : null,
      o && o.paths.length > 1 ? part('Written as', plural(o.paths.length, 'net'), h('div.quiet', o.paths.slice(0, 8).map(p => p.path).join(', ') + (o.paths.length > 8 ? '…' : ''))) : null, sourceLine(P.ref),
    ];
  }
  // ---- many pieces ----
  function many(P, sub) {
    const s = app.s, t = state.t, all = P.rows.length, rows = t === null ? P.rows : P.rows.filter(r => s.stands(r, t)), then = t === null ? '' : ` at ${time(t)}`; if (all && !rows.length) return [part('Built of', '', h('div.note', `None of it stands${then}.`)), sub];
    const names = byCount(count(rows.map(r => s.nameOf(r).name))), makes = topOf(app, rows, 14), making = rows.reduce((n, r) => n + (app.recipeOf(r) ? 1 : 0), 0); let draw = 0; for (const r of rows) { const e = s.nameOf(r).facts.energy; if (e?.source === 'electric' && e.usage_w && !/output/.test(e.priority || '')) draw += e.usage_w; }
    const st = s.live ? byCount(count(rows.map(r => s.live.word(r)).filter(w => w))) : [], duty = rows.map(r => app.duty(r)?.duty).filter(v => v !== undefined), B = P.box;
    const conns = P.block?.rates && P.inst >= 0 ? P.block.rates.connections.filter(c => { let i = P.block.ports[c.port]?.inst; while (i >= 0) { if (i === P.inst) return true; i = P.block.inst[i].parent; } return false; }) : [], bad = conns.filter(c => c.met === false && c.out < 0), gone = conns.filter(c => c.out >= 0).length;
    return [
      makes.length ? part('Machines by what they make', plural(making, 'machine'), list(makes.map(([n, k]) => [n, k, { type: 'recipe', name: n }, `${plural(k, 'machine')} ${k === 1 ? 'makes' : 'make'} ${pretty(n)}`]), 14)) : null,
      part('Built of', rows.length < all ? `${rows.length.toLocaleString('en')} of ${plural(all, 'piece')}${then}` : plural(rows.length, 'piece') + then, list(names.map(([n, k]) => [n, k, { type: 'query', q: 'name=' + n }]), 15)),
      conns.length ? part('Its ends', '', kv('met', conns.length - bad.length - gone), gone ? kv('of pieces left out', gone) : null, bad.length ? kv('short', h('span.badT', bad.length)) : null, bad.length ? [key4(), dots(P.block, bad.slice(0, 12), Math.max(...bad.map(c => Math.max(c.asked || 0, c.carry || 0))))] : null) : null,
      duty.length ? part('Duty', plural(duty.length, 'machine'), h('div.hist', Array.from({ length: 10 }, (_, i) => duty.filter(d => Math.min(9, Math.floor(d * 10)) === i).length).map((n, i, a) => h('i', { title: `${i * 10} to ${i * 10 + 10}%: ${n}`, style: { height: 100 * n / Math.max(...a) + '%' } }))), h('div.histx', h('span', '0%'), h('span', 'of the time'), h('span', '100%'))) : null,
      st.length ? part('Then', `read at ${time(s.live.tick)}`, h('div.stack', st.map(([w, n]) => h('i', { title: `${statusOf(w)[0]}: ${n}`, style: { flex: n, background: statusOf(w)[1] } }))), st.slice(0, 7).map(([w, n]) => h('div.kv', h('span', h('i.dot', { style: { background: statusOf(w)[1] } }), statusOf(w)[0]), h('span', n)))) : null,
      part('Size', '', B ? kv('cells', `${B[2] - B[0] + 1} by ${B[3] - B[1] + 1}, from ${B[0]}, ${B[1]}`) : null, kv('power at full work', draw ? watts(draw) : '')), sub,
    ];
  }
  const title = (P, quiet, ic) => h('div.head', ic || null, h('div', h('h2', { class: ['item', 'recipe', 'trace'].includes(P.sel.type) ? 'cap' : '' }, P.title), quiet ? h('div.quiet', quiet) : null));
  const frameBtn = P => h('div.acts', h('button', { onclick: () => app.frame(P.sel) }, 'Frame'), P.rows.length ? null : null);

  /** Which design a block is, and what stands beside it. */
  function madeFrom(b) {
    const m = b.meta, leaf = p => String(p).split('/').pop(), par = Object.entries(m.params || {});
    return part('Made from', '', m.source ? kv('design', h('button.link', { title: m.source, onclick: () => set({ tab: 'source' }) }, leaf(m.source))) : m.file ? kv('layout', h('span', { title: m.file }, leaf(m.file))) : null, kv('module', m.module), par.length ? kv('given', par.map(([k, v]) => `${k} ${v}`).join(', ')) : null,
      m.with?.length ? h('div.kv', h('span', 'judged with'), h('span', m.with.flatMap((id, i) => [i ? ', ' : '', link(id.replace(/_/g, ' '), { type: 'block', id })]))) : null,
      m.edited ? h('div.note', 'A script changed the design after it was read.') : null, m.differs ? h('div.note', `The design read again places ${plural(m.differs, 'piece')} otherwise.`) : null, m.absent ? h('div.note', `${plural(m.absent, 'instance')} of the design ${m.absent === 1 ? 'is' : 'are'} in none of its layouts.`) : null);
  }
  /** What a design places and its layout does not have. */
  function leftPart(b, inst = -1) {
    const w = b.w, path = inst >= 0 ? b.inst[inst].path + '/' : '', l = (w.leftOut || []).map((x, i) => ({ ...x, i })).filter(x => x.key.startsWith(path)); if (!l.length) return b.meta.left_out && inst < 0 && b.state !== 'here' ? part('Left out', plural(b.meta.left_out, 'piece')) : null;
    const KINDS = { gone: ['Left out', 'The design places them and the layout does not have them. The map shows them as hollow outlines.'], layout: ['Not pasted', 'Another layout of the design has them, and it is not pasted here. The map shows them as hollow outlines.'], row: ['Placed by another paste', 'The design places them too, and the layout does without.'] };
    return Object.entries(KINDS).map(([k, [name, say]]) => { const g = l.filter(x => fateOf(x) === k); return g.length ? part(name, plural(g.length, 'piece'), list(byCount(count(g.map(x => x.name)))), h('div.note', say),
      g.length <= 8 ? g.map(x => h('div.kv', link(x.key.replace(/^\./, ''), k === 'row' ? { type: 'entity', row: x.row } : { type: 'left', block: b.id, i: x.i }), h('span', `${x.box[0]}, ${x.box[1]}`))) : null) : null; });
  }
  function leftOne(P) {
    const x = P.left, b = P.block, cs = (b.rates?.connections || []).filter(c => c.out === P.sel.i);
    return [h('div.head', icon(x.name, 36), h('div', h('h2.cap', P.title), h('div.quiet', `${x.box[0]}, ${x.box[1]}, ${x.box[2] - x.box[0] + 1} by ${x.box[3] - x.box[1] + 1}`))), crumbs(b, P.inst, x.key.split('/').pop()),
      h('div.verdict.warn', h('b', x.layout ? 'Not pasted' : 'Left out'), h('div', x.layout ? `The design places it here. It is in the layout ${x.layout}, which is not pasted.` : 'The design places it here and the layout does not have it, as when a script takes it out after the design is read.')), frameBtn(P),
      cs.length ? part('It would', '', cs.map(c => h('div.kv', h('span', c.role === 'driver' ? 'give ' : 'take ', link(c.net, { type: 'net', block: b.id, net: c.net })), h('span', rate(c.asked) + '/s')))) : null, sourceLine(P.ref)];
  }
  function whole() {
    const s = app.s, M = app.bundle.manifest, V = [...s.blocks.values()].filter(b => b.meta.verdict), told = s.works.filter(w => w.blocks[0].verdict), G = byVerdict(s), t = state.t, all = []; for (let r = 0; r < (t === null ? s.n : s.all); r++) if (t === null || s.stands(r, t)) all.push(r);
    const blocks = t === null ? s.blocks.size : [...s.blocks.values()].filter(b => b.since <= t).length;
    return [
      h('div.head', h('div', h('h2', M.title || M.name), h('div.quiet', [t === null ? '' : `at ${time(t)}`, plural(all.length, 'piece'), blocks ? plural(blocks, 'block') : '', app.bundle.play ? time(app.tMax) + ' of play' : '', `fk ${M.fk}`].filter(Boolean).join(' · ')))),
      told.length > 3 ? h('button.tallyBox', { title: 'The list is under Faults', onclick: e => { if (!e.target.closest('.tally')) set({ tab: 'faults' }); } }, tally(app, G, () => set({ tab: 'faults' })), words(G), t === null ? null : h('div.note', `All ${s.blocks.size} blocks, as they stand at the end.`)) : null,
      V.length && V.length < s.blocks.size && told.length <= 3 ? h('div.note', `Judged: ${V.length} of ${s.blocks.size} blocks`) : null,
      told.length <= 3 ? told.map(w => verdictBox(app, w.blocks[0], true)) : null,
      all.length ? many({ rows: all, box: s.bounds, inst: -1 }) : h('div.note', 'Nothing stands yet.'),
      (M.missing || []).length ? part('Not in this bundle', '', M.missing.map(m => h('div.missing', h('b', m.part), ` ${m.why}`, h('code', m.how)))) : null,
    ];
  }

  let had = null;
  function draw() {
    const P = app.picked; if (!app.s) return; let out; const id = P ? packSel(P.sel) : '', y = id === had ? el.scrollTop : 0; had = id;
    if (!P) out = whole();
    else switch (P.sel.type) {
      case 'entity': out = entity(P); break;
      case 'net': out = net(P); break;
      case 'instance': { const x = P.block.inst[P.inst], ps = Object.entries(x.params || {}); out = [title(P, `${x.kind}${x.of ? ' ' + x.of : ''}`), crumbs(P.block, P.inst), frameBtn(P), many(P, [ps.length ? part('Given', '', ps.slice(0, 14).map(([k, v]) => kv(k, String(v)))) : null, leftPart(P.block, P.inst), sourceLine(P.ref)])]; break; }
      case 'block': out = [title(P, 'block' + (P.block.meta.nets ? `, ${plural(P.block.meta.nets, 'net')}` : '')), verdictBox(app, P.block), frameBtn(P), leftPart(P.block), madeFrom(P.block), many(P, P.block.state === 'here' && !P.block.rates && !P.block.meta.state ? h('div.note', 'fk wrote no rates for this block: only its layout was kept.') : null)]; break;
      case 'left': out = leftOne(P); break;
      case 'place': out = [title(P, 'machines standing together'), frameBtn(P), many(P)]; break;
      case 'paste': { const a = P.action; out = [title(P, `plan line ${a.line}`), h('div.srcline', a.words), part('In the run', '', kv('at', h('button.link', { onclick: () => set({ t: a.started }) }, time(a.started))), kv('all of it up', a.built > a.started ? `by ${time(a.built)}` : a.built < 0 || a.built === null ? 'never' : ''), kv('pasted', a.pasted || ''), kv('removed', a.removed || ''), kv('ordered out', a.ordered || '')), a.lines?.length ? part('The game answered', '', a.lines.slice(0, 6).map(l => h('div.say', l))) : null, P.rows.length ? [frameBtn(P), many(P)] : null]; break; }
      case 'line': { const t = P.block.design.files[P.ref.file]?.split('\n')[P.ref.line - 1] || ''; out = [title(P, plural(P.rows.length, 'piece') + ' written here'), h('div.srcline', t.trim()), P.rows.length ? many(P) : h('div.note', 'Nothing on the map comes straight from this line.')]; break; }
      case 'finding': { const f = P.finding; out = [title(P, f.where), h('div.verdict', { class: f.warning || f.out ? 'warn' : 'bad' }, f.out ? [h('b', f.code === 'partly-connected' ? 'The ends this net lacks belong to pieces the layout does not have.' : 'This end belongs to a piece the layout does not have.')] : null, f.msg, f.advice ? h('div', f.advice) : null), P.net ? kv('net', link(P.net, { type: 'net', block: P.block.id, net: P.net })) : null, crumbs(P.block, P.inst), sourceLine(P.ref), P.rows.length ? many(P) : h('div.note', 'It names no place on the map.')]; break; }
      case 'item': case 'recipe': { const R = app.bundle.facts.recipes?.[P.item || P.recipe]; const makers = P.rows.filter(r => app.bundle.facts.recipes?.[app.recipeOf(r)]?.out.some(o => o[0] === (P.item || P.recipe))), users = P.rows.filter(r => app.bundle.facts.recipes?.[app.recipeOf(r)]?.in.some(o => o[0] === P.item));
        out = [title(P, P.item ? 'item' : 'recipe', icon(P.item || P.recipe, 36)), R ? part('Recipe', `${R.seconds} s`, h('div.recipe', R.in.map(([n, k]) => h('button', { title: pretty(n), onclick: () => go({ type: 'item', name: n }) }, icon(n, 24), h('em', num(k)))), h('i', '→'), R.out.map(([n, k]) => h('button', { title: pretty(n) }, icon(n, 24), h('em', num(k)))))) : null, P.item ? part('Here', '', kv('machines that make it', makers.length || 'none'), kv('machines that use it', users.length || 'none')) : null, app.curve?.(P.item || app.product(P.recipe)), many(P)]; break; }
      case 'query': out = [title(P, plural(P.rows.length, 'piece')), P.rows.length ? [frameBtn(P), many(P)] : h('div.note', 'Nothing here answers to that.')]; break;
      case 'trace': { const far = Math.max(0, ...P.trace.values()), ends = P.rows.filter(r => app.recipeOf(r) || app.s.attr(r).resource || app.s.nameOf(r).shape === 9); out = [title(P, `${plural(P.rows.length, 'piece')}, up to ${far} steps away`), h('div.acts', h('button', { onclick: () => go({ type: 'entity', row: P.main }) }, 'Back to it'), h('button', { onclick: () => app.frame(P.sel) }, 'Frame')), ends.length ? part(P.sel.way === 'up' ? 'It starts at' : 'It ends at', plural(ends.length, 'piece'), list(byCount(count(ends.map(r => app.recipeOf(r) || app.s.attr(r).resource || app.s.nameOf(r).name))).map(([n, k]) => [n, k, { type: 'recipe', name: n }]))) : null, many(P)]; break; }
      default: out = [title(P)];
    }
    if (P) out.unshift(h('button.close', { title: 'Nothing selected (Esc)', onclick: () => set({ sel: null }) }, '×'));
    clear(el, out); el.scrollTop = y;
  }
  const again = onFrame(draw); on('picked blocks', again);
  // While the clock runs, what is counted by it is counted again a few times a second.
  let late = 0; on('t', () => { if (!late && !['entity', 'net', 'left', 'finding'].includes(app.picked?.sel.type)) late = setTimeout(() => { late = 0; again(); }, 250); }); on('block manifest', () => { if (!app.picked) again(); }); on('server', () => { if (app.picked?.sel.type === 'block') again(); });
  return { draw };
}
export { itemColor, TRADES };

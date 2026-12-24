// Turning a selection into what every panel needs: the rows it lights, its place, its names, its line of source.
import { boxOf, join } from './data.js';
import { TRADE, TRADES } from './palette.js';
import { pretty, plural } from './util.js';
import { runQuery } from './query.js';

/** {title, sub, rows, dim, main, box, block, net, inst, ref: {block, file, line}, ends} or null */
export function resolve(sel, app) {
  if (!sel) return null;
  const s = app.s, B = id => s.blocks.get(id);
  const make = o => ({ sel, rows: [], dim: true, main: -1, block: null, net: null, inst: -1, ref: null, ...o, box: o.box !== undefined ? o.box : boxOf(s, o.rows) });
  switch (sel.type) {
    case 'entity': {
      const r = sel.row; if (r === null || r < 0 || r >= s.all) return null;
      const nm = s.nameOf(r), b = s.blockOf(r), net = netOf(s, b, r), inst = b?.state === 'here' ? b.instOf.get(r) ?? -1 : -1;
      const flows = net && (nm.trade === TRADE.belt || nm.trade === TRADE.hand || nm.trade === TRADE.pipe);
      return make({ main: r, rows: flows ? netRows(b, net, s) : [r], dim: !!flows, title: pretty(nm.name), box: boxOf(s, [r]), block: b, net: net, inst, ref: inst >= 0 ? refOf(b, inst) : net && b?.state === 'here' ? netRef(b, net) : null });
    }
    case 'net': { const b = B(sel.block); if (!b) return null; return make({ rows: netRows(b, sel.net, s), title: sel.net, block: b, net: sel.net, ref: netRef(b, sel.net) }); }
    case 'instance': { const b = B(sel.block); if (!b || b.state !== 'here') return null; const i = b.byPath.get(sel.path); if (i === undefined) return null; const rows = b.rowsUnder(i); return make({ rows, title: sel.path, block: b, inst: i, ref: refOf(b, i), box: rows.length ? boxOf(s, rows) : b.boxes[i] }); }
    case 'block': { const b = B(sel.id); return b ? make({ rows: b.rows, title: b.label, block: b }) : null; }
    case 'place': { const p = app.places[sel.i]; return p ? make({ rows: p.rows, title: p.label }) : null; }
    case 'paste': {
      const a = app.bundle.play?.actions[sel.i]; if (!a) return null; const k = s.dict.pastes.indexOf(a.by ?? a.name), rows = []; if (k >= 0) for (let r = 0; r < s.all; r++) if (s.paste[r] === k) rows.push(r);
      return make({ rows, title: a.by || a.name || a.call, action: a, dim: rows.length > 0, box: rows.length ? boxOf(s, rows) : a.box });
    }
    case 'line': { const b = B(sel.block); if (!b || b.state !== 'here') return null; return make({ rows: lineRows(b, sel.file, sel.line, s), title: `${sel.file}, line ${sel.line}`, block: b, ref: { block: b.id, file: sel.file, line: sel.line } }); }
    case 'finding': { const b = B(sel.block); const f = b?.rates?.findings[sel.i]; if (!f || (sel.code && f.code !== sel.code)) return null; const p = findingPlace(b, f); return make({ rows: p.rows, title: f.code, block: b, finding: f, box: p.box, inst: p.inst, net: p.net, dim: p.rows.length > 0, ref: f.line ? { block: b.id, file: f.file || topFile(b), line: f.line } : p.inst >= 0 ? refOf(b, p.inst) : null }); }
    case 'left': { // a piece the design has and no layout does: a place without a row
      const b = B(sel.block), x = b?.state === 'here' ? b.leftOut?.[sel.i] : null; if (!x) return null; let p = x.key, i; while ((i = b.byPath.get(p)) === undefined && p.includes('/')) p = p.slice(0, p.lastIndexOf('/'));
      return make({ title: pretty(x.name), block: b, inst: i ?? -1, left: x, dim: false, box: x.box, ref: i === undefined ? null : refOf(b, i) });
    }
    case 'item': { const rows = app.rowsOfItem(sel.name); return make({ rows, title: pretty(sel.name), item: sel.name }); }
    case 'recipe': { const rows = []; for (let r = 0; r < s.n; r++) if (app.recipeOf(r) === sel.name) rows.push(r); return make({ rows, title: pretty(sel.name), recipe: sel.name }); }
    case 'query': { const q = runQuery(sel.q, app); return make({ rows: q.rows, title: sel.q, query: q }); }
    case 'trace': { const d = app.trace(sel.row, sel.way), rows = [...d.keys()]; return make({ rows, main: sel.row, title: `${sel.way === 'up' ? 'What feeds' : 'What is fed by'} ${pretty(s.nameOf(sel.row).name)}`, block: s.blockOf(sel.row), trace: d }); }
  }
  return null;
}

export function netOf(s, b, r) { if (s.net[r] < 0) return null; const a = s.netParts[s.net[r]].all[0]; return b?.state === 'here' ? b.pathNet.get(a) || a : a; }
export function netsOf(s, b, r) { if (s.net[r] < 0) return []; return [...new Set(s.netParts[s.net[r]].all.map(a => b?.state === 'here' ? b.pathNet.get(a) || a : a))]; }
export function netRows(b, net, s) {
  if (b.state !== 'here') return b.rows.filter(r => s.net[r] >= 0 && s.netParts[s.net[r]].all.includes(net));
  const set = new Set(b.nets.get(net)?.rows || []);
  const memo = b.lit || (b.lit = new Map()), had = memo.get(net); if (had) return had;
  let flows = false; const ends = netEnds(b, net).filter(e => e.row >= 0);
  if (b.lanes?.through?.[net]) { const t = b.lanes.through[net]; for (let i = 0; i < t.length; i += 2) if (t[i + 1] > 0 && b.lanes.row[t[i]] >= 0) { set.add(b.lanes.row[t[i]]); flows = true; } }
  if (!flows && !b.nets.get(net)?.fluid) { // no flow of fk's to follow: the lanes between its givers and its takers, off the map
    const to = ends.filter(e => e.role === 'consumer').map(e => e.row); if (to.length) for (const r of s.flowOf().between(ends.filter(e => e.role === 'driver').map(e => e.row), to)) if (s.blockOf(r)?.w === b.w) set.add(r);
  }
  for (const e of ends) set.add(e.row);
  const out = [...set]; memo.set(net, out); return out;
}
/** Where a net begins and ends: from the rates when there are any, else from the design's ports. */
export function netEnds(b, net) {
  if (b.state !== 'here') return [];
  const c = b.connOf.get(net);
  if (c) return c.map(x => ({ port: x.port, role: x.role, row: x.row, name: x.name, conn: x, cell: b.portCell(x.port) }));
  const o = b.nets.get(net), seen = new Set(), out = [];
  for (const p of o?.paths || []) for (const x of p.connections || []) if (!seen.has(x.port)) { seen.add(x.port); const m = b.ports[x.port]; if (m && (m.machine >= 0 || !m.path.includes('/'))) out.push({ port: x.port, role: x.role, row: b.portRow(x.port), name: m.path, conn: null, cell: b.portCell(x.port) }); }
  return out;
}
/** The source a block is made from, among the files its design was read from. */
export function topFile(b) { const D = b.design, f = Object.keys(D?.files || {}); return f.includes(D?.top) ? D.top : f.find(x => x.startsWith(b.id)) || f[f.length - 1]; }
export function refOf(b, i) { const w = b.inst[i]?.written; return w ? { block: b.id, file: w[0], line: w[1] } : null; }
function netRef(b, net) { const p = b.nets?.get(net)?.paths.find(x => x.path === net) || b.nets?.get(net)?.paths.slice(-1)[0]; return p?.written ? { block: b.id, file: p.written[0], line: p.written[1] } : null; }

/** What a line of source wrote: its instances with all they hold, and the nets it names. */
export function lineRows(b, file, line, s) {
  const set = new Set(), hit = w => w && w[0] === file && w[1] === line;
  b.inst.forEach((x, i) => { if (hit(x.written)) b.w.rowsUnder(i).forEach(r => set.add(r)); });
  for (const n of b.design?.nets || []) if (hit(n.written)) for (const r of b.w.rows) if (s.net[r] >= 0 && s.netParts[s.net[r]].all.some(a => a === n.path || (a === n.joined && n.path === n.joined))) set.add(r);
  b.ports.forEach((p, i) => { if (hit(p.written)) { const r = b.portRow(i); if (r >= 0) set.add(r); } });
  return [...set];
}

/** The place a finding speaks of. It names a port, an instance, a stack's cell or a map cell. */
export function findingPlace(b, f) {
  const s = b.s, w = String(f.where || '');
  const cell = /\((-?\d+),(-?\d+)/.exec(w), path = w.replace(/\s*\(.*$/, '').replace(/\[(\d+)\]/g, '/$1').trim();
  const at = (c, extra) => { const r = s.cell(c[0], c[1]); return { rows: r >= 0 ? [r] : [], box: [c[0], c[1], c[0], c[1]], inst: -1, net: null, ...extra }; };
  if (cell) return at([+cell[1], +cell[2]], { net: null });
  const pi = b.portByPath.get(path) ?? b.portByPath.get(path.replace(/^\./, ''));
  const dot = path.lastIndexOf('.'), inst = b.byPath.get(dot > 0 ? path.slice(0, dot) : path) ?? -1;
  if (pi !== undefined) { const c = b.portCell(pi), r = b.ports[pi].machine; if (r >= 0 && r !== null) return { rows: [r], box: boxOf(s, [r]), inst, net: null }; if (c) return at(c, { inst }); }
  if (inst >= 0) { const rows = b.w.rowsUnder(inst); return { rows, box: boxOf(s, rows) || b.boxes[inst], inst, net: null }; }
  if (b.nets.has(path)) { const rows = netRows(b, path, s); return { rows, box: boxOf(s, rows), inst: -1, net: path }; }
  const net = /net (\S+)/.exec(f.msg || ''); if (net && b.nets.has(net[1])) { const rows = netRows(b, net[1], s); return { rows, box: boxOf(s, rows), inst: -1, net: net[1] }; }
  return { rows: [], box: null, inst: -1, net: null };
}

/** One line about an entity, for the pointer. */
export function lineOf(app, r) {
  const s = app.s, nm = s.nameOf(r), b = s.blockOf(r), out = [];
  const rec = app.recipeOf(r); if (rec) out.push(pretty(rec)); else if (s.attr(r).resource) out.push(pretty(s.attr(r).resource));
  const n = netsOf(s, b, r); if (n.length) out.push('net ' + n.join(', '));
  return out;
}
/** One step out: an entity to its module, a module to its parent, the outermost to the block, a block to nothing. */
export function outward(sel, app) {
  const r = resolve(sel, app); if (!r) return null;
  if (sel.type === 'instance') { const p = r.block.inst[r.inst].parent; return p >= 0 ? { type: 'instance', block: r.block.id, path: r.block.inst[p].path } : { type: 'block', id: r.block.id }; }
  if (sel.type === 'block' || sel.type === 'place') return null;
  if (r.inst >= 0) return { type: 'instance', block: r.block.id, path: r.block.inst[r.inst].path };
  if (sel.type === 'entity' && r.net) return { type: 'net', block: r.block.id, net: r.net };
  if (r.block) return { type: 'block', id: r.block.id };
  return null;
}
export { join, TRADES, plural };

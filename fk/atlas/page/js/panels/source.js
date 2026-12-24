// The .fk text, with the selection's line marked. A line selects what it wrote.
import { state, set, on } from '../state.js';
import { h, clear, onFrame, plural } from '../util.js';
import { topFile } from '../select.js';

export function sourcePanel(app, el) {
  const head = h('div.chips'), text = h('div.code'); el.append(head, text);
  let block = null, file = null, drawn = '', wrote = null, work = null;

  function pickBlock() {
    const p = app.picked;
    if (p?.block?.state === 'here' && Object.keys(p.block.design?.files || {}).length) return p.block;
    if (p?.block && p.block.state !== 'loading' && !(p.block.state === 'far' && p.block.has('rates'))) return null;      // it has none, and another's would mislead
    if (block && app.s.blocks.get(block.id) === block && Object.keys(block.design?.files || {}).length) return block;
    return [...app.s.blocks.values()].find(b => b.state === 'here' && Object.keys(b.design?.files || {}).length) || null;
  }
  /** How many pieces each line wrote, by file. */
  function linesOf(b) {
    if (b.wrote) return b.wrote; const m = new Map(), add = (w, n) => { if (!w) return; const k = w[0] + ':' + w[1]; m.set(k, (m.get(k) || 0) + n); };
    b.inst.forEach((x, i) => add(x.written, b.w.total[i])); for (const n of b.design.nets || []) add(n.written, 0); b.ports.forEach(p => add(p.written, 0));
    return b.wrote = m;
  }
  const KEY = /\b(module|port|net|box|in|out|set|stack|literal|Literal|use|import|for|if|else|cover|power|wire|circuit|ask|route|design|at|rot|mirror|let|with|place|line|text)\b/g;
  const esc = t => t.replace(/&/g, '&amp;').replace(/</g, '&lt;');
  function paint(t) {
    const c = t.indexOf('#'), code = c >= 0 ? t.slice(0, c) : t, rem = c >= 0 ? t.slice(c) : '';
    return code.split(/("[^"]*")/).map((p, i) => i % 2 ? `<s>${esc(p)}</s>` : esc(p).replace(KEY, '<b>$1</b>').replace(/(^|[^\w$#.-])(-?\d+(?:\.\d+)?)/g, '$1<u>$2</u>').replace(/(\$\w+)/g, '<i>$1</i>')).join('') + (rem ? `<em>${esc(rem)}</em>` : '');
  }
  function draw() {
    if (el.hidden || !app.s) return;
    const b = block = pickBlock(), ref = app.picked?.ref;
    if (!b) { const any = app.picked?.block; clear(head); clear(text, h('div.note', any ? (any.meta.state === 'waiting' ? `The source of ${any.label} comes when fk has judged it.` : `The bundle holds no source for ${any.label}: ${any.meta.why || 'only its layout was kept'}.`) : 'No source in this bundle. ' + (app.bundle.missing('blocks')?.how || ''))); drawn = ''; return; }
    const files = Object.keys(b.design.files); if (ref && ref.block === b.id && files.includes(ref.file)) file = ref.file; if (!files.includes(file)) file = topFile(b); if (work !== b.w) { work = b.w; drawn = ''; }
    clear(head, app.s.blocks.size > 1 ? h('span.lab', b.label) : null, files.map(f => h('button', { class: f === file ? 'on' : '', onclick: () => { file = f; drawn = ''; if (app.picked?.ref) set({ sel: null }); draw(); } }, f)));
    wrote = linesOf(b);
    if (drawn !== b.id + file) {
      drawn = b.id + file;
      clear(text, b.design.files[file].split('\n').map((t, i) => { const n = wrote.get(file + ':' + (i + 1)), d = h('div.ln', { class: n !== undefined ? 'does' : '', title: n ? `${plural(n, 'piece')} on the map` : '' }); d.dataset.n = i + 1; d.innerHTML = `<span class="no">${i + 1}</span><span class="tx" style="--in:${t.length - t.trimStart().length}">${paint(t.trimStart()) || ' '}</span>`; return d; }));
    }
    text.querySelectorAll('.ln.on').forEach(x => x.classList.remove('on'));
    if (ref && ref.block === b.id && ref.file === file) { const x = text.children[ref.line - 1]; if (x) { x.classList.add('on'); const a = x.offsetTop, H = text.clientHeight; if (a < text.scrollTop + 20 || a > text.scrollTop + H - 40) text.scrollTop = a - H * .4; } }
  }
  const lineAt = e => { const d = e.target.closest('.ln.does'); return d ? { type: 'line', block: block.id, file, line: +d.dataset.n } : null; };
  text.addEventListener('click', e => { const l = lineAt(e); if (l) app.goto(l); });
  let was = null; text.addEventListener('mouseover', e => { const l = lineAt(e); if (l?.line !== was) { was = l?.line; set({ peek: l }); } });
  text.addEventListener('mouseleave', () => { was = null; set({ peek: null }); });
  const again = onFrame(draw); on('picked surface block manifest', again);
  return { show: draw };
}

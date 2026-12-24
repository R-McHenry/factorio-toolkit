// The plan's text on the run's clock: what each line did and when, with the line of the moment marked.
import { state, set, on } from '../state.js';
import { h, clear, time, onFrame, plural } from '../util.js';

export function planPanel(app, el) {
  const P = app.bundle.play, list = h('div.code.plan'); el.append(list);
  if (!P?.plan?.length) { list.append(h('div.note', 'No plan here. ' + (app.bundle.missing('play') ? `${app.bundle.missing('play').why}. ${app.bundle.missing('play').how}` : ''))); return {}; }
  const acts = new Map(); P.actions.forEach((a, i) => { const l = acts.get(a.line) || acts.set(a.line, []).get(a.line); l.push({ ...a, i }); });
  const esc = t => t.replace(/&/g, '&amp;').replace(/</g, '&lt;'), WORDS = /\b(paste|decon|research|request|craft|when|made|built|researched|carry|turn|game|at|ghosts|in|and|or|over|view|fight|walk|take|put)\b/g;
  const paint = t => { const c = t.indexOf('#'), code = c >= 0 ? t.slice(0, c) : t; return esc(code).replace(WORDS, '<b>$1</b>').replace(/(^|\s)([\w-]+:)/, '$1<i>$2</i>') + (c >= 0 ? `<em>${esc(t.slice(c))}</em>` : ''); };
  const short = t => { const m = Math.floor(t / 3600); return m >= 60 ? `${Math.floor(m / 60)}:${String(m % 60).padStart(2, '0')}` : `0:${String(m).padStart(2, '0')}`; };
  let rows = null, over = false, was = -2;
  function build() {
    rows = P.plan.map((t, i) => { const a = acts.get(i + 1), d = h('div.ln', { class: a ? 'does' : '', title: a ? `${time(a[0].started)}${a.length > 1 ? `, ${plural(a.length, 'time')}` : ''}${a[0].pasted ? `, ${plural(a[0].pasted, 'piece')}` : ''}` : '' }); d.dataset.n = i + 1; d.innerHTML = `<span class="no">${a ? short(a[0].started) : ''}</span><span class="tx" style="--in:${t.length - t.trimStart().length}">${paint(t.trimStart()) || ' '}</span>`; return d; });
    clear(list, rows);
  }
  function follow() {
    if (el.hidden) return; if (!rows) build();
    const t = state.t ?? Infinity; let now = -1, at = -1;
    for (const [n, l] of acts) { const first = l[0].started, late = first > t; rows[n - 1].classList.toggle('later', late); for (const a of l) if (a.started <= t && a.started >= at) { at = a.started; now = n - 1; } }
    const sel = state.sel?.type === 'paste' ? P.actions[state.sel.i]?.line - 1 : -1, mark = sel >= 0 ? sel : state.t === null ? -1 : now;
    list.querySelectorAll('.on').forEach(x => x.classList.remove('on'));
    if (mark >= 0) { rows[mark].classList.add('on'); if (mark !== was && !over) { const x = rows[mark], a = x.offsetTop, H = list.clientHeight; if (a < list.scrollTop + 30 || a > list.scrollTop + H - 60) list.scrollTop = a - H * .4; } }
    was = mark;
  }
  const lineAt = e => { const d = e.target.closest('.ln.does'); return d ? acts.get(+d.dataset.n) : null; };
  list.addEventListener('click', e => { const a = lineAt(e)?.[0]; if (!a) return; if (a.pasted) { set({ t: a.started }); app.goto({ type: 'paste', i: a.i }); } else set({ t: a.started, sel: { type: 'paste', i: a.i } }); });
  let peeked = null; list.addEventListener('mouseover', e => { over = true; const a = lineAt(e)?.find(x => x.pasted); if (a?.i !== peeked) { peeked = a?.i; set({ peek: a ? { type: 'paste', i: a.i } : null }); } });
  list.addEventListener('mouseleave', () => { over = false; peeked = null; set({ peek: null }); });
  on('t sel', onFrame(follow));
  return { show: follow };
}

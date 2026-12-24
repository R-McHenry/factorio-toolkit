// The clock of a run: a strip to drag along, what was pasted when, and charts on the same axis.
// The map, the plan and every chart follow state.t (null is the end); state.since marks an earlier moment to compare with.
import { state, set, on } from '../state.js';
import { h, clear, clamp, css, mix, time, num, watts, pretty, plural, onFrame, rate, pct } from '../util.js';
import { icon } from '../icons.js';
import { TRADES, itemColor, statusOf, BAD } from '../palette.js';

const SIDE = 226, END = 132, FONT = '"Bahnschrift", "Segoe UI", sans-serif';
const TROUBLE = { 'no-power': 'no power', 'no-fuel': 'no fuel', 'no-ammo': 'no ammunition', 'no-material': 'waits for material', 'no-robots': 'waits for robots', 'out-of-reach': 'out of robots\' reach', 'no-storage': 'no storage', 'no-research': 'no research', damaged: 'being damaged' };
const LENGTHS = [20, 60, 180];

/** The figures of a run by the minute, worked out once. */
export class Run {
  constructor(play) {
    const T = this.T = play.tick, n = this.n = T.length; this.play = play; this.end = T[n - 1];
    this.span = Math.max(1, Math.round(n / 260));
    this.rates = new Map();
    const p = play.power || {}; this.watts = p.used_j?.length ? this.perSecond(p.used_j) : null; this.met = p.worst_met || [];
    this.capital = (play.capital || []).filter(c => c.by_status && Object.keys(c.by_status).length);
  }
  /** Which step a tick falls on: the last at or before it. */
  at(t) { const T = this.T; if (t === null || t >= this.end) return this.n - 1; let a = 0, b = this.n - 1; while (a < b) { const m = (a + b + 1) >> 1; if (T[m] <= t) a = m; else b = m - 1; } return a; }
  slope(v, i) { const a = Math.max(0, i - this.span), d = this.T[i] - this.T[a]; return d > 0 ? Math.max(0, (v[i] || 0) - (v[a] || 0)) / d : 0; }
  perSecond(v) { return v.map((_, i) => this.slope(v, i) * 60); }
  perMinute(kind, item) { const k = kind + item; let r = this.rates.get(k); if (!r) { const v = this.play[kind]?.[item]; if (!v) return null; this.rates.set(k, r = v.map((_, i) => this.slope(v, i) * 3600)); } return r; }
}

export function timeStrip(app, el) {
  const play = app.bundle.play, run = app.run = new Run(play), end = app.tMax;
  const canvas = h('canvas'), charts = h('div.charts'), knob = h('div.knob'), then = h('div.knob.then', { title: 'Drag: the moment to compare with' }), band = h('div.band'), cross = h('div.cross'), over = h('div.over', band, cross, then, knob), flag = h('div.flag');
  const btn = (label, title, fn, cls = '') => h('button', { title, onclick: fn, class: cls, 'aria-label': title }, label);
  const playB = btn('▶', 'Play the run (space)', () => toggle(), 'go'), when = h('b.when'), state_ = h('div.now');
  const speedB = btn('', 'How long the whole run takes to play', () => { long = LENGTHS[(LENGTHS.indexOf(long) + 1) % LENGTHS.length]; labels(); }), sinceB = btn('What changed', 'Light what is new since an earlier moment, and grey the rest', () => compare()), chartB = btn('Charts', 'Production, machines, power and trouble on this clock', () => set({ charts: !state.charts }));
  const track = h('div.track', canvas), side = h('div.side', h('div.keys', btn('⏮', 'The paste before (left arrow)', () => step(-1)), playB, btn('⏭', 'The next paste (right arrow)', () => step(1)), speedB), when, state_);
  el.append(charts, h('div.strip', side, track, h('div.ends', sinceB, chartB)), over, flag);
  let long = end > 40 * 3600 ? 60 : 20, playing = 0, marks = [], hoverX = null, rows = [], W = 600;

  const X = t => (t / end) * W, clock = () => state.t ?? end;
  const pastes = play.actions.map((a, i) => ({ ...a, i })).filter(a => a.pasted > 0);
  const stops = [...new Set(pastes.map(a => a.started))].sort((a, b) => a - b);

  // ---- what the strip shows ----
  function look() { // each paste's trade, and the count of pieces over time, from the map
    const s = app.s, by = new Map(), add = new Float64Array(400);
    for (let r = 0; r < s.all; r++) {
      if (s.tick[r] < 0) continue;
      const p = s.pasteName(r), t = s.nameOf(r).trade; let m = by.get(p); if (!m) by.set(p, m = new Map()); m.set(t, (m.get(t) || 0) + (s.nameOf(r).shape === 1 ? .25 : 1));
      add[Math.min(399, Math.floor(s.tick[r] / end * 400))]++; if (s.until[r] < Infinity) add[Math.min(399, Math.floor(s.until[r] / end * 400))]--;
    }
    let c = 0; const total = Array.from(add, v => c += v), top = Math.max(1, ...total), most = Math.max(1, ...pastes.map(a => a.pasted));
    marks = pastes.map(a => { const m = by.get(a.by ?? a.name), t = m ? [...m].sort((x, y) => y[1] - x[1])[0][0] : -1; return { a, here: !!m, color: t < 0 ? [110, 122, 130] : TRADES[t].rgb, h: 7 + 25 * Math.sqrt(a.pasted / most) }; });
    look.total = total.map(v => v / top); look.top = top;
  }
  function paper(cv, H) { const r = Math.min(2, devicePixelRatio || 1); cv.width = Math.round(W * r); cv.height = Math.round(H * r); cv.style.height = H + 'px'; const c = cv.getContext('2d'); c.scale(r, r); c.font = `11px ${FONT}`; return c; }
  const ticksOf = () => { const m = end / 3600, s = [1, 2, 5, 10, 15, 30, 60, 120, 180, 240, 360, 720, 1440].find(q => W / (m / q) > 86) || 1440; return Array.from({ length: Math.floor(m / s) + 1 }, (_, i) => i * s * 3600); };
  const say = t => t === 0 ? '0' : t % 216000 === 0 ? t / 216000 + ' h' : t < 216000 ? t / 3600 + ' m' : `${Math.floor(t / 216000)} h ${String(t / 3600 % 60).padStart(2, '0')}`;
  function drawStrip() {
    const H = 62, c = paper(canvas, H), base = 45;
    c.beginPath(); c.moveTo(0, base); look.total.forEach((v, i) => c.lineTo((i + .5) / 400 * W, base - v * 40)); c.lineTo(W, base); c.closePath(); c.fillStyle = '#232a30'; c.fill();
    for (const t of ticksOf()) { const x = X(t); c.fillStyle = '#343c43'; c.fillRect(Math.round(x), base, 1, 4); c.fillStyle = '#8b969e'; c.textAlign = x < 12 ? 'left' : x > W - 20 ? 'right' : 'center'; c.fillText(say(t), x, base + 14); }
    for (const m of marks) {
      const x = X(m.a.started), b = m.a.built > m.a.started ? X(m.a.built) : x, on_ = state.sel?.type === 'paste' && state.sel.i === m.a.i;
      c.fillStyle = css(m.color, .28); c.fillRect(x, base - 5, Math.max(0, b - x), 4);
      c.fillStyle = on_ ? '#fff' : css(m.color, m.here ? .95 : .5); c.fillRect(x - (on_ ? 1.5 : 1), base - m.h, on_ ? 3 : 2, m.h);
    }
    c.fillStyle = '#39424a'; c.fillRect(0, base, W, 1);
  }

  // ---- the charts ----
  const SETS = [
    ['Science', n => /science-pack$/.test(n)], ['Metal', n => ['iron-plate', 'copper-plate', 'steel-plate', 'stone-brick'].includes(n)],
    ['Parts', n => ['iron-gear-wheel', 'electronic-circuit', 'advanced-circuit', 'processing-unit', 'engine-unit', 'plastic-bar', 'battery'].includes(n)], ['Ore', n => /-ore$|^coal$|^stone$/.test(n)],
  ].map(([l, f]) => [l, Object.keys(play.made).filter(f)]).filter(x => x[1].length > 1);
  const most = Object.keys(play.made).sort((a, b) => play.made[b][run.n - 1] - play.made[a][run.n - 1]).slice(0, 5);
  if (!SETS.length || !SETS[0][0].startsWith('Science')) SETS.unshift(['Most made', most]);
  let pick = SETS[0][0];
  const chosenItem = () => { const n = ['item', 'recipe'].includes(state.sel?.type) ? state.sel.name : null; return n && (play.made[n] || play.used[n]) ? n : null; };

  function line(c, H, v, top, color, w = 2) { c.beginPath(); for (let i = 0; i < v.length; i++) { const x = X(run.T[i]), y = H - 1 - v[i] / top * (H - 14); i ? c.lineTo(x, y) : c.moveTo(x, y); } c.strokeStyle = color; c.lineWidth = w; c.lineJoin = 'round'; c.stroke(); }
  function grid(c, H, label) { c.fillStyle = '#2a3137'; for (const t of ticksOf()) c.fillRect(Math.round(X(t)), 0, 1, H); c.fillRect(0, H - 1, W, 1); if (label) { c.fillStyle = '#8b969e'; c.textAlign = 'left'; c.fillText(label, 5, 11); } }
  const nice = v => { if (!(v > 0)) return 1; const p = 10 ** Math.floor(Math.log10(v)); return [1, 1.5, 2, 3, 4, 5, 6, 8, 10].find(m => m * p >= v) * p; };
  const key = (color, label, value, pic) => h('div.ck', pic || h('i.chip', { style: { background: color } }), h('span', label), h('em', value));

  const ROWS = {
    made: { has: () => most.length > 0, title: 'Made a minute', H: 96,
      names() { const one = chosenItem(); return one ? [one] : (SETS.find(s => s[0] === pick) || SETS[0])[1].slice(0, 7); },
      draw(c, H) { const one = chosenItem(), N = this.names(), S = N.map(n => run.perMinute('made', n)).filter(Boolean), U = one ? run.perMinute('used', one) : null, top = nice(Math.max(...[...S, U || [0]].map(v => Math.max(...v)))); grid(c, H, `${num(top)} a minute`); if (U) line(c, H, U, top, '#8b969e', 1.5); N.forEach(n => { const v = run.perMinute('made', n); if (v) line(c, H, v, top, css(itemColor(n))); }); },
      side(i) { const one = chosenItem(), v = (k, n) => { const q = run.perMinute(k, n); return q ? num(q[i]) : '0'; }; return [one ? null : h('div.sets', SETS.map(([l]) => h('button', { class: l === pick ? 'on' : '', onclick: () => { pick = l; build(); } }, l))), one ? [key(css(itemColor(one)), 'made', v('made', one), icon(one, 16)), key('#8b969e', 'used', v('used', one))] : h('div.cks', this.names().map(n => h('button.ck', { title: pretty(n), onclick: () => set({ sel: { type: 'item', name: n } }) }, icon(n, 16), h('i.chip', { style: { background: css(itemColor(n)) } }), h('em', v('made', n)))))]; } },
    machines: { has: () => run.capital.length > 2, title: 'What the machines do', H: 92,
      kinds() { if (this.k) return this.k; const n = new Map(); for (const c of run.capital) for (const w in c.by_status) n.set(w, (n.get(w) || 0) + c.by_status[w]); const l = [...n].filter(x => x[0] !== 'working').sort((a, b) => b[1] - a[1]).map(x => x[0]); return this.k = ['working', ...l.slice(0, 6)]; },
      draw(c, H) { const C = run.capital, K = this.kinds(), all = C.map(q => Object.values(q.by_status).reduce((a, b) => a + b, 0)), top = nice(Math.max(...all)); grid(c, H, `${num(top)} machines`); let low = C.map(() => 0); const y = v => H - 1 - v / top * (H - 14); for (const k of [...K, null]) { const up = C.map((q, i) => k === null ? all[i] : low[i] + (q.by_status[k] || 0)); c.beginPath(); C.forEach((q, i) => i ? c.lineTo(X(q.tick), y(up[i])) : c.moveTo(X(q.tick), y(up[i]))); for (let i = C.length - 1; i >= 0; i--) c.lineTo(X(C[i].tick), y(low[i])); c.closePath(); c.fillStyle = k === null ? '#59636b' : statusOf(k)[1]; c.globalAlpha = .85; c.fill(); c.globalAlpha = 1; low = up; } },
      side(i, t) { const C = run.capital; let q = C[0]; for (const c of C) if (c.tick <= t) q = c; return this.kinds().filter(k => q.by_status[k]).map(k => key(statusOf(k)[1], statusOf(k)[0], num(q.by_status[k]))); } },
    ghosts: { has: () => Object.keys(play.ghosts).length > 0, title: 'Ghosts waiting', H: 58,
      sum() { return this.v || (this.v = run.T.map((_, i) => { let s = 0; for (const k in play.ghosts) s += play.ghosts[k][i] || 0; return s; })); },
      draw(c, H) { const v = this.sum(), top = nice(Math.max(...v)); grid(c, H, `${num(top)} pieces`); line(c, H, v, top, '#7aa7d8'); },
      side(i) { const top = Object.entries(play.ghosts).map(([k, v]) => [k, v[i] || 0]).filter(x => x[1]).sort((a, b) => b[1] - a[1]).slice(0, 3); return [key('#7aa7d8', 'ordered, not built', num(this.sum()[i])), top.length ? h('div.cks', top.map(([k, n]) => h('span.ck', { title: pretty(k) }, icon(k, 16), h('em', num(n))))) : null]; } },
    robots: { has: () => (play.robots || []).some(Boolean), title: 'Robots busy', H: 58,
      draw(c, H) { const B = play.robots.map(r => r?.[0] || 0), L = (play.logistic || []).map(r => r?.[0] || 0), top = nice(Math.max(...B, ...L)); grid(c, H, `${num(top)} robots`); if (L.some(Boolean)) line(c, H, L, top, '#d28e05', 1.5); line(c, H, B, top, '#338ced'); },
      side(i) { const a = play.robots[i], b = play.logistic?.[i]; return [a ? key('#338ced', 'building', `${num(a[0])} of ${num(a[0] + a[1])}`) : null, b ? key('#d28e05', 'carrying', `${num(b[0])} of ${num(b[0] + b[1])}`) : null]; } },
    power: { has: () => !!run.watts && Math.max(...run.watts) > 0, title: 'Power used', H: 58,
      draw(c, H) { const v = run.watts, top = nice(Math.max(...v)); grid(c, H, watts(top)); run.met.forEach((m, i) => { if (m < .995 && i) { c.fillStyle = `rgba(234,74,74,${.25 + .5 * (1 - m)})`; c.fillRect(X(run.T[i - 1]), 0, Math.max(1.5, X(run.T[i]) - X(run.T[i - 1])), H - 1); } }); line(c, H, v, top, '#e9cf4f'); },
      side(i) { const m = run.met[i]; return [key('#e9cf4f', 'drawn', watts(run.watts[i])), m !== undefined ? key(m < .995 ? css(BAD) : '#59636b', 'worst grid gets', pct(m)) : null]; } },
    trouble: { has: () => Object.keys(TROUBLE).some(k => play.alerts?.[k]?.some(Boolean)), title: 'Trouble',
      list() { return this.l || (this.l = Object.keys(TROUBLE).filter(k => play.alerts[k]?.some(Boolean))); }, get H() { return 6 + 13 * this.list().length; },
      draw(c, H) { this.list().forEach((k, j) => { const v = play.alerts[k], top = Math.max(...v), y = 4 + j * 13; c.fillStyle = '#20262b'; c.fillRect(0, y, W, 10); for (let i = 0; i < v.length; i++) if (v[i]) { const x = X(run.T[i]); c.fillStyle = `rgba(240,98,84,${.3 + .7 * Math.sqrt(v[i] / top)})`; c.fillRect(x, y, Math.max(1.2, X(run.T[i + 1] ?? end) - x + .3), 10); } }); },
      side(i) { return h('div.tight', this.list().map(k => h('div.tl', h('span', TROUBLE[k]), h('em', play.alerts[k][i] ? num(play.alerts[k][i]) : '')))); } },
    losses: { has: () => play.alerts?.lost?.[run.n - 1] > 0, title: 'Losses a minute', H: 52,
      v() { return this.q || (this.q = play.alerts.lost.map((_, i) => run.slope(play.alerts.lost, i) * 3600)); },
      draw(c, H) { const v = this.v(), top = nice(Math.max(...v)); grid(c, H, `${num(top)} pieces`); line(c, H, v, top, '#e2555c'); },
      side(i) { return [key('#e2555c', 'lost to attack', rate(this.v()[i])), key('#59636b', 'enemies killed so far', num(play.alerts.kills?.[i] || 0))]; } },
    research: { has: () => (play.research || []).some(r => r?.[0]), title: 'Research', H: 24,
      runs() { if (this.r) return this.r; const out = []; play.research.forEach((r, i) => { const n = r?.[0] || ''; if (!out.length || out[out.length - 1].n !== n) { if (out.length) out[out.length - 1].b = run.T[i]; out.push({ n, a: run.T[i], b: end }); } }); return this.r = out.filter(x => x.n); },
      draw(c, H) { this.runs().forEach((r, j) => { const x = X(r.a), w = X(r.b) - x; c.fillStyle = j % 2 ? '#3b3350' : '#4a4066'; c.fillRect(x, 3, Math.max(1, w - 1), 18); if (w > 34) { c.fillStyle = '#e6dff5'; c.textAlign = 'left'; c.save(); c.beginPath(); c.rect(x, 0, w - 4, H); c.clip(); c.fillText(pretty(r.n), x + 4, 16); c.restore(); } }); },
      side(i) { const r = play.research[i]; return r?.[0] ? h('div.tl', h('span', pretty(r[0])), h('em', pct(r[1]))) : h('div.tl', h('span', 'nothing')); } },
  };

  function build() {
    charts.hidden = !state.charts; chartB.classList.toggle('on', state.charts);
    if (!state.charts) { rows = []; clear(charts); return; }
    const top = charts.scrollTop;
    rows = Object.values(ROWS).filter(r => r.has()).map(r => { const cv = h('canvas'), side = h('div.cvals'); return { r, cv, side, el: h('div.chart', h('div.side', h('h5', r.title), side), h('div.track', cv), h('div.ends')) }; });
    clear(charts, rows.map(r => r.el)); measure(); rows.forEach(q => q.r.draw(paper(q.cv, q.r.H), q.r.H)); values(); charts.scrollTop = top;
  }
  function values() { const t = hoverX !== null ? hoverX / W * end : clock(), i = run.at(t); for (const q of rows) clear(q.side, q.r.side(i, t)); }

  // ---- the clock ----
  function measure() { W = Math.max(100, el.clientWidth - SIDE - END); }
  function labels() {
    const t = clock(), i = run.at(t); when.textContent = time(t); playB.textContent = playing ? '❚❚' : '▶'; speedB.textContent = long + ' s'; sinceB.classList.toggle('on', state.since !== null);
    let last = null; for (const a of pastes) if (a.started <= t) last = a;
    const res = play.research?.[i]?.[0];
    if (state.since !== null) { const s = app.s, a = state.since, b = t; let add = 0, gone = 0; for (let r = 0; r < s.all; r++) { if (s.tick[r] > a && s.tick[r] <= b) add++; if (s.until[r] > a && s.until[r] <= b) gone++; } clear(state_, h('b', num(add)), ` new since ${time(a)}`); state_.title = `${plural(add, 'piece')} pasted and ${gone.toLocaleString('en')} replaced between ${time(a)} and ${time(b)}`; }
    else { clear(state_, state.t === null ? 'the end' : last ? [t < (last.built || 0) ? 'building ' : 'pasted ', h('b', pretty(last.by ?? last.name))] : 'nothing pasted yet', res ? h('span.quiet', ' · ' + pretty(res)) : null); state_.title = last ? last.words : ''; }
  }
  function place() {
    const x = X(clock()); knob.style.transform = `translateX(${x}px)`;
    const a = state.since; then.hidden = band.hidden = a === null; if (a !== null) { const q = X(a); then.style.transform = `translateX(${q}px)`; band.style.transform = `translateX(${Math.min(q, x)}px)`; band.style.width = Math.abs(x - q) + 'px'; }
  }
  const moved = onFrame(() => { place(); labels(); if (rows.length && hoverX === null) values(); });
  function setClock(t) { set({ t: t >= end - end / W / 2 ? null : Math.max(0, Math.round(t)) }); }
  function compare() { if (state.since !== null) { set({ since: null }); return; } const t = clock(); let from = t - end * .12;
    // Far enough back that something is new: at least one piece in fifty of what stands.
    const born = Array.from(app.s.tick).filter(x => x <= t).sort((a, b) => b - a), k = Math.max(1, Math.ceil(born.length / 50)); if (born.length && born[Math.min(k, born.length) - 1] <= from) from = born[Math.min(k, born.length) - 1] - 60;
    set({ since: Math.round(Math.max(0, from)) }); }
  function step(d) { stop(); const t = clock(); const n = d > 0 ? stops.find(x => x > t) : [...stops].reverse().find(x => x < t); set({ t: n ?? (d > 0 ? null : 0) }); }

  // ---- playing: the page only draws on its own while this runs ----
  function stop() { if (!playing) return; cancelAnimationFrame(playing); playing = 0; labels(); }
  function toggle() {
    if (playing) { stop(); return; }
    let t = state.t === null ? 0 : state.t, was = performance.now();
    const go = now => { t += Math.min(80, now - was) / 1000 * end / long; was = now; if (t >= end) { playing = 0; set({ t: null }); labels(); return; } set({ t: Math.round(t) }); t = Math.max(t, state.t); playing = requestAnimationFrame(go); };
    playing = requestAnimationFrame(go); labels();
  }
  on('playpause', toggle); on('step', step); on('halt', stop);

  // ---- dragging ----
  const xOf = e => clamp(e.clientX - el.getBoundingClientRect().left - SIDE, 0, W);
  let drag = null;
  const nearMark = x => { let best = null, d = 5; for (const m of marks) { const q = Math.abs(X(m.a.started) - x); if (q < d || (q === d && best && m.h > best.h)) { d = q; best = m; } } return best; };
  el.addEventListener('pointerdown', e => {
    if (e.button !== 0 || !e.target.closest('.track, .knob, .band')) return; stop(); const x = xOf(e);
    const what = e.target === then ? 'since' : e.target === band ? 'both' : 'clock'; drag = { what, x, gap: clock() - (state.since ?? 0), t0: clock(), far: false }; try { el.setPointerCapture(e.pointerId); } catch { /* synthetic */ }
    if (what === 'clock') setClock(x / W * end); e.preventDefault();
  });
  el.addEventListener('pointermove', e => {
    const x = xOf(e);
    if (drag) {
      if (Math.abs(x - drag.x) > 3) drag.far = true; if (!drag.far) return;
      if (drag.what === 'clock') setClock(x / W * end); else if (drag.what === 'since') set({ since: Math.round(clamp(x / W * end, 0, clock())) });
      else { const t = clamp(drag.t0 + (x - drag.x) / W * end, drag.gap, end); set({ since: Math.round(t - drag.gap) }); setClock(t); }
      hoverX = null; cross.hidden = true; flag.hidden = true; return;
    }
    if (!e.target.closest('.track, .knob, .band')) { leave(); return; }
    hoverX = x; cross.hidden = false; cross.style.transform = `translateX(${x}px)`; if (rows.length) values();
    const m = e.target.closest('.strip .track, .knob, .band') ? nearMark(x) : null;
    clear(flag, h('b', time(x / W * end)), m ? h('div', h('i.chip', { style: { background: css(m.color) } }), ` ${pretty(m.a.by ?? m.a.name)}: ${plural(m.a.pasted, 'piece')}`, m.a.built > m.a.started ? `, up in ${time(m.a.built - m.a.started)}` : '') : null);
    flag.hidden = false; const w = flag.offsetWidth; flag.style.transform = `translate(${clamp(SIDE + x - w / 2, 4, el.clientWidth - w - 4)}px, ${-flag.offsetHeight - 6}px)`;
  });
  const leave = () => { if (hoverX === null) return; hoverX = null; cross.hidden = true; flag.hidden = true; if (rows.length) values(); };
  el.addEventListener('pointerleave', () => { if (!drag) leave(); });
  const up = e => { if (!drag) return; const d = drag; drag = null; if (!d.far && d.what === 'clock' && e.type === 'pointerup') { const m = nearMark(d.x); if (m) { set({ t: m.a.started, sel: { type: 'paste', i: m.a.i } }); if (app.picked?.box) app.view.show(app.picked.box); } } };
  el.addEventListener('pointerup', up); el.addEventListener('pointercancel', up);

  function all() { measure(); look(); drawStrip(); build(); place(); labels(); }
  let wide = 0; new ResizeObserver(() => { if (el.clientWidth !== wide) { wide = el.clientWidth; all(); } }).observe(el);
  on('surface', all); on('t since', moved); on('charts', () => app.reframe(() => { build(); app.insets(); })); let had = null; on('sel', () => { drawStrip(); const n = chosenItem(); if (n !== had) { had = n; if (state.charts) build(); } });
  cross.hidden = flag.hidden = true; all();

  /** A small curve of an item over the run, for the inspector. */
  app.curve = name => {
    const a = run.perMinute('made', name), b = run.perMinute('used', name); if (!a && !b) return null;
    const w = 294, H = 54, top = nice(Math.max(...(a || [0]), ...(b || [0]))), path = v => v.map((q, i) => `${i ? 'L' : 'M'}${(run.T[i] / end * w).toFixed(1)},${(H - 1 - q / top * (H - 4)).toFixed(1)}`).join(''), i = run.at(state.t), NS = 'http://www.w3.org/2000/svg', svg = document.createElementNS(NS, 'svg');
    svg.setAttribute('viewBox', `0 0 ${w} ${H}`); svg.setAttribute('class', 'curve'); const p = (d, c, k) => { const q = document.createElementNS(NS, 'path'); q.setAttribute('d', d); q.setAttribute('stroke', c); q.setAttribute('stroke-width', k); q.setAttribute('fill', 'none'); svg.append(q); };
    p(`M0,${H - .5}H${w}`, '#39424a', 1); if (b) p(path(b), '#8b969e', 1.25); if (a) p(path(a), css(mix(itemColor(name), [255, 255, 255], .1)), 2); const x = clock() / end * w; p(`M${x},0V${H}`, '#ffffff', 1);
    svg.addEventListener('click', e => { const r = svg.getBoundingClientRect(); setClock((e.clientX - r.left) / r.width * end); });
    return h('div.part', h('h4', 'Over the run', h('em', `a minute, up to ${num(top)}`)), svg, a ? h('div.kv', h('span', h('i.chip', { style: { background: css(itemColor(name)) } }), ' made'), h('span', num(a[i]))) : null, b ? h('div.kv', h('span', h('i.chip', { style: { background: '#8b969e' } }), ' used'), h('span', num(b[i]))) : null);
  };
}

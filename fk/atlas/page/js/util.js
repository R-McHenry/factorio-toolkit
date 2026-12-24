// Small helpers shared by every part of the page.

/** Build an element: h('div.row', {onclick}, child, 'text', [more]). */
export function h(spec, props, ...kids) {
  const [tag, ...cls] = spec.split('.');
  const el = document.createElement(tag || 'div');
  if (cls.length) el.className = cls.join(' ');
  if (props && (props.nodeType || typeof props !== 'object' || Array.isArray(props))) { kids.unshift(props); props = null; }
  for (const k in props || {}) {
    const v = props[k];
    if (v === undefined || v === null || v === false) continue;
    if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else if (k === 'style' && typeof v === 'object') { for (const s in v) s.startsWith('--') ? el.style.setProperty(s, v[s]) : (el.style[s] = v[s]); }
    else if (k === 'class') el.className += ' ' + v;
    else if (k in el && k !== 'list') el[k] = v;
    else el.setAttribute(k, v === true ? '' : v);
  }
  add(el, kids);
  return el;
}
function add(el, kids) {
  for (const k of kids) {
    if (k === null || k === undefined || k === false) continue;
    if (Array.isArray(k)) add(el, k);
    else el.append(k.nodeType ? k : document.createTextNode(String(k)));
  }
}
export const clear = (el, ...kids) => { el.textContent = ''; add(el, kids); return el; };

export const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
export const lerp = (a, b, t) => a + (b - a) * t;
export const sum = a => { let s = 0; for (const v of a) s += v || 0; return s; };

/** electronic-circuit -> electronic circuit */
export const pretty = n => String(n ?? '').replace(/-/g, ' ');

/** A rate in items a second: 0.0225 -> 0.022, 4.42 -> 4.4, 40.5 -> 40.5 */
export function rate(v) {
  if (v === null || v === undefined || Number.isNaN(v)) return '–';
  const a = Math.abs(v);
  if (a === 0) return '0';
  if (a >= 100) return v.toFixed(0);
  if (a >= 10) return trim(v.toFixed(1));
  if (a >= 1) return trim(v.toFixed(2));
  return trim(v.toPrecision(2));
}
const trim = s => s.includes('.') && !s.includes('e') ? s.replace(/\.?0+$/, '') : s;

export function num(v) {
  if (v === null || v === undefined) return '–';
  const a = Math.abs(v);
  if (a >= 1e9) return trim((v / 1e9).toFixed(1)) + 'G';
  if (a >= 1e7) return trim((v / 1e6).toFixed(0)) + 'M';
  if (a >= 1e6) return trim((v / 1e6).toFixed(1)) + 'M';
  if (a >= 1e4) return trim((v / 1e3).toFixed(0)) + 'k';
  return Math.round(v).toLocaleString('en');
}
export function watts(v) {
  const a = Math.abs(v);
  if (a >= 1e9) return trim((v / 1e9).toFixed(a >= 1e10 ? 0 : 1)) + ' GW';
  if (a >= 1e6) return trim((v / 1e6).toFixed(a >= 1e7 ? 0 : 1)) + ' MW';
  return Math.round(v / 1e3) + ' kW';
}
/** Ticks as a time of the run: 14 h 05 m, or 6 m 40 s in a short one. */
export function time(t) {
  if (t === null || t === undefined || t < 0) return '–';
  const s = Math.round(t / 60), m = Math.floor(s / 60), hr = Math.floor(m / 60);
  if (hr) return `${hr} h ${String(m % 60).padStart(2, '0')} m`;
  if (m) return `${m} m ${String(s % 60).padStart(2, '0')} s`;
  return `${s} s`;
}
export const pct = v => v === null || v === undefined ? '–' : (v > 0 && v < 0.01 ? '<1%' : Math.round(v * 100) + '%');
export const plural = (n, w, many) => `${n.toLocaleString('en')} ${n === 1 ? w : (many || w + 's')}`;

// ---- colours -------------------------------------------------------------
export function rgb(hex) {
  const n = parseInt(hex.slice(1), 16);
  return [n >> 16, (n >> 8) & 255, n & 255];
}
export const hex = c => '#' + c.map(v => clamp(Math.round(v), 0, 255).toString(16).padStart(2, '0')).join('');
export const mix = (a, b, t) => [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)];
export const css = (c, a = 1) => `rgba(${c[0] | 0},${c[1] | 0},${c[2] | 0},${a})`;
export function hsl(H, S, L) {
  const f = n => { const k = (n + H / 30) % 12, a = S * Math.min(L, 1 - L); return 255 * (L - a * Math.max(-1, Math.min(k - 3, 9 - k, 1))); };
  return [f(0), f(8), f(4)];
}
export function toHsl([r, g, b]) {
  r /= 255; g /= 255; b /= 255;
  const M = Math.max(r, g, b), m = Math.min(r, g, b), L = (M + m) / 2, d = M - m;
  if (!d) return [0, 0, L];
  const S = d / (1 - Math.abs(2 * L - 1));
  const H = M === r ? ((g - b) / d + 6) % 6 : M === g ? (b - r) / d + 2 : (r - g) / d + 4;
  return [H * 60, S, L];
}
export function hash(s) { let x = 2166136261; for (let i = 0; i < s.length; i++) { x ^= s.charCodeAt(i); x = Math.imul(x, 16777619); } return x >>> 0; }

/** Call fn at most once a frame. */
export function onFrame(fn) { let q = 0; return (...a) => { if (!q) q = requestAnimationFrame(() => { q = 0; fn(...a); }); }; }
export function debounce(fn, ms) { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; }

export function count(iter) { const m = new Map(); for (const k of iter) m.set(k, (m.get(k) || 0) + 1); return m; }
export const byCount = m => [...m].sort((a, b) => b[1] - a[1]);

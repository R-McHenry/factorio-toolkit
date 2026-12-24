// The game's icons: a texture array for the map, and small pictures for the panels.
// They come from icons/NAME.png beside the page, or from the server's /icons/ when ?bundle= names a folder of it. Without them the map writes short codes instead.
import { h } from './util.js';
import { learnItemColor, itemColor } from './palette.js';
import { css } from './util.js';

/** Names whose picture has another name in the game's folder. */
const ALIAS = { 'heat-exchanger': 'heat-boiler', 'stone-wall': 'wall', barrel: 'empty-barrel' };
const HOME = new URL(new URLSearchParams(location.search).has('bundle') ? '/icons/' : 'icons/', location.href);
export const iconUrl = name => new URL(`${ALIAS[name] || name}.png`, HOME).href;
const failed = new Set();

/** A panel's icon. The first square of the file is the icon; the smaller copies beside it are cut off by CSS. */
export function icon(name, size = 18, title) {
  const w = h('span.ic', { style: { width: size + 'px', height: size + 'px' }, title: title === undefined ? name.replace(/-/g, ' ') : title });
  const code = () => { w.classList.add('code'); w.textContent = codeOf(name); w.style.color = css(itemColor(name)); };
  if (!name) return w;
  if (failed.has(name)) { code(); return w; }
  w.append(h('img', { src: iconUrl(name), alt: '', loading: 'lazy', draggable: false, onerror: () => { failed.add(name); w.textContent = ''; code(); } }));
  return w;
}
export const codeOf = n => { const p = String(n).split(/[-_ ]/).filter(Boolean); return (p.length > 1 ? p.map(x => x[0]).join('') : (p[0] || '').slice(0, 3)).slice(0, 3).toUpperCase(); };

export class IconAtlas {
  constructor(gl, redraw, alt) {
    this.gl = gl; this.redraw = redraw; this.alt = alt || (() => null);
    this.ids = new Map(); this.max = Math.min(512, gl.getParameter(gl.MAX_ARRAY_TEXTURE_LAYERS));
    this.tex = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D_ARRAY, this.tex);
    gl.texStorage3D(gl.TEXTURE_2D_ARRAY, 6, gl.RGBA8, 64, 64, this.max);
    gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
    gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    this.cv = new OffscreenCanvas(64, 64); this.cx = this.cv.getContext('2d', { willReadFrequently: true });
    this.next = 1; this.queue = []; this.busy = 0; this.stale = false; this.onLearn = null;
  }
  /** The layer of an icon, asked for the first time it is needed. 0 means none. */
  id(name) {
    if (!name) return 0;
    let i = this.ids.get(name);
    if (i !== undefined) return i;
    if (this.next >= this.max) return 0;
    i = this.next++; this.ids.set(name, i);
    this.queue.push([name, i]); this.pump();
    return i;
  }
  pump() {
    while (this.busy < 12 && this.queue.length) {
      const [name, i] = this.queue.shift(); this.busy++;
      this.fetch(name).catch(() => { const a = this.alt(name); return a && a !== name ? this.fetch(a) : null; }).catch(() => null).then(img => {
        this.put(name, i, img); this.busy--; this.pump();
      });
    }
  }
  fetch(name) { return new Promise((ok, no) => { const im = new Image(); im.onload = () => ok(im); im.onerror = no; im.src = iconUrl(name); }); }
  put(name, i, img) {
    const { cx, gl } = this;
    cx.clearRect(0, 0, 64, 64);
    if (img) {
      const s = Math.min(img.naturalHeight, img.naturalWidth);
      cx.drawImage(img, 0, 0, s, s, 0, 0, 64, 64);
      const d = cx.getImageData(0, 0, 64, 64).data; let r = 0, g = 0, b = 0, w = 0;
      for (let k = 0; k < d.length; k += 16) { const M = Math.max(d[k], d[k + 1], d[k + 2]), m = Math.min(d[k], d[k + 1], d[k + 2]), q = d[k + 3] / 255 * (0.08 + (M - m) / 255) * (M / 255); r += d[k] * q; g += d[k + 1] * q; b += d[k + 2] * q; w += q; }
      if (w > 0 && learnItemColor(name, [r / w, g / w, b / w])) this.onLearn?.();
    } else {
      cx.fillStyle = css(itemColor(name)); cx.font = '600 26px Bahnschrift, "Segoe UI", sans-serif'; cx.textAlign = 'center'; cx.textBaseline = 'middle';
      cx.fillText(codeOf(name), 32, 34);
    }
    gl.bindTexture(gl.TEXTURE_2D_ARRAY, this.tex);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
    gl.texSubImage3D(gl.TEXTURE_2D_ARRAY, 0, 0, 0, i, 64, 64, 1, gl.RGBA, gl.UNSIGNED_BYTE, this.cv);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
    if (!this.stale) { this.stale = true; setTimeout(() => { this.stale = false; gl.bindTexture(gl.TEXTURE_2D_ARRAY, this.tex); gl.generateMipmap(gl.TEXTURE_2D_ARRAY); this.redraw(); }, 60); }
  }
}

// The map on the screen: pointer, zoom, frames drawn only when something changed, and the words and marks over them.
import { state, set, emit, on, save } from './state.js';
import { clamp, onFrame } from './util.js';
import { GLMap } from './gl.js';
import { drawOverlay } from './overlay.js';
import { AREAS } from './places.js';

const MAXZ = 96;

export class MapView {
  constructor(app, box) {
    this.app = app; this.box = box;
    this.gl = document.createElement('canvas'); this.over = document.createElement('canvas');
    this.gl.className = 'map-gl'; this.over.className = 'map-over'; box.append(this.gl, this.over);
    this.cx = this.over.getContext('2d');
    this.dirty = onFrame(() => this.frame());
    this.map = new GLMap(this.gl, () => this.dirty(), n => app.altIcon(n));
    this.cap = 1.5; this.stats = { frames: 0, cpu: 0 };
    this.inset = { l: 0, r: 0, t: 0, b: 0 };
    this.mouse = null; this.hoverPlace = -1;
    new ResizeObserver(() => this.resize()).observe(box); addEventListener('resize', () => this.resize());
    this.resize(); this.listen();
    on('view layers t since only sel peek hover mode area', () => this.dirty());
  }
  resize() {
    this.w = this.box.clientWidth; this.h = this.box.clientHeight; const r = this.ratio = Math.min(this.cap, window.devicePixelRatio || 1);
    this.map.resize(this.w, this.h, r); this.over.width = this.gl.width; this.over.height = this.gl.height; this.dirty();
  }

  // ---- places on the screen ----
  get view() { return state.view; }
  sx(x) { return this.w / 2 + (x - state.view.x) * state.view.z; }
  sy(y) { return this.h / 2 + (y - state.view.y) * state.view.z; }
  wx(px) { return state.view.x + (px - this.w / 2) / state.view.z; }
  wy(py) { return state.view.y + (py - this.h / 2) / state.view.z; }
  /** The part of the map no panel covers, in cells. */
  seen() { const i = this.inset; return [this.wx(i.l), this.wy(i.t), this.wx(this.w - i.r), this.wy(this.h - i.b)]; }

  /** Move so that a box of cells fills the open part of the screen. */
  fit(b, o = {}) {
    if (!b) return;
    const i = this.inset, W = Math.max(120, this.w - i.l - i.r), H = Math.max(120, this.h - i.t - i.b), pad = o.pad ?? .88;
    const z = clamp(Math.min(W * pad / (b[2] - b[0] + 1), H * pad / (b[3] - b[1] + 1)), .3, o.max ?? 46);
    const x = (b[0] + b[2] + 1) / 2 - (i.l - i.r) / 2 / z, y = (b[1] + b[3] + 1) / 2 - (i.t - i.b) / 2 / z;
    this.go({ x, y, z }, o.now); this.whole = b === this.app.s?.bounds;
  }
  /** Is this a view of the whole factory? One that is stays so when the window changes, and its address names no place. */
  get whole() { return state.whole; }
  set whole(v) { state.whole = v; }
  look() { const b = this.app.s?.bounds, v = this.seen(); this.whole = !!b && v[0] <= b[0] && v[1] <= b[1] && v[2] >= b[2] && v[3] >= b[3] && Math.max((b[2] - b[0] + 1) / (v[2] - v[0]), (b[3] - b[1] + 1) / (v[3] - v[1])) > .6; }
  /** Bring a box into sight, moving only when it is out of sight or too small to see. */
  show(b) {
    if (!b) return; const v = this.seen(), w = Math.max(b[2] - b[0] + 1, b[3] - b[1] + 1);
    const inside = b[0] >= v[0] && b[1] >= v[1] && b[2] + 1 <= v[2] && b[3] + 1 <= v[3];
    if (!inside || w * state.view.z < 14) this.fit(b, { pad: w < 12 ? .3 : .7, max: 30 });
  }
  go(to, now) {
    const a = { ...state.view }, t0 = performance.now(), ms = now ? 0 : 320; cancelAnimationFrame(this.anim); this.whole = false;
    if (!ms || !a.z) { state.view = to; emit('view'); save(); return; }
    const step = () => {
      const k = clamp((performance.now() - t0) / ms, 0, 1), e = 1 - (1 - k) ** 3, z = a.z * (to.z / a.z) ** e, f = Math.abs(to.z - a.z) < 1e-6 ? e : (1 / a.z - 1 / z) / (1 / a.z - 1 / to.z);
      state.view = { x: a.x + (to.x - a.x) * f, y: a.y + (to.y - a.y) * f, z }; emit('view');
      if (k < 1) this.anim = requestAnimationFrame(step); else save();
    };
    step();
  }
  zoomAt(px, py, f) {
    this.whole = false;
    const v = state.view, z = clamp(v.z * f, .3, MAXZ), x = this.wx(px), y = this.wy(py);
    state.view = { z, x: x - (px - this.w / 2) / z, y: y - (py - this.h / 2) / z }; emit('view'); save();
  }

  listen() {
    const el = this.over; let down = null, moved = false;
    const at = e => { const r = el.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
    el.addEventListener('pointerdown', e => { if (e.button === 2) return; down = { p: at(e), v: { ...state.view }, id: e.pointerId }; moved = false; cancelAnimationFrame(this.anim); try { el.setPointerCapture(e.pointerId); } catch { /* a synthetic pointer has nothing to capture */ } });
    el.addEventListener('pointermove', e => {
      const p = at(e); this.mouse = p;
      if (down) {
        const dx = p[0] - down.p[0], dy = p[1] - down.p[1];
        if (!moved && Math.hypot(dx, dy) < 4) return;
        if (!moved) { moved = true; this.whole = false; el.classList.add('drag'); set({ hover: null }); this.app.tip(null); }
        state.view = { ...state.view, x: down.v.x - dx / state.view.z, y: down.v.y - dy / state.view.z }; emit('view'); return;
      }
      this.point(p);
    });
    const up = e => { if (!down) return; const p = at(e); down = null; el.classList.remove('drag'); if (moved) { save(); this.point(p); } else if (e.type === 'pointerup') this.click(p, e); };
    el.addEventListener('pointerup', up); el.addEventListener('pointercancel', up);
    el.addEventListener('pointerleave', () => { if (!down) { this.mouse = null; this.hoverPlace = -1; set({ hover: null }); this.app.tip(null); this.dirty(); } });
    el.addEventListener('wheel', e => { e.preventDefault(); const p = at(e), k = e.deltaMode ? 33 : 1; cancelAnimationFrame(this.anim); this.zoomAt(p[0], p[1], Math.exp(-clamp(e.deltaY * k, -240, 240) * (e.ctrlKey ? .01 : .0017))); this.point(p); }, { passive: false });
    el.addEventListener('dblclick', e => { const p = at(e), sel = this.target(p); if (sel) { set({ sel }); this.app.frame(sel); } });
    el.addEventListener('contextmenu', e => { e.preventDefault(); this.app.stepOut(this.target(at(e))); });
  }
  /** What is under a point: an entity near, a block far. */
  target(p) {
    const s = this.app.s; if (!s) return null;
    const x = Math.floor(this.wx(p[0])), y = Math.floor(this.wy(p[1])), z = state.view.z;
    const mark = this.app.markAt?.(p); if (mark) return mark;
    if (z >= 3.2) { let r = s.pick(x, y, state.t ?? Infinity); if (r >= 0) return { type: 'entity', row: r }; const left = this.app.leftAt(x, y); if (left) return left; if (z < 7) return this.placeAt(p); return null; }
    return this.placeAt(p);
  }
  placeAt(p) { const a = this.app; if (!a.shape) return null; const lab = (this.labels || []).find(l => p[0] >= l.x0 && p[0] <= l.x1 && p[1] >= l.y0 && p[1] <= l.y1); const i = lab ? lab.i : a.shape.at(this.wx(p[0]), this.wy(p[1])); const q = a.places[i]; return q && q.first <= (state.t ?? Infinity) ? q.sel : null; }
  point(p) {
    const sel = this.target(p); this.hoverPlace = sel && sel.type !== 'entity' ? this.app.places.findIndex(q => q.sel === sel) : -1;
    const h = state.hover; if (!(h && sel && h.type === sel.type && h.row === sel.row && h.id === sel.id && h.path === sel.path && h.i === sel.i && h.block === sel.block)) set({ hover: sel }); this.app.tip(sel, p);
  }
  click(p) { const sel = this.target(p); set({ sel: sel && sel.type === 'entity' && state.sel?.type === 'entity' && state.sel.row === sel.row ? null : sel }); }

  frame() {
    const a = this.app, s = a.s; if (!s || !this.w) return;
    const t0 = performance.now(), v = state.view, L = state.layers, z = v.z;
    const far = clamp((9 - z) / 5, 0, 1), region = L.labels ? far * (L.areas ? .15 : 1) : 0;
    this.map.draw({
      x: v.x, y: v.y, z, t: state.t, since: state.since, fresh: a.fresh, ground: L.ground ? 1 : 0, region, line: 1, pickRegion: this.hoverPlace,
      hover: state.hover?.type === 'entity' ? state.hover.row : -1, ghosts: L.ghosts,
      areas: L.areas ? AREAS.findIndex(x => x.id === state.area) : -1, areaColor: (AREAS.find(x => x.id === state.area) || AREAS[0]).color,
      dim: ['duty', 'asks', 'live', 'age'].includes(state.mode) ? .42 : .78,
      show: [z > 6 ? 'tunnels' : '', L.wires ? 'wires' : '', 'trace'].filter(Boolean),
    });
    drawOverlay(this, a);
    this.stats.frames++; this.stats.cpu = performance.now() - t0; this.stats.gpu = this.map.gpuMs;
    this.onframe?.();
  }

  /** Pan and zoom over the whole range as fast as the machine draws, waiting for the graphics card each time. */
  async bench(seconds = 3) {
    const v = { ...state.view }, b = this.app.s.bounds, gl = this.map.gl, px = new Uint8Array(4), cpu = [], all = [], gpu = [], end = performance.now() + seconds * 1000; let i = 0, last = 0;
    const paced = []; 
    while (performance.now() < end) {
      const k = i++ / 90, z = Math.exp(1.9 + 1.6 * Math.sin(k)); state.view = { z, x: (b[0] + b[2]) / 2 + Math.sin(k * 1.7) * (b[2] - b[0]) * .25, y: (b[1] + b[3]) / 2 + Math.cos(k * 1.3) * (b[3] - b[1]) * .25 };
      const t = performance.now(); this.frame(); const c = performance.now(); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); const e = performance.now();
      cpu.push(c - t); all.push(e - t); if (this.map.gpuMs) gpu.push(this.map.gpuMs);
      const now = await new Promise(requestAnimationFrame); if (last) paced.push(now - last); last = now;
    }
    state.view = v; this.dirty();
    const mid = (a, q) => a.length ? +a.sort((x, y) => x - y)[Math.floor(a.length * q)].toFixed(2) : null;
    return { frames: i, entities: this.app.s.n, canvas: `${this.gl.width}x${this.gl.height}`, gpu: this.map.gpu, script_ms: [mid(cpu, .5), mid(cpu, .95)], whole_frame_ms: [mid(all, .5), mid(all, .95)], gpu_ms: [mid(gpu, .5), mid(gpu, .95)], between_frames_ms: [mid(paced, .5), mid(paced, .95)] };
  }
}

// The map's drawing in WebGL2. Every entity is one instanced square, and its shape is worked out in the fragment
// shader from the zoom, so moving and zooming change two numbers and send no data. Nothing here knows what the
// colours mean: modes.js fills them in.
import { IconAtlas } from './icons.js';
import { SHAPE } from './data.js';

const VS_COMMON = `#version 300 es
precision highp float; precision highp int;
uniform vec4 u_view;   // centre x, y in cells; half width, half height in cells
uniform float u_z;     // device pixels a cell
vec4 place(vec2 p){ return vec4((p.x-u_view.x)/u_view.z, (u_view.y-p.y)/u_view.w, 0., 1.); }
`;

const ENT_VS = VS_COMMON + `
layout(location=0) in vec2 a_corner;
layout(location=1) in vec4 a_box;
layout(location=2) in uvec4 a_meta;    // shape, direction, form, reach
layout(location=3) in vec3 a_time;     // pasted, built, replaced
layout(location=4) in vec4 a_colA;
layout(location=5) in vec4 a_colL;
layout(location=6) in vec4 a_colR;
layout(location=7) in uvec4 a_icon;    // main, left, right, spare
layout(location=8) in vec4 a_lit;      // lit, ghost, value, spare
uniform float u_t, u_since, u_fresh;
uniform int u_hover;
uniform bool u_ghosts;
out vec2 v_c; flat out vec2 v_h; flat out ivec4 v_meta; flat out vec4 v_colA; flat out vec4 v_colL; flat out vec4 v_colR; flat out uvec4 v_icon; flat out vec4 v_lit; flat out float v_thin; flat out float v_glow;
void main(){
  bool gone = a_time.z <= u_t;
  bool showGone = gone && u_since >= 0. && a_time.z > u_since && a_time.x <= u_since;
  bool ghost = a_lit.y > .5 || a_time.y > u_t;
  if (a_time.x > u_t || (gone && !showGone) || (ghost && !u_ghosts) || a_colA.a == 0.) { gl_Position = vec4(3.,3.,3.,1.); return; }
  vec2 h = .5*(a_box.zw - a_box.xy), c = .5*(a_box.xy + a_box.zw);
  int shape = int(a_meta.x), d = int(a_meta.y);
  vec2 H = max(h, vec2(.62/u_z));
  v_thin = (h.x/H.x)*(h.y/H.y);
  bool lane = shape == ${SHAPE.belt} || shape == ${SHAPE.under} || shape == ${SHAPE.splitter};
  if (!lane) H += .75/u_z;
  if (shape == ${SHAPE.hand} && u_z > 5.) { float R = float(a_meta.w) - .2; if (d == 4 || d == 12) H.x = max(H.x, R); else H.y = max(H.y, R); }
  v_c = a_corner*H; v_h = h;
  v_meta = ivec4(a_meta); v_colA = a_colA; v_colL = a_colL; v_colR = a_colR; v_icon = a_icon;
  float lit = a_lit.x;
  if (u_since >= 0.) lit = (a_time.x > u_since || showGone) ? 1. : 0.;
  v_lit = vec4(lit, ghost ? 1. : 0., a_lit.z*255., showGone ? 1. : 0.);
  v_glow = (u_fresh > 0. && a_time.x > 0.) ? clamp(1. - (u_t - a_time.x)/u_fresh, 0., 1.) : 0.;
  if (gl_InstanceID == u_hover) v_glow = max(v_glow, .55);
  gl_Position = place(c + v_c);
}`;

const ENT_FS = `#version 300 es
precision highp float; precision highp int; precision mediump sampler2DArray;
in vec2 v_c; flat in vec2 v_h; flat in ivec4 v_meta; flat in vec4 v_colA; flat in vec4 v_colL; flat in vec4 v_colR; flat in uvec4 v_icon; flat in vec4 v_lit; flat in float v_thin; flat in float v_glow;
uniform float u_z; uniform sampler2DArray u_icons; uniform float u_dim;
out vec4 o;
vec4 acc;
const vec3 DARK = vec3(.086,.098,.11), BED = vec3(.165,.182,.2), INK = vec3(.93,.95,.96);
void over(vec3 c, float a){ a = clamp(a,0.,1.); acc = vec4(c*a, a) + acc*(1.-a); }
float cov(float d){ return clamp(.5 - d*u_z, 0., 1.); }
float box(vec2 p, vec2 b){ vec2 d = abs(p)-b; return length(max(d,0.)) + min(max(d.x,d.y),0.); }
float rbox(vec2 p, vec2 b, float r){ return box(p, b-r) - r; }
float seg(vec2 p, vec2 a, vec2 b, float r){ vec2 q=p-a, e=b-a; return length(q-e*clamp(dot(q,e)/dot(e,e),0.,1.)) - r; }
/** into the frame of a direction: x to its right, y forward */
vec2 flow(vec2 p, int d){ return d==0 ? vec2(p.x,-p.y) : d==4 ? vec2(p.y,p.x) : d==8 ? vec2(-p.x,p.y) : d==12 ? vec2(-p.y,-p.x) : vec2(p.x,-p.y); }
void picture(uint layer, vec2 p, float half_, float a){
  if (layer == 0u || a <= 0.) return;
  vec2 uv = p/(2.*half_) + .5;
  if (uv.x<0.||uv.y<0.||uv.x>1.||uv.y>1.) return;
  float lod = max(0., log2(64./max(1., 2.*half_*u_z)) - .35);
  vec4 t = textureLod(u_icons, vec3(uv, float(layer)), lod);
  acc = t*a + acc*(1.-t.a*a);
}
/** the two lanes of a belt: s across (left is negative), u along, both in cells */
void lanes(float s, float u, float lane, float close, float clip){
  float gap = .21, wL = mix(.045,.165,v_colL.a), wR = mix(.045,.165,v_colR.a);
  over(v_colL.rgb, lane*clip*cov(abs(s+gap)-wL));
  over(v_colR.rgb, lane*clip*cov(abs(s-gap)-wR));
}
void items(vec2 p, vec2 f, float s, float u, int d, float close, float clip){
  if (close <= 0. || (v_icon.y == 0u && v_icon.z == 0u)) return;
  float side = s < 0. ? -1. : 1.;
  uint L = s < 0. ? v_icon.y : v_icon.z;
  if (L == 0u) return;
  float k = fract(u*2. + 1.) - .5;                 // two places a cell
  vec2 q = vec2(s - side*.21, k*.5);               // in the lane's frame, upright again below
  vec2 m = d==4 ? vec2(q.y,q.x) : d==8 ? vec2(-q.x,q.y) : d==12 ? vec2(-q.y,-q.x) : vec2(q.x,-q.y);
  picture(L, m, .19, close*clip);
}
void main(){
  acc = vec4(0.);
  int shape = v_meta.x, d = v_meta.y, form = v_meta.z;
  vec3 A = v_colA.rgb;
  float near = smoothstep(9., 17., u_z), lane = smoothstep(3.6, 6.5, u_z), close = smoothstep(26., 36., u_z);
  vec2 p = v_c;
  if (shape == ${SHAPE.belt}) {
    vec2 f = flow(p, d); float s = f.x, u = f.y;
    if (form == 1) { vec2 q = f - vec2(-.5,.5); s = length(q) - .5; u = atan(q.x, -q.y)/1.5708 - .5; }
    else if (form == 2) { vec2 q = f - vec2(.5,.5); s = .5 - length(q); u = atan(-q.x, -q.y)/1.5708 - .5; }
    float bed = lane > 0. ? mix(1., cov(abs(s)-.45), lane) : 1.;
    over(mix(A, BED, lane), bed);
    lanes(s, u, lane, close, 1.);
    float v = u + abs(s)*.9 - .2;
    over(mix(INK, A, .15), near*(1.-close*.6)*.5*cov(max(abs(v)-.055, abs(s)-.30)));
    items(p, f, s, u, d, close, 1.);
  } else if (shape == ${SHAPE.under}) {
    vec2 f = flow(p, d); float s = f.x, u = f.y, e = form == 1 ? u : -u;      // e grows into the ground
    over(mix(A, BED, lane), mix(1., cov(abs(s)-.45), lane)*(e > .1 ? mix(1.,.0,lane) : 1.));
    lanes(s, u, lane, close, cov(e-.1));
    items(p, f, s, u, d, close, cov(e-.05));
    float hood = max(abs(s)-.46, abs(e-.25)-.2);
    over(mix(A, DARK, .45), lane*cov(hood)); over(A, lane*cov(abs(hood+.04)-.04));
    float v = u + abs(s)*.9 - (form == 1 ? .42 : -.12);
    over(INK, near*.65*cov(max(abs(v)-.05, abs(s)-.24)));
  } else if (shape == ${SHAPE.splitter}) {
    vec2 f = flow(p, d); float half_ = max(v_h.x, v_h.y); float s = f.x - (f.x < 0. ? -.5 : .5), u = f.y;
    if (half_ < .6) s = f.x;
    over(mix(A, BED, lane), mix(1., cov(abs(s)-.45), lane));
    lanes(s, u, lane, close, 1.);
    items(p, f, s, u, d, close, step(.2, abs(u)));
    float bar = rbox(f, vec2(half_-.06, .19), .08);
    over(mix(A, DARK, .35), lane*cov(bar)); over(A, lane*cov(abs(bar+.035)-.035));
    float v = u + abs(s)*.8 - .06;
    over(INK, near*.7*cov(max(abs(v)-.05, abs(s)-.2)));
  } else if (shape == ${SHAPE.hand}) {
    vec2 f = flow(p, d); float R = float(v_meta.w) - .36;
    float arm = smoothstep(5., 9., u_z);
    over(A, (1.-arm)*.85*cov(box(p, vec2(.3))));
    if (arm > 0.) {
      over(DARK, arm*.75*cov(seg(f, vec2(0.,R), vec2(0.,-R+.1), .12)));
      over(A, arm*cov(seg(f, vec2(0.,R), vec2(0.,-R+.16), .055)));
      float tip = max(abs(f.x) - (f.y + R)*.75, f.y - (-R + .3));                 // the drop end is an arrowhead
      over(A, arm*cov(max(tip, -(f.y+R))));
      over(DARK, arm*cov(length(f)-.2)); over(A, arm*cov(length(f)-.15));
      if (v_lit.z < 254.5) { over(v_colL.rgb, arm*cov(length(f)-.11)); }
    }
  } else if (shape == ${SHAPE.pipe}) {
    float w = .19, k = box(p, vec2(w));
    if ((form & 1) != 0) k = min(k, box(p-vec2(0.,-.25), vec2(w,.25)));
    if ((form & 2) != 0) k = min(k, box(p-vec2(.25,0.), vec2(.25,w)));
    if ((form & 4) != 0) k = min(k, box(p-vec2(0.,.25), vec2(w,.25)));
    if ((form & 8) != 0) k = min(k, box(p-vec2(-.25,0.), vec2(.25,w)));
    over(A, u_z < 4. ? .8 : cov(k)); over(mix(A,INK,.35), near*cov(k+.12));
  } else if (shape == ${SHAPE.ptg}) {
    vec2 f = flow(p, d);
    float k = box(f-vec2(0.,.25), vec2(.19,.25)), hood = rbox(f-vec2(0.,-.1), vec2(.32,.22), .06);
    over(A, u_z < 4. ? .8 : cov(k)); over(mix(A,DARK,.4), lane*cov(hood)); over(A, lane*cov(abs(hood+.03)-.03));
  } else if (shape == ${SHAPE.pole}) {
    float r = v_h.x > .6 ? .55 : .2; float dd = length(p)-r;
    over(DARK, .7*cov(dd-.07)); over(A, u_z < 3. ? .55 : cov(dd)); over(DARK, near*cov(length(p)-r*.4));
  } else if (shape == ${SHAPE.mine}) {
    over(A, (u_z < 3. ? .5 : 1.)*cov(abs(p.x)+abs(p.y)-.3));
  } else if (shape == ${SHAPE.chest}) {
    float r = min(v_h.x,v_h.y), k = rbox(p, v_h-.11, .1);
    over(mix(A,DARK,near*.55), cov(k)); over(A, cov(abs(k+.05)-.05));
    picture(v_icon.x, p, r*.62, smoothstep(15., 22., u_z));
  } else {
    float r = min(v_h.x, v_h.y), round_ = shape == ${SHAPE.turret} ? r-.1 : shape == ${SHAPE.port} ? .9 : shape == ${SHAPE.box} ? .05 : .22;
    float k = rbox(p, v_h-.09, min(round_, r-.1));
    vec3 fill = mix(A, mix(A,DARK,u_dim), smoothstep(4., 11., u_z));
    over(fill, cov(k)); 
    float bw = max(.055, .75/u_z);
    over(A, lane*cov(abs(k+bw)-bw));
    if (shape == ${SHAPE.beacon}) { over(A, near*.5*cov(min(abs(p.x-p.y),abs(p.x+p.y))*.7-.05)*cov(k)); }
    if (shape == ${SHAPE.port}) { over(A, lane*.8*cov(abs(length(p)-r*.55)-.07)); }
    if (shape == ${SHAPE.drill} && d >= 0) { vec2 f = flow(p, d); float e = (d==4||d==12) ? v_h.x : v_h.y; float t = max(abs(f.x) - (e - f.y)*.9 , (e-.42) - f.y); over(A, lane*cov(max(t, f.y-e))); }
    float ic = min(r*.62, 1.5), px = 2.*ic*u_z, ia = smoothstep(9., 14., px);
    vec2 at = v_lit.z < 254.5 ? vec2(0.,-.16) : vec2(0.);
    over(DARK, ia*.35*cov(length(p-at)-ic*1.12));
    picture(v_icon.x, p-at, ic, ia);
    if (v_lit.z < 254.5) {                                    // how much of the time it works, or how far it has got
      float w = v_h.x-.26, y = v_h.y-.3, val = v_lit.z/254.;
      vec2 q = p-vec2(0.,y);
      over(DARK, lane*cov(box(q, vec2(w+.05,.15))));
      over(v_colL.rgb, lane*cov(box(q-vec2(-w*(1.-val),0.), vec2(max(w*val,.001),.1))));
    }
  }
  float lit = v_lit.x;
  vec4 c = acc;
  if (v_lit.y > .5) {                                          // a ghost: faint, with a dashed edge
    float k = abs(box(p, v_h-.05)) - max(.035,.6/u_z), dash = step(.45, fract((p.x+p.y)*1.5));
    c *= .38; float a = cov(k)*dash*.9*lane; c = vec4(vec3(.62,.79,.96)*a, a) + c*(1.-a);
  }
  if (v_lit.w > .5) { float a = cov(abs(box(p, v_h-.06))-.06); c *= .25; c = vec4(vec3(.92,.29,.29)*a,a) + c*(1.-a); }
  float g = dot(c.rgb, vec3(.3,.55,.15));
  c.rgb = mix(vec3(.50,.55,.60)*g*.62 + vec3(.035,.04,.045)*c.a, c.rgb, lit); c *= mix(.62, 1., lit);
  c.rgb += v_glow*(vec3(1.)*c.a - c.rgb)*.42;
  o = c*v_thin;
}`;

const QUAD_VS = VS_COMMON + `
layout(location=0) in vec2 a_corner; uniform vec4 u_rect; out vec2 v_p;
void main(){ v_p = mix(u_rect.xy, u_rect.zw, a_corner*.5+.5); gl_Position = place(v_p); }`;

/** Ground: one texel a cell, kept crisp near and averaged far. */
const GROUND_FS = `#version 300 es
precision highp float; in vec2 v_p; uniform vec4 u_rect; uniform sampler2D u_tex; uniform float u_z, u_a; out vec4 o;
void main(){ vec2 sz = u_rect.zw-u_rect.xy, q = v_p-u_rect.xy; vec2 e = fract(q)-.5; vec2 w = clamp(e*u_z, -.5, .5); vec2 uv = (floor(q)+.5+ (u_z>1. ? w : e))/sz; 
  vec4 c = texture(u_tex, uv); o = c*u_a; }`;

/** Blocks as shapes: a cell holds the number of its block, the block's colour and first tick come from a second texture. */
const REGION_FS = `#version 300 es
precision highp float; precision highp usampler2D; in vec2 v_p; uniform vec4 u_rect; uniform usampler2D u_ids; uniform sampler2D u_data; uniform float u_z, u_t, u_a, u_line, u_since; uniform int u_pick, u_only; out vec4 o;
int at(ivec2 c){ return int(texelFetch(u_ids, clamp(c, ivec2(0), textureSize(u_ids,0)-1), 0).r); }
int here(ivec2 c){ int i = at(c); if (i > 0 && texelFetch(u_data, ivec2(i-1,0),0).a > u_t) i = 0; return i; }
void main(){ vec2 q = v_p-u_rect.xy; ivec2 c = ivec2(floor(q)); int i = here(c); if (i == 0) discard;
  vec4 dat = texelFetch(u_data, ivec2(i-1,0),0); vec3 col = dat.rgb; bool old = u_since >= 0. && dat.a <= u_since; if (old) col = vec3(.36,.4,.44); vec2 f = fract(q); float w = max(1.25/u_z, .0);
  bool edge = (f.x < w && here(c+ivec2(-1,0)) != i) || (f.x > 1.-w && here(c+ivec2(1,0)) != i) || (f.y < w && here(c+ivec2(0,-1)) != i) || (f.y > 1.-w && here(c+ivec2(0,1)) != i);
  bool me = i-1 == u_pick; float a = (edge ? .75*u_line : .17)*u_a; if (me) a = edge ? 1. : .3;
  if (u_only >= 0 && !me) a *= .4; if (old) a *= .45;
  o = vec4(col*a, a); }`;

/** Areas: each cell holds the first tick it was covered at, one channel a kind. */
const AREA_FS = `#version 300 es
precision highp float; in vec2 v_p; uniform vec4 u_rect; uniform sampler2D u_tex; uniform float u_z, u_t; uniform vec4 u_pick; uniform vec3 u_col; out vec4 o;
bool in_(ivec2 c){ ivec2 s = textureSize(u_tex,0); if (c.x<0||c.y<0||c.x>=s.x||c.y>=s.y) return false; return dot(texelFetch(u_tex,c,0), u_pick) <= u_t; }
void main(){ vec2 q = v_p-u_rect.xy; ivec2 c = ivec2(floor(q)); if (!in_(c)) discard; vec2 f = fract(q); float w = 1.25/u_z;
  bool edge = (f.x < w && !in_(c+ivec2(-1,0))) || (f.x > 1.-w && !in_(c+ivec2(1,0))) || (f.y < w && !in_(c+ivec2(0,-1))) || (f.y > 1.-w && !in_(c+ivec2(0,1)));
  float a = edge ? .8 : .13; o = vec4(u_col*a, a); }`;

const LINE_VS = VS_COMMON + `
layout(location=0) in vec2 a_corner; layout(location=1) in vec4 a_seg; layout(location=2) in vec4 a_col; layout(location=3) in vec4 a_opt; // width in px, dash, tick, end
uniform float u_t; out vec2 v_q; flat out vec4 v_col; flat out vec3 v_o;
void main(){ if (a_opt.z > u_t || a_opt.w <= u_t) { gl_Position = vec4(3.); return; }
  vec2 a = a_seg.xy, b = a_seg.zw, e = b-a; float L = max(length(e), 1e-4); vec2 t = e/L, n = vec2(-t.y,t.x); float w = (a_opt.x*.5+1.)/u_z;
  float along = a_corner.x*.5+.5; vec2 p = a + e*along + n*a_corner.y*w; v_q = vec2(along*L, a_corner.y*w*u_z); v_col = a_col; v_o = vec3(a_opt.x, a_opt.y, L); gl_Position = place(p); }`;
const LINE_FS = `#version 300 es
precision highp float; in vec2 v_q; flat in vec4 v_col; flat in vec3 v_o; uniform float u_z; out vec4 o;
void main(){ float a = clamp(v_o.x*.5+.5-abs(v_q.y),0.,1.)*v_col.a; if (v_o.y > 0. && fract(v_q.x/v_o.y) > .55) discard; o = vec4(v_col.rgb*a, a); }`;

function program(gl, vs, fs) {
  const p = gl.createProgram();
  for (const [t, src] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) {
    const s = gl.createShader(t); gl.shaderSource(s, src); gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s) + '\n' + src.split('\n').map((l, i) => `${i + 1}: ${l}`).join('\n').slice(0, 9000));
    gl.attachShader(p, s);
  }
  gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
  const u = {}, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS);
  for (let i = 0; i < n; i++) { const a = gl.getActiveUniform(p, i); u[a.name] = gl.getUniformLocation(p, a.name); }
  return { p, u };
}

const LAYER = { [SHAPE.belt]: 0, [SHAPE.under]: 0, [SHAPE.splitter]: 0, [SHAPE.pipe]: 0, [SHAPE.ptg]: 0, [SHAPE.mine]: 0, [SHAPE.pole]: 3, [SHAPE.hand]: 4 };

export class GLMap {
  constructor(canvas, redraw, altIcon) {
    this.canvas = canvas;
    const gl = this.gl = canvas.getContext('webgl2', { antialias: false, alpha: false, powerPreference: 'low-power', preserveDrawingBuffer: false });
    if (!gl) throw new Error('This page draws with WebGL2, which this browser does not offer.');
    this.ent = program(gl, ENT_VS, ENT_FS); this.gnd = program(gl, QUAD_VS, GROUND_FS); this.reg = program(gl, QUAD_VS, REGION_FS); this.are = program(gl, QUAD_VS, AREA_FS); this.lin = program(gl, LINE_VS, LINE_FS);
    this.corner = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, this.corner); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
    gl.activeTexture(gl.TEXTURE3);
    this.icons = new IconAtlas(gl, redraw, altIcon);
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    this.quad = gl.createVertexArray(); gl.bindVertexArray(this.quad); this.cornerAttr(); gl.bindVertexArray(null);
    this.lines = new Map(); this.ground = null; this.region = null; this.areas = null; this.n = 0;
    this.timer = gl.getExtension('EXT_disjoint_timer_query_webgl2'); this.queries = []; this.gpuMs = null;
    const dbg = gl.getExtension('WEBGL_debug_renderer_info'); this.gpu = dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER);
  }
  cornerAttr() { const gl = this.gl; gl.bindBuffer(gl.ARRAY_BUFFER, this.corner); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); }

  setSurface(s) {
    const gl = this.gl, n = this.n = s.all;
    this.s = s;
    for (const b of this.bufs || []) gl.deleteBuffer(b);
    if (this.vao) gl.deleteVertexArray(this.vao);
    // Belts first, machines over them, hands on top; within a layer the later paste over the earlier.
    const lay = new Uint8Array(n); for (let i = 0; i < n; i++) lay[i] = LAYER[s.nameOf(i).shape] ?? 1;
    const ord = this.order = Uint32Array.from({ length: n }, (_, i) => i).sort((a, b) => lay[a] - lay[b] || s.tick[a] - s.tick[b] || a - b);
    const slot = this.slot = new Uint32Array(n); for (let i = 0; i < n; i++) slot[ord[i]] = i;
    const box = new Int16Array(n * 4), meta = new Uint8Array(n * 4), time = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) {
      const r = ord[i], nm = s.nameOf(r);
      box[i * 4] = s.box[r * 4]; box[i * 4 + 1] = s.box[r * 4 + 1]; box[i * 4 + 2] = s.box[r * 4 + 2] + 1; box[i * 4 + 3] = s.box[r * 4 + 3] + 1;
      meta[i * 4] = nm.shape; meta[i * 4 + 1] = s.d[r] < 0 ? 255 : s.d[r]; meta[i * 4 + 2] = s.form[r]; meta[i * 4 + 3] = /long-handed/.test(nm.name) ? 2 : 1;
      time[i * 3] = s.tick[r]; time[i * 3 + 1] = s.built[r] < 0 ? s.tick[r] : s.built[r]; time[i * 3 + 2] = Math.min(s.until[r], 3e38);
    }
    const vao = this.vao = gl.createVertexArray(); gl.bindVertexArray(vao); this.cornerAttr();
    const buf = (data, usage) => { const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, data, usage); return b; };
    const attr = (i, size, type, norm, int) => { gl.enableVertexAttribArray(i); int ? gl.vertexAttribIPointer(i, size, type, 0, 0) : gl.vertexAttribPointer(i, size, type, norm, 0, 0); gl.vertexAttribDivisor(i, 1); };
    const b1 = buf(box, gl.STATIC_DRAW); attr(1, 4, gl.SHORT, false); const b2 = buf(meta, gl.STATIC_DRAW); attr(2, 4, gl.UNSIGNED_BYTE, false, true); const b3 = buf(time, gl.STATIC_DRAW); attr(3, 3, gl.FLOAT, false);
    this.dyn = {};
    const dyn = (name, i, Type, type, norm, int) => { const data = new Type(n * 4); this.dyn[name] = { data, buf: buf(data, gl.DYNAMIC_DRAW) }; attr(i, 4, type, norm, int); };
    dyn('a', 4, Uint8Array, gl.UNSIGNED_BYTE, true); dyn('l', 5, Uint8Array, gl.UNSIGNED_BYTE, true); dyn('r', 6, Uint8Array, gl.UNSIGNED_BYTE, true); dyn('icon', 7, Uint16Array, gl.UNSIGNED_SHORT, false, true); dyn('lit', 8, Uint8Array, gl.UNSIGNED_BYTE, true);
    gl.bindVertexArray(null);
    this.bufs = [b1, b2, b3, ...Object.values(this.dyn).map(x => x.buf)];
    for (const k of [...this.lines.keys()]) this.setLines(k, null);
    this.region = this.areas = this.ground = null;
  }

  /** Values by row, four a row, sent in drawing order. */
  paint(name, rows) {
    const gl = this.gl, D = this.dyn[name], out = D.data, ord = this.order;
    for (let i = 0; i < this.n; i++) { const r = ord[i] * 4, k = i * 4; out[k] = rows[r]; out[k + 1] = rows[r + 1]; out[k + 2] = rows[r + 2]; out[k + 3] = rows[r + 3]; }
    gl.bindBuffer(gl.ARRAY_BUFFER, D.buf); gl.bufferSubData(gl.ARRAY_BUFFER, 0, out);
  }

  texture(unit, w, h, internal, format, type, data, filter, mip) {
    const gl = this.gl, t = gl.createTexture(); gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, t);
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
    if (data && data.getContext) { gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true); gl.texImage2D(gl.TEXTURE_2D, 0, internal, format, type, data); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); }
    else gl.texImage2D(gl.TEXTURE_2D, 0, internal, w, h, 0, format, type, data);
    if (mip) gl.generateMipmap(gl.TEXTURE_2D);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, mip ? gl.LINEAR_MIPMAP_LINEAR : filter); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, filter);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.activeTexture(gl.TEXTURE3);
    return t;
  }
  setGround(cv, rect) { const gl = this.gl; this.ground = { rect, tex: this.texture(0, 0, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, cv, gl.LINEAR, true) }; }
  setRegion(ids, w, h, rect, data, count) {
    const gl = this.gl;
    this.region = { rect, ids: this.texture(0, w, h, gl.R16UI, gl.RED_INTEGER, gl.UNSIGNED_SHORT, ids, gl.NEAREST), data: this.texture(1, Math.max(1, count), 1, gl.RGBA32F, gl.RGBA, gl.FLOAT, data, gl.NEAREST) };
  }
  setAreas(data, w, h, rect) { const gl = this.gl; this.areas = { rect, tex: this.texture(0, w, h, gl.RGBA32F, gl.RGBA, gl.FLOAT, data, gl.NEAREST) }; }

  /** Lines in cells: {seg: [x0,y0,x1,y1 ...], col: [r,g,b,a ...] 0..255, opt: [width px, dash cells, from tick, to tick ...]} */
  setLines(name, L) {
    const gl = this.gl, old = this.lines.get(name);
    if (old) { gl.deleteVertexArray(old.vao); old.bufs.forEach(b => gl.deleteBuffer(b)); this.lines.delete(name); }
    if (!L || !L.seg.length) return;
    const vao = gl.createVertexArray(); gl.bindVertexArray(vao); this.cornerAttr(); const bufs = [];
    const put = (i, data, type, norm) => { const b = gl.createBuffer(); bufs.push(b); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW); gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, 4, type, norm, 0, 0); gl.vertexAttribDivisor(i, 1); };
    put(1, Float32Array.from(L.seg), gl.FLOAT, false); put(2, Uint8Array.from(L.col), gl.UNSIGNED_BYTE, true); put(3, Float32Array.from(L.opt), gl.FLOAT, false);
    gl.bindVertexArray(null);
    this.lines.set(name, { vao, bufs, n: L.seg.length / 4 });
  }

  resize(cssW, cssH, ratio) {
    const w = Math.max(1, Math.round(cssW * ratio)), h = Math.max(1, Math.round(cssH * ratio));
    this.ratio = ratio;
    if (this.canvas.width !== w || this.canvas.height !== h) { this.canvas.width = w; this.canvas.height = h; }
  }

  /** One frame. o: {x, y, z, t, dim, since, fresh, hover, ground, region, line, pickRegion, areas, areaColor, ghosts, show: [line sets]} */
  draw(o) {
    const gl = this.gl, W = this.canvas.width, H = this.canvas.height, z = o.z * this.ratio;
    const view = [o.x, o.y, W / 2 / z, H / 2 / z], t = o.t ?? 3e37;
    let q = null;
    if (this.timer) {
      for (const k of this.queries) if (!k.free && gl.getQueryParameter(k.q, gl.QUERY_RESULT_AVAILABLE)) { if (!gl.getParameter(this.timer.GPU_DISJOINT_EXT)) this.gpuMs = gl.getQueryParameter(k.q, gl.QUERY_RESULT) / 1e6; k.free = true; }
      q = this.queries.find(k => k.free) || (this.queries.length < 8 ? (this.queries.push({ q: gl.createQuery(), free: true }), this.queries[this.queries.length - 1]) : null);
      if (q) { gl.beginQuery(this.timer.TIME_ELAPSED_EXT, q.q); q.free = false; }
    }
    gl.viewport(0, 0, W, H); gl.clearColor(0.078, 0.09, 0.102, 1); gl.clear(gl.COLOR_BUFFER_BIT);
    const use = P => { gl.useProgram(P.p); gl.uniform4f(P.u.u_view, ...view); gl.uniform1f(P.u.u_z, z); };
    const rect = (P, r) => { gl.uniform4f(P.u.u_rect, ...r); gl.bindVertexArray(this.quad); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); };
    const bind = (unit, tex) => { gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, tex); };
    if (o.ground > 0 && this.ground) { use(this.gnd); bind(0, this.ground.tex); gl.uniform1i(this.gnd.u.u_tex, 0); gl.uniform1f(this.gnd.u.u_a, o.ground); rect(this.gnd, this.ground.rect); }
    if ((o.region > 0 || o.pickRegion >= 0) && this.region) {
      const P = this.reg; use(P); bind(0, this.region.ids); bind(1, this.region.data); gl.uniform1i(P.u.u_ids, 0); gl.uniform1i(P.u.u_data, 1);
      gl.uniform1f(P.u.u_t, t); gl.uniform1f(P.u.u_a, o.region); gl.uniform1f(P.u.u_since, o.since ?? -1); gl.uniform1f(P.u.u_line, o.line ?? 1); gl.uniform1i(P.u.u_pick, o.pickRegion ?? -1); gl.uniform1i(P.u.u_only, o.pickRegion ?? -1); rect(P, this.region.rect);
    }
    if (o.areas >= 0 && this.areas) { const P = this.are; use(P); bind(0, this.areas.tex); gl.uniform1i(P.u.u_tex, 0); gl.uniform1f(P.u.u_t, t); const k = [0, 0, 0, 0]; k[o.areas] = 1; gl.uniform4f(P.u.u_pick, ...k); gl.uniform3f(P.u.u_col, ...o.areaColor.map(v => v / 255)); rect(P, this.areas.rect); }
    gl.activeTexture(gl.TEXTURE3);
    if (this.n) {
      const P = this.ent; use(P);
      gl.uniform1i(P.u.u_icons, 3); gl.uniform1f(P.u.u_dim, o.dim ?? .78); gl.uniform1f(P.u.u_t, t); gl.uniform1f(P.u.u_since, o.since ?? -1); gl.uniform1f(P.u.u_fresh, o.fresh || 0);
      gl.uniform1i(P.u.u_hover, o.hover >= 0 ? this.slot[o.hover] : -1); gl.uniform1i(P.u.u_ghosts, o.ghosts ? 1 : 0);
      gl.bindVertexArray(this.vao); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, this.n);
    }
    for (const k of o.show || []) { const L = this.lines.get(k); if (!L) continue; use(this.lin); gl.uniform1f(this.lin.u.u_t, t); gl.bindVertexArray(L.vao); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, L.n); }
    gl.bindVertexArray(null);
    if (q) gl.endQuery(this.timer.TIME_ELAPSED_EXT);
  }
}

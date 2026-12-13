// Frida agent loaded into factorio.exe by fkrender.harness.
//
// Two ways to call into the binary:
//   call(...)      runs on Frida's own thread: only for functions that touch no game state.
//   callMain(...)  queues the call; it runs inside the Game::postUpdate hook, on the thread
//                  that updates the game and processes the engine's own screenshot queue.
// Arguments: {t: 'ptr'|'int'|'uint'|'int64'|'uint64'|'float'|'double'|'bool', v: ...}.
// Pointers travel as hex strings; '$game' and '$map' are the live Game* and Map*.

let R = null;            // name -> NativePointer, from init()
let base = null;
let game = ptr(0);
let frames = 0;
const jobs = [];

const NT = {ptr: 'pointer', int: 'int', uint: 'uint', int64: 'int64', uint64: 'uint64',
            float: 'float', double: 'double', bool: 'bool', void: 'void'};

function arg(a) {
  if (a.t === 'ptr') {
    if (a.v === '$game') return game;
    if (a.v === '$map') return game.add(0x40).readPointer();
    return ptr(a.v);
  }
  if (a.t === 'int64' || a.t === 'uint64') return a.t === 'int64' ? int64(a.v) : uint64(a.v);
  if (a.t === 'bool') return a.v ? 1 : 0;
  return a.v;
}
function out(t, r) {
  if (t === 'void') return null;
  if (t === 'ptr' || t === 'int64' || t === 'uint64') return r.toString();
  return r;
}
function nf(rva, ret, argt) {
  const at = argt.map(t => NT[t === 'bool' ? 'int' : t]);
  return new NativeFunction(base.add(rva), NT[ret === 'bool' ? 'int' : ret], at);
}
function fn(name, ret, argt, opts) {
  return new NativeFunction(R[name], ret, argt, opts || {});
}
// Game code that throws and catches C++ exceptions itself (Lua errors are C++ exceptions
// caught by pcall and by the console) needs them to reach its own handlers; Frida's default
// takes first-chance exceptions as a crash of the call.
const PROPAGATE = {exceptions: 'propagate'};

// ---- screenshot: the sequence Scenario::savePreviewPicture uses -------------------
// ScreenshotRequest (104 bytes): +0 surfaceIndex u32, +4 position MapPosition (1/256 tile),
// +0xc cursorMapPosition (0x7fffffff empty), +0x14 cursorPosition, +0x20 scale double,
// +0x28 width u32, +0x2c height u32, +0x30 waterAnimationTick, +0x34 dayTime float,
// +0x38 Player*, +0x40 path (std::wstring), +0x60 flags u16 (bit i = ScreenshotFlags i),
// +0x62 quality u8.
function screenshot(o) {
  const map = game.add(0x40).readPointer();
  const vec = Memory.alloc(24);                       // std::vector, zeroed
  const pos = Memory.alloc(8);
  pos.writeS32(Math.round(o.x * 256));
  pos.add(4).writeS32(Math.round(o.y * 256));
  const req = fn('emplace', 'pointer', ['pointer', 'pointer'])(vec, pos);
  req.writeU32(o.surface);
  const w = Memory.allocUtf16String(o.path);
  fn('wassign', 'pointer', ['pointer', 'pointer', 'uint64'])(req.add(0x40), w, uint64(o.path.length));
  req.add(0x20).writeDouble(o.scale);
  req.add(0x28).writeU32(o.width);
  req.add(0x2c).writeU32(o.height);
  if (o.water_tick !== null) req.add(0x30).writeU32(o.water_tick);
  if (o.daytime !== null) req.add(0x34).writeFloat(o.daytime);
  req.add(0x38).writePointer(o.player ? game.add(0x80).readPointer() : ptr(0));
  req.add(0x60).writeU16(o.flags);
  req.add(0x62).writeU8(o.quality);
  const sb = map.add(0x2c0).readPointer(), se = map.add(0x2c8).readPointer();
  const nsurf = se.sub(sb).toInt32() / 8;
  const surf = o.surface < nsurf ? sb.add(8 * o.surface).readPointer().toString() : null;
  const count = vec.add(8).readPointer().sub(vec.readPointer()).toInt32() / 104;
  const t0 = Date.now();
  fn('takeScreenshots', 'void', ['pointer', 'pointer', 'int'])(vec, map, o.async ? 1 : 0);
  const ms = Date.now() - t0;
  fn('vecDtor', 'void', ['pointer'])(vec);
  return {ms, nsurf, surf, count};
}

// ---- console: the sequence InputActionHandler::writeToConsole uses ----------------
// PlayerSource (16 bytes) = {vftable, Player*}; CommandProcessor::process takes the
// std::string by value, so it owns and destroys the string we build with the game's ctor.
function consoleLine(line) {
  const player = game.add(0x80).readPointer();
  const src = Memory.alloc(16);
  src.writePointer(R.PlayerSourceVft);
  src.add(8).writePointer(player);
  const str = Memory.alloc(32);
  const c = Memory.allocUtf8String(line);
  fn('strCtor', 'pointer', ['pointer', 'pointer'])(str, c);
  fn('process', 'void', ['pointer', 'pointer', 'pointer'], PROPAGATE)(game.add(0x10), src, str);
  return {player: player.toString()};
}

function runJob(j) {
  try {
    let v;
    if (j.kind === 'call') v = out(j.ret, nf(j.rva, j.ret, j.args.map(a => a.t))(...j.args.map(arg)));
    else if (j.kind === 'screenshot') v = screenshot(j.o);
    else if (j.kind === 'js') v = evalJs(j.code);
    else if (j.kind === 'console') v = consoleLine(j.line);
    j.resolve({ok: true, value: v});
  } catch (e) {
    j.resolve({ok: false, error: e.stack || String(e)});
  }
}

// JS run inside the agent with helpers in scope: game, base, R, fn, nf, hexdump.
function evalJs(code) {
  const f = new Function('game', 'base', 'R', 'fn', 'nf', 'map', code);
  const map = game.isNull() ? ptr(0) : game.add(0x40).readPointer();
  const v = f(game, base, R, fn, nf, map);
  return v === undefined ? null : JSON.parse(JSON.stringify(v, (k, x) =>
    (x instanceof NativePointer || (x && x.constructor && /Int64/.test(x.constructor.name))) ? x.toString() : x));
}

// ---- hidden window -------------------------------------------------------------
// A window hidden from creation never lets the game start ticking, but once ticking the
// game updates at full speed and renders screenshots with its window hidden. So: create
// the top-level window far off-screen as a tool window that never takes focus (no
// taskbar button, no focus steal), keep every move off-screen and every show inactive,
// and hide it for good once the game ticks (hideNow).
const OFF = -30000;
let hideAll = false;
let U = null;
function hideWindows() {
  const u = U = Module.load('user32.dll');
  const GetParent = new NativeFunction(u.getExportByName('GetParent'), 'pointer', ['pointer']);
  const top = h => GetParent(h).isNull();
  for (const name of ['CreateWindowExW', 'CreateWindowExA']) {
    Interceptor.attach(u.getExportByName(name), {
      onEnter(a) {
        if (!a[8].isNull()) return;                                     // has a parent
        a[0] = ptr(a[0].toUInt32() | 0x80 | 0x08000000);                // TOOLWINDOW | NOACTIVATE
        a[4] = ptr(OFF); a[5] = ptr(OFF);
      }
    });
  }
  const show = {
    onEnter(a) {
      if (!top(a[0])) return;
      const cmd = a[1].toInt32();
      if (hideAll) a[1] = ptr(0);                                       // SW_HIDE
      else if (cmd !== 0 && cmd !== 6 && cmd !== 2 && cmd !== 7) a[1] = ptr(4);   // SW_SHOWNOACTIVATE
    }
  };
  Interceptor.attach(u.getExportByName('ShowWindow'), show);
  Interceptor.attach(u.getExportByName('ShowWindowAsync'), show);
  Interceptor.attach(u.getExportByName('SetWindowPos'), {
    onEnter(a) {
      if (!top(a[0])) return;
      let f = a[6].toUInt32() | 0x10;                                   // SWP_NOACTIVATE
      if (!(f & 0x2)) { a[2] = ptr(OFF); a[3] = ptr(OFF); }             // keep moves off-screen
      if (hideAll) f = (f & ~0x40) | 0x80;                              // SHOWWINDOW -> HIDEWINDOW
      a[6] = ptr(f);
    }
  });
  for (const name of ['SetForegroundWindow', 'SetActiveWindow', 'SetFocus', 'BringWindowToTop']) {
    try { Interceptor.replace(u.getExportByName(name), new NativeCallback(() => ptr(0), 'pointer', ['pointer'])); }
    catch (e) {}
  }
}

// ---- no Steam ----------------------------------------------------------------------
// The private client must not talk to Steam (it would sync the user's Steam Cloud player
// data and blueprint storage into its folder). steam_api64.dll is a static import: load it
// before the loader does and make init report "no Steam client" and restart say no.
function noSteam(dir) {
  const m = Module.load(dir + '\\steam_api64.dll');
  Interceptor.replace(m.getExportByName('SteamAPI_RestartAppIfNecessary'),
    new NativeCallback(() => 0, 'int', ['uint']));
  Interceptor.replace(m.getExportByName('SteamInternal_SteamAPI_Init'),
    new NativeCallback((versions, err) => {
      if (!err.isNull()) err.writeUtf8String('disabled by fkrender');
      return 2;                                                         // NoSteamClient
    }, 'int', ['pointer', 'pointer']));
}

function hideNow() {
  hideAll = true;
  const u = U || Process.getModuleByName('user32.dll');
  const EnumWindows = new NativeFunction(u.getExportByName('EnumWindows'), 'int', ['pointer', 'pointer']);
  const GetPid = new NativeFunction(u.getExportByName('GetWindowThreadProcessId'), 'uint', ['pointer', 'pointer']);
  const ShowWindow = new NativeFunction(u.getExportByName('ShowWindow'), 'int', ['pointer', 'int']);
  const found = [];
  const pid = Memory.alloc(4);
  const cb = new NativeCallback((h, l) => {
    GetPid(h, pid);
    if (pid.readU32() === Process.id) found.push(h);
    return 1;
  }, 'int', ['pointer', 'pointer']);
  EnumWindows(cb, ptr(0));
  found.forEach(h => ShowWindow(h, 0));
  return found.length;
}

rpc.exports = {
  js(code, main) {
    if (main) return new Promise(resolve => jobs.push({kind: 'js', code, resolve}));
    try { return {ok: true, value: evalJs(code)}; }
    catch (e) { return {ok: false, error: e.stack || String(e)}; }
  },
  init(rvas, opts) {
    if (opts && opts.hidden) hideWindows();
    if (opts && opts.no_steam) noSteam(opts.bin_dir);
    base = Process.getModuleByName('factorio.exe').base;
    R = {};
    for (const k in rvas) R[k] = base.add(rvas[k]);
    Interceptor.attach(R.postUpdate, {
      onEnter(args) {
        game = args[0];
        frames++;
        while (jobs.length) runJob(jobs.shift());
      }
    });
    return base.toString();
  },
  hide() {
    return hideNow();
  },
  status() {
    return {base: base ? base.toString() : null, game: game.toString(), frames,
            thread: Process.getCurrentThreadId(), queued: jobs.length};
  },
  call(rva, ret, args) {
    return out(ret, nf(rva, ret, args.map(a => a.t))(...args.map(arg)));
  },
  callMain(rva, ret, args) {
    return new Promise(resolve => jobs.push({kind: 'call', rva, ret, args, resolve}));
  },
  console(line) {
    return new Promise(resolve => jobs.push({kind: 'console', line, resolve}));
  },
  screenshot(o) {
    return new Promise(resolve => jobs.push({kind: 'screenshot', o, resolve}));
  },
  read(addr, n) {
    return ptr(addr).readByteArray(n);
  },
  readPtr(addr) {
    return ptr(addr).readPointer().toString();
  },
  alloc(n) {
    // kept alive by the agent: freed when the script unloads
    const p = Memory.alloc(n);
    (globalThis.__keep = globalThis.__keep || []).push(p);
    return p.toString();
  },
  write(addr, bytes) {
    ptr(addr).writeByteArray(bytes);
  },
};

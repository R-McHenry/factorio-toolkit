"""The viewer: the viewer, a private Factorio client that draws layouts (SPEC section 14).

The client runs under Frida with its own config and write-data folder (the viewer's folder),
shows no window and talks to no account or outside service (the agent stubs the Steam API).
Addresses come from ``factorio.pdb`` beside the exe (``fk.game.pdb``), cached per exe build.

    v = Viewer(folder)
    v.start()
    report = v.picture(bp, anchor, box, zoom, path, terrain=None, ground="landfill")
    v.stop()

Jobs run inside the ``Game::postUpdate`` hook, which ``MainLoop::prepare`` calls once a frame
on the main thread: the place the engine handles its own screenshot queue.
"""
import hashlib
import json
import os
import subprocess
import time
from pathlib import Path

from ...game import server

HERE = Path(__file__).resolve().parent
AGENT = HERE / "agent.js"
LUA = HERE / "lua"
EXE = server.default_factorio() or server.STEAM_EXE
CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0

#: The engine refuses a framebuffer larger than this on a side.
MAX_PX = 16384
#: The flags every picture is drawn with: alt mode (recipes, filters), anti-aliasing (drawn at
#: twice the size and scaled down), no clouds.
FLAGS = ("show_entity_info", "anti_alias", "hide_clouds")
FLAG_BITS = {"show_gui": 0, "show_entity_info": 1, "no_tiles": 2, "anti_alias": 3,
             "daytime_override": 4, "water_tick_override": 5, "hide_clouds": 11, "hide_fog": 12}

# name -> (pdb symbol, the argument types it must have, None for the only overload, or "data")
WANTED = {
    "postUpdate": ("Game::postUpdate", None),
    "takeScreenshots": ("RenderUtil::takeScreenshots", None),
    "emplace": ("std::vector<ScreenshotRequest,std::allocator<ScreenshotRequest> >"
                "::_Emplace_one_at_back<MapPosition const &>", None),
    "vecDtor": ("std::vector<ScreenshotRequest,std::allocator<ScreenshotRequest> >"
                "::~vector<ScreenshotRequest,std::allocator<ScreenshotRequest> >", None),
    "wassign": ("std::basic_string<wchar_t,std::char_traits<wchar_t>,std::allocator<wchar_t> >"
                "::assign", ["wchar_t*", "uint64"]),
    "process": ("CommandProcessor::process", None),
    "strCtor": ("std::basic_string<char,std::char_traits<char>,std::allocator<char> >"
                "::basic_string<char,std::char_traits<char>,std::allocator<char> >", ["char*"]),
    "PlayerSourceVft": ("PlayerSource::`vftable'", "data"),
}


def _middles(cells) -> list:
    """One cell for each run of touching cells, the one nearest its middle: a rock is several
    cells of a terrain (Z1), and the viewer stands one rock there."""
    left, out = {tuple(c) for c in cells}, []
    while left:
        group = [left.pop()]
        for x, y in group:
            for c in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if c in left:
                    left.remove(c)
                    group.append(c)
        mx = sum(x for x, _y in group) / len(group)
        my = sum(y for _x, y in group) / len(group)
        out.append(min(group, key=lambda c: (abs(c[0] - mx) + abs(c[1] - my), c)))
    return sorted(out)


class ViewerError(Exception):
    """The viewer could not start or draw (SPEC V8: the caller reports it as data)."""


def exe_hash(exe):
    h = hashlib.sha256()
    with open(exe, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def resolve(exe, cache_dir):
    """{key: rva} for WANTED, from the exe's own PDB, cached per exe build."""
    cache = Path(cache_dir) / f"rvas-{exe_hash(exe)[:16]}.json"
    if cache.exists():
        have = json.loads(cache.read_text())
        if set(have) >= set(WANTED):
            return have
    from ...game.pdb import Pdb
    p = Pdb(exe)
    have = {}
    for key, (sym, want) in WANTED.items():
        if want == "data":
            hits = {h[0] for h in p.find(sym, functions_only=False) if h[3] == sym}
        else:
            sigs = [s for s in p.signature(sym) if want is None or s.get("args") == want]
            hits = {s["rva"] for s in sigs}
        if len(hits) != 1:
            raise ViewerError(f"{sym}: {len(hits)} candidates in {exe}'s PDB")
        have[key] = hits.pop()
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(have, indent=1, sort_keys=True))
    return have


def _one_line(code):
    lines = [ln.strip() for ln in code.splitlines()]
    return " ".join(ln for ln in lines if ln and not ln.startswith("--"))


class Viewer:
    def __init__(self, folder, exe=EXE):
        self.exe = exe
        self.dir = Path(folder).resolve()          # the game runs with it as its cwd
        self.write = self.dir / "write"
        self.cfg = self.dir / "config.ini"
        self.save = self.write / "saves" / "viewer.zip"
        self.pid = None
        self.script = None
        self.frida = None

    # ---- process -------------------------------------------------------------------
    def _prepare(self):
        if not os.path.exists(self.exe):
            raise ViewerError(f"the game is not installed at {self.exe}")
        pdb = Path(self.exe).with_suffix(".pdb")
        if not pdb.exists():
            raise ViewerError(f"no {pdb.name} beside {self.exe}: the viewer finds the game's "
                              "functions through it")
        self.write.mkdir(parents=True, exist_ok=True)
        server.write_config(
            str(self.cfg), str(self.write),
            "[general]\nlocale=en\n"
            "[other]\ncheck-updates=false\nenable-crash-log-uploading=false\n"
            "show-tips-and-tricks=false\n"
            "[sound]\nmaster-volume=0\n"
            # Game::postUpdate (where jobs run) is called from MainLoop::prepare, a per-frame
            # step that stops while the window counts as minimized unless this is off
            "[graphics]\nfull-screen=false\nhalt-rendering-when-minimized=false\n")
        if not self.save.exists():
            self.save.parent.mkdir(parents=True, exist_ok=True)
            r = subprocess.run([self.exe, "--config", str(self.cfg), "--create", str(self.save)],
                               capture_output=True, text=True, creationflags=CREATE_NO_WINDOW,
                               timeout=600)
            if not self.save.exists():
                raise ViewerError(f"the game could not make the viewer's map ({r.returncode}): "
                                  f"{r.stdout[-500:]}")

    def start(self, timeout=240):
        # Frida unpacks its injector helpers under the temp folder and sets ACLs on them,
        # which the desktop app's private %LOCALAPPDATA% refuses: keep them in the folder.
        tmp = self.dir / "tmp"
        tmp.mkdir(parents=True, exist_ok=True)
        os.environ["TEMP"] = os.environ["TMP"] = str(tmp)
        try:
            import frida
        except ImportError as exc:
            raise ViewerError(f"the frida package is not installed for this Python ({exc})")
        self.frida = frida
        self._prepare()
        rvas = resolve(self.exe, self.dir)
        argv = [self.exe, "--config", str(self.cfg), "--load-game", str(self.save),
                "--disable-audio", "--window-size", "1280x720"]
        self.pid = frida.spawn(argv, cwd=str(self.dir))
        try:
            session = frida.attach(self.pid)
            self.script = session.create_script(AGENT.read_text(encoding="utf-8"))
            self.script.load()
            self.script.exports_sync.init(rvas, {"hidden": True, "no_steam": True,
                                                 "bin_dir": os.path.dirname(self.exe)})
            frida.resume(self.pid)
            t0 = time.time()
            while time.time() - t0 < timeout:
                if self.script.exports_sync.status()["frames"] > 5:
                    self.script.exports_sync.hide()
                    # the first Lua command of a save asks to confirm it (achievements)
                    self.console("/silent-command local _ = 0")
                    self.console("/silent-command local _ = 0")
                    # SPEC V4: no time passes in the viewer. Its private force knows every
                    # recipe, so the game draws a layout's recipes as set, never as locked.
                    self.lua("game.tick_paused = true "
                             "game.forces.player.research_all_technologies()")
                    return
                time.sleep(0.5)
            raise ViewerError(f"the game did not reach its first frames in {timeout} s")
        except BaseException:
            self.stop()
            raise

    def stop(self):
        try:
            if self.script:
                self.script.unload()
        except Exception:
            pass
        if self.pid:
            if self.frida:
                try:
                    self.frida.kill(self.pid)
                except Exception:
                    pass
            server.kill(self.pid, wait_s=10)        # by pid, whatever frida did
        self.pid = self.script = None

    def alive(self):
        try:
            self.script.exports_sync.status()
            return True
        except Exception:
            return False

    # ---- calls ---------------------------------------------------------------------
    def console(self, line):
        r = self.script.exports_sync.console(line)
        if not r["ok"]:
            raise ViewerError(r["error"])
        return r["value"]

    def lua(self, code, out=None):
        """Run Lua as one console line inside pcall. ``out``: the script-output file the code
        writes its JSON to (named ``__OUT__`` in it); the JSON is returned and the file removed."""
        ret = self.write / "script-output" / out if out else self.write / "script-output" / "fkview" / "err.json"
        name = out or "fkview/err.json"
        if ret.exists():
            ret.unlink()
        one = _one_line(code.replace("__OUT__", name))
        self.console(f"/silent-command local ok, err = pcall(function() {one} end) if not ok then "
                     f"helpers.write_file('{name}', helpers.table_to_json({{lua_error = tostring(err)}})) end")
        if not ret.exists():
            if out:
                raise ViewerError("the viewer's Lua wrote no result")
            return None
        r = json.loads(ret.read_text(encoding="utf-8"))
        ret.unlink()
        if isinstance(r, dict) and "lua_error" in r:
            raise ViewerError(f"Lua: {r['lua_error']}")
        return r

    def screenshot(self, path, x, y, width, height, scale, surface, flags=FLAGS, quality=100):
        """One engine screenshot: centre (x, y) in game positions, scale in 32 px a tile."""
        path = Path(path).resolve()                # the game resolves against its own cwd
        bits = 0
        for f in flags:
            bits |= 1 << FLAG_BITS[f]
        o = {"path": str(path), "x": x, "y": y, "width": width, "height": height,
             "scale": scale, "surface": surface, "flags": bits, "quality": quality,
             "daytime": 0.0, "water_tick": 0, "player": False}
        bits |= (1 << FLAG_BITS["daytime_override"]) | (1 << FLAG_BITS["water_tick_override"])
        o["flags"] = bits
        r = self.script.exports_sync.screenshot(o)
        if not r["ok"]:
            raise ViewerError(r["error"])
        if not Path(path).exists():
            raise ViewerError(f"the game wrote no picture at {path}")
        return r["value"]

    def state(self):
        """What the viewer's surface holds and whether time is paused (SPEC V2, V4)."""
        return self.lua(_one_line((LUA / "state.lua").read_text(encoding="utf-8")),
                        out="fkview/state.json")

    # ---- a picture -----------------------------------------------------------------
    def picture(self, bp, anchor, extent, box, zoom, path, terrain=None, ground="landfill",
                paint=()):
        """Build blueprint ``bp`` at game position ``anchor`` (every entity on its own cell;
        ``extent`` the box of cells its entities cover),
        place ``terrain`` and ``ground`` round it, fill the carriers in ``paint`` (``[x, y, name,
        left items, right items]``), draw cells ``box`` at ``zoom`` pixels a cell to ``path``,
        then clear the surface. Returns the build report, carriers painted and pieces drawn."""
        if any(c in bp for c in "\"\\\n'"):
            raise ViewerError("not a blueprint string")
        x0, y0, x1, y1 = box
        # the ground placed: the box and the blueprint's own extent (``extent``, cells), with room
        cover = [min(x0, extent[0]) - 8, min(y0, extent[1]) - 8, max(x1, extent[2]) + 8,
                 max(y1, extent[3]) + 8]
        area = "{%d, %d, %d, %d}" % tuple(cover)
        try:
            # ground, then terrain, then the build: the game refuses what the ground blocks
            self.lua((LUA / "ground.lua").read_text(encoding="utf-8").replace("__GROUND__", ground)
                     .replace("__AREA__", area), out="fkview/ground.json")
            if terrain:
                self._terrain(terrain)
            rep = self.lua((LUA / "build.lua").read_text(encoding="utf-8").replace("__BP__", bp)
                           .replace("__AX__", repr(float(anchor[0])))
                           .replace("__AY__", repr(float(anchor[1]))), out="fkview/build.json")
            nature = self._nature(terrain) if terrain else {"placed": 0, "skipped": 0}
            painted = self._paint(paint)
            tiles = self._draw(path, box, zoom, rep["surface"] - 1)
        finally:
            self.lua((LUA / "clear.lua").read_text(encoding="utf-8").replace("__AREA__", area))
        return {"built": rep, "tiles": tiles, "painted": painted, "nature": nature}

    def _paint(self, rows, n=300):
        tmpl = (LUA / "paint.lua").read_text(encoding="utf-8")
        painted = 0
        for i in range(0, len(rows), n):
            part = ",".join("{%r,%r,%s,{%s},{%s}}" % (
                float(x), float(y), json.dumps(name), ",".join(json.dumps(a) for a in left),
                ",".join(json.dumps(b) for b in right)) for x, y, name, left, right in rows[i:i + n])
            painted += self.lua(tmpl.replace("__ROWS__", "{" + part + "}"),
                                out="fkview/paint.json")["painted"]
        return painted

    def _nature(self, t):
        """Trees, rocks, nests and worms where nothing built stands (building there would
        have cleared them). ``t``: ``trees`` a list of cells, ``rocks`` and ``nests`` {name:
        cells}; each stands at its cell's centre."""
        got = {"placed": 0, "skipped": 0}

        def place(name_expr, at, force):
            for i in range(0, len(at), 2000):
                pos = ",".join("{%d,%d}" % (x, y) for x, y in at[i:i + 2000])
                r = self.lua(
                    "local s = game.surfaces['fkview'] local placed, skipped = 0, 0 "
                    f"local n = {name_expr} "
                    f"for _, c in pairs({{{pos}}}) do local p = {{c[1] + 0.5, c[2] + 0.5}} "
                    f"if n and s.can_place_entity{{name = n, position = p, force = '{force}'}} "
                    f"and s.create_entity{{name = n, position = p, force = '{force}'}} then placed = placed + 1 "
                    "else skipped = skipped + 1 end end "
                    "helpers.write_file('__OUT__', helpers.table_to_json({placed = placed, skipped = skipped}))",
                    out="fkview/nature.json")
                got["placed"] += r["placed"]
                got["skipped"] += r["skipped"]
        # the file names no tree: the first tree prototype the game has stands for each
        place("(function() for k, p in pairs(prototypes.entity) do if p.type == 'tree' then "
              "return k end end end)()", t.get("trees", ()), "neutral")
        for name, at in t.get("rocks", {}).items():
            place(f"prototypes.entity[{json.dumps(name)}] and {json.dumps(name)}",
                  _middles(at), "neutral")
        for name, at in t.get("nests", {}).items():
            place(f"prototypes.entity[{json.dumps(name)}] and {json.dumps(name)}", at, "enemy")
        return got

    def _terrain(self, t):
        """Blocking tiles by name, ore and cliffs, a few thousand at a time. A cliff is a cell
        (the terrain file holds no orientation): it is drawn at the cell's centre."""
        def chunks(seq, n=4000):
            seq = list(seq)
            for i in range(0, len(seq), n):
                yield seq[i:i + n]
        for tile, at in t.get("blocked", {}).items():
            for part in chunks(at):
                cells = ",".join("{%d,%d}" % (x, y) for x, y in part)
                self.lua("local s = game.surfaces['fkview'] local t = {} "
                         f"if prototypes.tile[{json.dumps(tile)}] then "
                         f"for _, c in pairs({{{cells}}}) do t[#t + 1] = {{name = {json.dumps(tile)}, position = c}} end "
                         "s.set_tiles(t, true, false, true, false) end")
        for name, rows in t.get("resources", {}).items():
            for part in chunks(rows):
                cells = ",".join("{%d,%d,%d}" % (x, y, a) for x, y, a in part)
                self.lua("local s = game.surfaces['fkview'] "
                         f"for _, c in pairs({{{cells}}}) do s.create_entity{{name = {json.dumps(name)}, "
                         "position = {c[1] + 0.5, c[2] + 0.5}, amount = math.max(1, c[3])} end")
        for part in chunks(t.get("cliffs", ()), 500):
            rows = ",".join("{%d,%d}" % (x, y) for x, y in part)
            self.lua("local s = game.surfaces['fkview'] "
                     f"for _, c in pairs({{{rows}}}) do pcall(function() s.create_entity{{name = 'cliff', "
                     "position = {c[1] + 0.5, c[2] + 0.5}, cliff_orientation = 'west-to-east'} end) end")

    def _draw(self, path, box, zoom, surface):
        """Cells ``box`` at ``zoom`` pixels a cell into ``path``: one shot when the anti-aliased
        drawing fits the engine's limit, else tiles of whole cells joined (SPEC V6)."""
        x0, y0, x1, y1 = box
        w, h = x1 - x0 + 1, y1 - y0 + 1
        per = MAX_PX // (2 * zoom)              # cells a piece is wide: anti_alias doubles it
        if per < 1:
            raise ViewerError(f"zoom {zoom} is past the engine's limit ({MAX_PX // 2} a cell)")
        scale = zoom / 32
        if w <= per and h <= per:
            self.screenshot(path, x0 + w / 2, y0 + h / 2, w * zoom, h * zoom, scale, surface)
            return 1
        try:
            from PIL import Image
        except ImportError as exc:
            raise ViewerError(f"the Pillow package is not installed, which joins a picture "
                              f"drawn in tiles ({exc})")
        Image.MAX_IMAGE_PIXELS = None
        out = Image.new("RGBA", (w * zoom, h * zoom))
        piece = self.dir / "piece.png"
        n = 0
        for ty in range(y0, y1 + 1, per):
            for tx in range(x0, x1 + 1, per):
                pw, ph = min(per, x1 + 1 - tx), min(per, y1 + 1 - ty)
                if piece.exists():
                    piece.unlink()
                self.screenshot(piece, tx + pw / 2, ty + ph / 2, pw * zoom, ph * zoom, scale, surface)
                with Image.open(piece) as im:
                    out.paste(im.convert("RGBA"), ((tx - x0) * zoom, (ty - y0) * zoom))
                n += 1
        piece.unlink()
        if str(path).lower().endswith((".jpg", ".jpeg")):
            out = out.convert("RGB")
        out.save(path)
        return n

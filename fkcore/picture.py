"""fkcore.picture: a layout drawn as the game draws it (SPEC section 14, V1 to V9).

    pic = picture(layout, "out/picture.png", cat, box=None, zoom=64, terrain=None)

``layout`` is a ``fkp.Layout``, a composed ``compose.Surface``, or a path: a ``.fkp`` file or
a game folder with a written layout (``togame.read``). The picture is drawn in the viewer
(``fkview``), a private game started on the first call and kept running between pictures; it
stops after ``FK_VIEW_IDLE`` seconds without one (default 600) or on :func:`stop`.

- Every entity stands on its own cell: cell ``(x, y)`` is game tile ``(x, y)`` (G7), the
  blueprint is built where ``apply._anchor`` says, and the box drawn is a box of cells.
- ``box``: the cells shown, first and last (default: the layout's cells grown by ``MARGIN``).
  ``zoom``: pixels a cell (default 64, the sprites' own resolution). Both are whole numbers.
- ``terrain``: a ``terrain.Terrain`` or the ``read_terrain`` step's ``Ground``: its water,
  other blocking tiles, ore and cliffs are laid before the build, its trees, rocks and nests
  after it where nothing built stands; everything else is open ground (``ground``).
- ``items``: ``"full"`` (default) draws every net's belts full of the net's items, each lane
  with what the design puts on it (``net=A|B``: A left, B right), and its pipes full of its
  fluid; ``"none"`` draws them empty. The items come from ``nets`` (a netlist, or {net:
  [items]}), else from the source beside a layout file (``<name>.fk``, else ``design.fk``), else
  a game folder's modules (``look.net_items``).
- A picture larger than the game draws at once is drawn in pieces and joined (V6).
- When the viewer cannot start or draw, the result says why (``unavailable``) and no file is
  written (V8). A misuse (a fractional box, no entities) raises ``ValueError``.

A picture is a report (V9): nothing reads it back. This module is stdlib only; the viewer's
own process needs the ``frida`` package.
"""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
from dataclasses import dataclass, field

from . import apply as applymod
from . import codec, compose, fkp as fkpmod

ITEMS = ("full", "none")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ZOOM = 64
MARGIN = 2
GROUND = "landfill"
CREATE_NO_WINDOW = 0x08000000
CREATE_NEW_PROCESS_GROUP = 0x00000200


def _port():
    return int(os.environ.get("FK_VIEW_PORT", "7731"))


def _folder():
    p = _port()
    return os.path.join(ROOT, "out", "viewer" if p == 7731 else f"viewer-{p}")


def _exe():
    return os.environ.get("FK_LAPTOP_FACTORIO",
                          r"C:\Program Files (x86)\Steam\steamapps\common\Factorio\bin\x64\factorio.exe")


@dataclass
class Picture:
    """``fk picture``'s result (V1). ``unavailable``: why nothing was drawn (V8)."""
    path: str | None
    size: tuple | None              # (width, height) in pixels
    box: tuple | None               # the cells shown: (x0, y0, x1, y1), first and last
    zoom: int                       # pixels a cell
    pieces: int = 0                 # engine drawings joined into the picture (V6)
    entities: int = 0               # the layout's entities
    built: int = 0                  # entities the viewer built
    refused: list = field(default_factory=list)     # "name at x,y" the game would not build
    modules: int = 0                # module (and other item) requests put in their slots
    modules_missed: int = 0         # requests with no slot to go to
    painted: int = 0                # carriers drawn full of their nets' items (V4)
    unpainted: int = 0              # carriers on a net whose items are not known
    items_note: str | None = None   # why nets were drawn empty, when they were
    nature: int = 0                 # trees, rocks and nests laid from the terrain (V3)
    nature_cleared: int = 0         # those left out where the layout builds
    unavailable: str | None = None
    seconds: float = 0.0

    @property
    def ok(self):
        return self.unavailable is None

    def lines(self):
        if not self.ok:
            return [f"picture: nothing drawn: {self.unavailable}"]
        x0, y0, x1, y1 = self.box
        out = [f"picture: {self.path}",
               f"  {self.size[0]}x{self.size[1]} px, cells {x0},{y0} to {x1},{y1} at zoom "
               f"{self.zoom}" + (f", drawn in {self.pieces} pieces" if self.pieces > 1 else "")
               + f", {self.seconds:.1f} s",
               f"  built {self.built} of {self.entities} entities, {self.modules} modules"
               + (f" ({self.modules_missed} with no slot)" if self.modules_missed else ""),
               f"  nets: {self.painted} carriers drawn full"
               + (f", {self.unpainted} empty (items not known)" if self.unpainted else "")
               + (f" ({self.items_note})" if self.items_note else "")]
        if self.nature or self.nature_cleared:
            out.append(f"  terrain: {self.nature} trees, rocks and nests"
                       + (f", {self.nature_cleared} cleared by the build"
                          if self.nature_cleared else ""))
        out += [f"  refused: {r}" for r in self.refused[:20]]
        if len(self.refused) > 20:
            out.append(f"  refused: {len(self.refused) - 20} more")
        return out


# ---- the layout as a blueprint ---------------------------------------------------------

def _load(layout, cat):
    """A path -> (Layout or composed Surface, ground or None, {net: items} or None, note)."""
    if not isinstance(layout, str):
        return layout, None, None, None
    if os.path.isdir(layout):
        from . import togame
        g = togame.read(layout, cat, echo=lambda *a, **k: None)
        return g.composed, getattr(g, "ground", None), dict(g.net_items or {}), None
    lay = fkpmod.load(layout)
    items, note = _source_items(layout, lay, cat)
    return lay, None, items, note


def _source_items(path, lay, cat):
    """({net: items}, None) from the source beside a layout file, or (None, why not)."""
    from .elaborate import ElabError, elaborate_file
    from .lang import FkSyntaxError
    folder, stem = os.path.dirname(path), os.path.splitext(os.path.basename(path))[0]
    for name in (stem, "design"):
        src = os.path.join(folder, f"{name}.fk")
        if os.path.exists(src):
            try:
                flat = elaborate_file(src, cat, name=name, layout=lay)
            except (FkSyntaxError, ElabError, OSError, fkpmod.FkpError) as exc:
                return None, f"{os.path.basename(src)} did not elaborate: {exc}"
            return {n: list(net.items) for n, net in flat.nets.items()}, None
    return None, f"no {stem}.fk or design.fk beside {os.path.basename(path)}"


def _net_items(nets):
    """A netlist (``.nets``), {net: Net} or {net: [items]} -> {net: [items]}."""
    nets = getattr(nets, "nets", nets)
    return {n: list(getattr(v, "items", v)) for n, v in nets.items()}


def carriers(rows, items_of, plot_of=None):
    """[(game x, game y, name, left items, right items)] of the rows on a net, and how many
    are on nets whose items are not known. ``net=A|B``: A's items on the left lane, B's on the
    right; ``net=A`` or ``A+B``: the items on both lanes. ``plot_of``: a composed surface's
    {row key: factory}, whose nets are named ``<factory>/<net>`` in ``items_of``."""
    out, unknown = [], 0
    for r in rows:
        net = (r.get("attrs") or {}).get("net")
        if not net:
            continue
        plot = (plot_of or {}).get(r.get("src"))

        def of(names):
            got = []
            for n in names:
                got += items_of.get(f"{plot}/{n}", ()) if plot and f"{plot}/{n}" in items_of \
                    else items_of.get(n, ())
            return got
        lanes = fkpmod.net_lanes(net)
        if lanes:
            left, right = of(lanes["L"]), of(lanes["R"])
        else:
            left = right = of(fkpmod.net_names(net))
        if not left and not right:
            unknown += 1
            continue
        out.append((r["x"], r["y"], r["name"], left, right))
    return out, unknown


def blueprint_of(layout, cat):
    """(blueprint string, codec rows) of a Layout or a composed Surface, wires included."""
    if isinstance(layout, compose.Surface):
        rows = applymod.scope_rows(layout, cat=cat)
        if not rows:
            return None, rows
        return applymod.paste_blueprint(rows, layout, cat,
                                        poles=applymod.design_poles(layout, cat)), rows
    if isinstance(layout, fkpmod.Layout):
        rows = codec.rows_of(layout, cat)
        if not rows:
            return None, rows
        return codec.fkp_to_blueprint(layout, cat), rows
    raise ValueError(f"picture: {type(layout).__name__} is not a layout")


def _whole(v, what):
    """SPEC G23: a fraction given where a cell or a zoom is expected is an error."""
    if isinstance(v, bool) or not isinstance(v, int):
        if isinstance(v, float) and v == int(v):
            raise ValueError(f"picture: {what} {v!r} is a fraction's type; give a whole number")
        raise ValueError(f"picture: {what} must be a whole number, not {v!r}")
    return v


def _terrain_payload(terrain, area):
    """What the viewer lays from a terrain inside ``area`` (a box of cells)."""
    t = getattr(terrain, "terrain", terrain)
    if t is None:
        return None
    x0, y0, x1, y1 = area

    def inside(x, y):
        return x0 <= x <= x1 and y0 <= y <= y1
    return {
        "water": sorted([x, y] for x, y in getattr(t, "water", ()) if inside(x, y)),
        "other": sorted([x, y] for x, y in getattr(t, "other", ()) if inside(x, y)),
        "resources": {name: sorted([x, y, int(a)] for (x, y), a in tiles.items() if inside(x, y))
                      for name, tiles in getattr(t, "resources", {}).items()},
        "cliffs": [{"name": c.name, "x": c.x, "y": c.y, "orientation": c.orientation}
                   for c in getattr(t, "cliffs", ()) if inside(int(c.x // 1), int(c.y // 1))],
        # trees and rocks, nests and worms: game positions as read
        "removable": {name: [[x, y] for x, y in r["at"] if inside(int(x // 1), int(y // 1))]
                      for name, r in getattr(t, "removable", {}).items()},
        "enemies": {name: [[x, y] for x, y in at if inside(int(x // 1), int(y // 1))]
                    for name, at in getattr(t, "enemies_at", {}).items()},
    }


# ---- the call --------------------------------------------------------------------------

def picture(layout, path, cat=None, *, box=None, zoom=ZOOM, terrain=None,
            ground=GROUND, items="full", nets=None) -> Picture:
    """Draw ``layout`` as the game draws it into ``path`` (``.png`` or ``.jpg``). SPEC V1."""
    t0 = time.time()
    if cat is None:
        from .catalog import Catalog
        cat = Catalog.load()
    zoom = _whole(zoom, "zoom")
    if zoom < 1:
        raise ValueError(f"picture: zoom {zoom} is below 1 pixel a cell")
    if items not in ITEMS:
        raise ValueError(f"picture: items is one of {', '.join(ITEMS)}, not {items!r}")
    layout, found_ground, found_items, items_note = _load(layout, cat)
    terrain = terrain if terrain is not None else found_ground
    bp, rows = blueprint_of(layout, cat)
    if not rows:
        raise ValueError("picture: the layout has no entities to draw")
    extent = applymod.scope_area(rows, cat, margin=0)
    if box is None:
        box = (extent[0] - MARGIN, extent[1] - MARGIN, extent[2] + MARGIN, extent[3] + MARGIN)
    box = tuple(_whole(v, "box") for v in box)
    if len(box) != 4 or box[2] < box[0] or box[3] < box[1]:
        raise ValueError(f"picture: box {box} is not first and last cells")
    path = os.path.abspath(path)
    size = ((box[2] - box[0] + 1) * zoom, (box[3] - box[1] + 1) * zoom)
    pic = Picture(None, None, box, zoom, entities=len(rows))
    paint = []
    if items == "full":
        items_of = _net_items(nets) if nets is not None else found_items
        if items_of is None:
            items_of = {}
            pic.items_note = items_note or "no netlist given"
        plot_of = ({k: e.plot for k, e in layout.entities.items()}
                   if isinstance(layout, compose.Surface) else None)
        paint, pic.unpainted = carriers(rows, items_of, plot_of)
    why = _viewer()
    if why:
        pic.unavailable, pic.seconds = why, time.time() - t0
        return pic
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if os.path.exists(path):
        os.remove(path)
    area = (min(box[0], extent[0]) - 8, min(box[1], extent[1]) - 8,
            max(box[2], extent[2]) + 8, max(box[3], extent[3]) + 8)
    r = _request({"op": "picture", "bp": bp, "anchor": list(applymod._anchor(rows, cat)),
                  "extent": list(extent), "box": list(box), "zoom": zoom, "path": path,
                  "terrain": _terrain_payload(terrain, area), "ground": ground,
                  "paint": paint}, timeout=3600)
    pic.seconds = time.time() - t0
    if not r["ok"]:
        if r.get("viewer"):
            pic.unavailable = r["error"]
            return pic
        raise RuntimeError(f"the viewer failed: {r['error']}\n{r.get('trace', '')}")
    v = r["value"]
    pic.path, pic.size, pic.pieces = path, size, v["tiles"]
    b = v["built"]
    pic.built, pic.refused = b["built"], list(b["refused"])
    pic.modules, pic.modules_missed = b.get("modules", 0), b.get("modules_missed", 0)
    pic.painted = v.get("painted", 0)
    pic.nature = v.get("nature", {}).get("placed", 0)
    pic.nature_cleared = v.get("nature", {}).get("skipped", 0)
    return pic


def viewer_state():
    """What the running viewer holds: {entities, tick, paused} (SPEC V2, V4), or None."""
    r = _try({"op": "state"}, timeout=60)
    return r["value"] if r and r["ok"] else None


def stop():
    """Stop the running viewer, if there is one. Returns whether one was running."""
    r = _try({"op": "stop"}, timeout=10)
    if not r:
        return False
    for _ in range(100):
        if _try({"op": "status"}, timeout=1) is None:
            break
        time.sleep(0.2)
    return True


# ---- the viewer process ----------------------------------------------------------------

def _fingerprint():
    sys.path.insert(0, ROOT) if ROOT not in sys.path else None
    from fkview import source_fingerprint
    return source_fingerprint()


def _request(req, timeout):
    with socket.create_connection(("127.0.0.1", _port()), timeout=timeout) as s:
        s.sendall((json.dumps(req) + "\n").encode())
        buf = b""
        while not buf.endswith(b"\n"):
            chunk = s.recv(1 << 16)
            if not chunk:
                break
            buf += chunk
    return json.loads(buf)


def _try(req, timeout):
    try:
        return _request(req, timeout)
    except (OSError, ValueError):
        return None


def _state(folder):
    try:
        with open(os.path.join(folder, "state.json"), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def _alive(pid):
    """Whether process ``pid`` still runs."""
    if not pid:
        return False
    if os.name == "nt":
        import ctypes
        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x1000, False, int(pid))        # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        code = ctypes.c_ulong()
        ok = k.GetExitCodeProcess(h, ctypes.byref(code))
        k.CloseHandle(h)
        return bool(ok) and code.value == 259             # STILL_ACTIVE
    try:
        os.kill(int(pid), 0)
        return True
    except OSError:
        return False


def _dead_start(folder):
    """12-12: a start whose viewer process is gone (its starter was killed mid-start: a test job
    at its timeout) left ``state.json`` at ``starting``; its lock is stale at once, not after 600
    s, and nobody waits for it."""
    s = _state(folder)
    return s.get("state") == "starting" and not _alive(s.get("pid"))


def _viewer():
    """None when a viewer running this code answers (started if need be), else why not."""
    st = _try({"op": "status"}, timeout=5)
    if st and st["ok"] and st["value"].get("source") == _fingerprint() and st["value"]["alive"]:
        return None
    if st:
        stop()
    exe = _exe()
    if not os.path.exists(exe):
        return f"the game is not installed at {exe}"
    folder = _folder()
    os.makedirs(folder, exist_ok=True)
    lock = os.path.join(folder, "start.lock")
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.close(fd)
        mine = True
    except FileExistsError:
        # a stale lock is taken over: an old one, or one whose start's viewer is gone
        mine = time.time() - os.path.getmtime(lock) > 600 or _dead_start(folder)
        if mine:
            os.utime(lock)
    try:
        proc = None
        if mine:
            state = os.path.join(folder, "state.json")
            if os.path.exists(state):
                os.remove(state)
            log = open(os.path.join(folder, "server.log"), "w", encoding="utf-8")
            proc = subprocess.Popen(
                [sys.executable, "-m", "fkview.server", "--folder", folder, "--port", str(_port()),
                 "--idle", os.environ.get("FK_VIEW_IDLE", "600"), "--exe", exe],
                cwd=ROOT, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                creationflags=CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP, close_fds=True)
            log.close()
        t0 = time.time()
        while time.time() - t0 < 600:
            s = _state(folder)
            if s.get("state") == "serving":
                if proc is not None:
                    proc.returncode = 0     # the viewer outlives this call on purpose
                return None
            if s.get("state") == "unavailable":
                return s.get("reason", "the viewer could not start")
            if proc is None and _dead_start(folder):
                return "the viewer another process was starting is gone (try again)"
            if proc is not None and proc.poll() is not None:
                tail = open(os.path.join(folder, "server.log"), encoding="utf-8",
                            errors="replace").read()[-800:]
                return f"the viewer exited ({proc.returncode}): {tail.strip()}"
            time.sleep(0.5)
        return "the viewer did not start in 600 s"
    finally:
        if mine and os.path.exists(lock):
            os.remove(lock)

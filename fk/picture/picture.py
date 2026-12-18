"""``fk picture LAYOUT`` and the ``picture`` call (V1, V3-V9).

The picture shows every entity of the layout at its origin cell and direction, with the
attributes the game draws (recipe, filters, wires, modules), on open ground; with a terrain
file the ground is the terrain file's, and a tree, rock or nest where the layout builds is left
out (V3). No time passes: every net's belts are drawn full of the net's items, each lane with
the items the design puts on it, and its pipes full of its fluid, unless the player asks for
empty nets; where a net's items are not known its carriers are drawn empty and the result says
how many (V4). A picture larger than the game draws in one piece (16384 pixels a side) is drawn
in tiles and joined; the zoom is never lowered without the player asking (V6).
"""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
from dataclasses import dataclass

from ..game import server as _server
from ..geom import boundary
from ..geom.cells import north_box
from ..report import Finding, Misuse, Result

__all__ = ["Picture", "picture", "lane_items", "viewer_state", "stop", "MAX_SIDE",
           "DEFAULT_ZOOM", "DEFAULT_MARGIN"]

MAX_SIDE = 16384        # V6
DEFAULT_ZOOM = 64       # V5: pixels per cell, the sprites' own resolution
DEFAULT_MARGIN = 2      # V5
GROUND = "landfill"     # the open ground of V3
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CREATE_NO_WINDOW = 0x08000000
CREATE_NEW_PROCESS_GROUP = 0x00000200
STEAM_EXE = _server.STEAM_EXE


@dataclass(frozen=True)
class Picture(Result):
    """What the call returns (V1). ``drawn`` is False when the viewer could not start or draw,
    with the reason in ``why`` (V8)."""
    drawn: bool = False
    path: str = ""
    size: tuple = (0, 0)            # pixels
    box: tuple = (0, 0, 0, 0)       # the cells shown (G5)
    zoom: int = DEFAULT_ZOOM
    empty_carriers: int = 0         # carriers drawn empty because their net's items are not known (V4)
    why: str = ""
    pieces: int = 0                 # engine drawings joined into the picture (V6)
    entities: int = 0               # the layout's entities
    built: int = 0                  # entities the viewer built
    refused: tuple = ()             # "name at x,y" the game would not build
    painted: int = 0                # carriers drawn full of their nets' items (V4)
    nature: int = 0                 # trees, rocks and nests placed from the terrain (V3)
    nature_cleared: int = 0         # those left out where the layout builds (V3)


# -- what each lane holds (V4) --------------------------------------------------------------------

def _net_items(design) -> dict:
    """{net path: items} of a design: what its connections say they carry (N1), else what their
    ports say."""
    out = {}
    for path, net in design.nets.items():
        items = []
        for c in net.connections:
            for it in c.items or getattr(design.ports.get(c.port), "items", ()) or ():
                if it not in items:
                    items.append(it)
        out[path] = tuple(items)
    return out


def _net_names(attr: str) -> tuple:
    """A carrier's ``net`` attribute: ``a`` (both lanes), ``a+b`` (both lanes, two nets) or
    ``a|b`` (a on the left lane, b on the right)."""
    if "|" in attr:
        left, right = attr.split("|", 1)
        return tuple(left.split("+")), tuple(right.split("+"))
    both = tuple(attr.split("+"))
    return both, both


def _items_of(nets: dict, name: str) -> tuple:
    if name in nets:
        return nets[name]
    tail = [p for p in nets if p.endswith("/" + name)]
    return nets[tail[0]] if len(tail) == 1 else ()


def lane_items(layout, design=None) -> dict:
    """{carrier key: (left items, right items)} for V4: what the design puts on each lane.

    A carrier is an entity with a ``net`` attribute. The nets' items are the items of their
    connections in the design; ``a|b`` puts a's on the left lane and b's on the right, anything
    else puts the net's on both. A carrier of a net whose items are not known is left out (the
    picture counts it)."""
    # until fk.judge.lanes.contents exists: derived from each carrier's net attr and the design's
    # nets' connection items (a lane that only a join or a side-load fills is not followed)
    if design is None:
        return {}
    nets = _net_items(design)
    out = {}
    for key, e in layout.entities.items():
        attr = e.attr("net")
        if not attr:
            continue
        left_nets, right_nets = _net_names(attr)
        left = tuple(dict.fromkeys(it for n in left_nets for it in _items_of(nets, n)))
        right = tuple(dict.fromkeys(it for n in right_nets for it in _items_of(nets, n)))
        if left or right:
            out[key] = (left, right)
    return out


# -- the layout as the viewer takes it -------------------------------------------------------------

def _whole(v, what):
    """G23: a fraction given where a cell or a zoom is expected is a misuse."""
    if isinstance(v, bool) or not isinstance(v, int):
        raise Misuse(f"picture: {what} must be a whole number, not {v!r}")
    return v


def _anchor(extent) -> tuple:
    """Where the viewer builds the blueprint so every entity lands on its own cell: the game
    centres a blueprint on the cursor, as an entity as big as the box of its cells."""
    w, h = extent[2] - extent[0] + 1, extent[3] - extent[1] + 1
    low = north_box((w, h))
    return boundary.to_game((extent[0] - low[0], extent[1] - low[1]), (w, h))


def _terrain_payload(terrain, area):
    """What the viewer places from a ``fk.terrain.Terrain`` inside ``area`` (a box of cells)."""
    if terrain is None:
        return None
    x0, y0, x1, y1 = area

    def inside(c):
        return x0 <= c[0] <= x1 and y0 <= c[1] <= y1

    def cells(group):
        return {n: sorted(c for c in at if inside(c)) for n, at in group.items()}
    return {
        "blocked": cells(terrain.blocked),
        "resources": {n: sorted([x, y, int(a)] for (x, y), a in rows.items() if inside((x, y)))
                      for n, rows in terrain.resources.items()},
        "cliffs": sorted(c for c in terrain.cliffs if inside(c)),
        "trees": sorted(c for c in terrain.trees if inside(c)),
        "rocks": cells(terrain.rocks),
        "nests": cells(terrain.nests),
    }


def _blueprint(layout, catalog) -> str:
    from ..layout import blueprint
    bp = blueprint.to_blueprint(layout, catalog)
    if "blueprint" not in bp:
        bp = {"blueprint": bp}
    return blueprint.encode(bp)


# -- the call --------------------------------------------------------------------------------------

def picture(layout, path: str, *, design=None, box=None, zoom: int = DEFAULT_ZOOM,
            margin: int = DEFAULT_MARGIN, terrain=None, empty: bool = False,
            catalog=None, factorio: str | None = None) -> Picture:
    """Draw a layout and write an image file (``.png`` or ``.jpg``).

    ``box``: the cells to show, first and last (default: the layout's box plus ``margin``, V5).
    ``design``: the ``fk.design.model.Design`` whose nets say what each lane holds (V4).
    ``terrain``: a ``fk.terrain.Terrain`` for the ground (V3). ``empty``: draw the nets empty
    (V4). ``factorio``: the game's executable (default: env ``FK_FACTORIO``). A build script may
    call this between steps on any layout it holds (V7); it never raises because the viewer
    cannot start (V8, B16): the result has ``drawn=False`` and the reason in ``why``.
    """
    # TEST: V1 the call returns path, pixel size, box of cells and zoom
    # TEST: V3 every entity is at its origin cell and direction; terrain is drawn; cleared trees are left out
    # TEST: V4 belts are full of the net's items lane by lane; nothing moves; unknown nets are counted
    # TEST: V5 the defaults are the layout's box plus 2 cells and 64 pixels per cell
    # TEST: V6 a picture over 16384 pixels a side is tiled and joined at the asked zoom
    # TEST: V7 calling picture between steps changes no step's result
    # TEST: V8 with no game installed the call returns drawn=False and a reason
    # TEST: V9 the step wrapper does not save pictures
    t0 = time.time()
    if catalog is None:
        from ..facts import catalog as _catalog
        catalog = _catalog.Catalog.load()
    zoom = _whole(zoom, "zoom")
    margin = _whole(margin, "margin")
    if zoom < 1:
        raise Misuse(f"picture: zoom {zoom} is below 1 pixel a cell")
    extent = layout.box(catalog)
    if extent is None:
        raise Misuse("picture: the layout has no entities to draw")
    if box is None:
        box = (extent[0] - margin, extent[1] - margin, extent[2] + margin, extent[3] + margin)
    box = tuple(_whole(v, "box") for v in box)
    if len(box) != 4 or box[2] < box[0] or box[3] < box[1]:
        raise Misuse(f"picture: box {box} is not first and last cells")
    path = os.path.abspath(path)
    size = ((box[2] - box[0] + 1) * zoom, (box[3] - box[1] + 1) * zoom)
    fields = dict(box=box, zoom=zoom, size=size, entities=len(layout.entities))

    def out(**more):
        f = {**fields, **more}
        return _result(f, time.time() - t0)

    paint, unknown = [], 0
    if not empty:
        lanes = lane_items(layout, design)
        for key, e in sorted(layout.entities.items()):
            if not e.attr("net"):
                continue
            if key not in lanes:
                unknown += 1
                continue
            gx, gy = boundary.to_game(layout.xy(e), catalog.size(e.name), layout.dir(e))
            paint.append([gx, gy, e.name, list(lanes[key][0]), list(lanes[key][1])])
    fields["empty_carriers"] = unknown
    why = _viewer(factorio)
    if why:
        return out(why=why)
    try:
        bp = _blueprint(layout, catalog)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if os.path.exists(path):
            os.remove(path)
        area = (min(box[0], extent[0]) - 8, min(box[1], extent[1]) - 8,
                max(box[2], extent[2]) + 8, max(box[3], extent[3]) + 8)
        r = _request({"op": "picture", "bp": bp, "anchor": list(_anchor(extent)),
                      "extent": list(extent), "box": list(box), "zoom": zoom, "path": path,
                      "terrain": _terrain_payload(terrain, area), "ground": GROUND,
                      "paint": paint}, timeout=3600)
    except (OSError, ValueError) as exc:
        return out(why=f"the viewer did not answer: {exc}")
    if not r["ok"]:
        return out(why=r["error"] if r.get("viewer") else f"the viewer failed: {r['error']}")
    v = r["value"]
    b = v["built"]
    return out(drawn=True, path=path, pieces=v["tiles"], built=b["built"],
               refused=tuple(b["refused"]), painted=v.get("painted", 0),
               nature=v.get("nature", {}).get("placed", 0),
               nature_cleared=v.get("nature", {}).get("skipped", 0))


def _result(f: dict, seconds: float) -> Picture:
    drawn = f.get("drawn", False)
    f = dict(f)
    size = f.pop("size")
    if not drawn:
        f.update(path="", size=(0, 0))
    else:
        f["size"] = size
    f["drawn"] = drawn
    pic = Picture(**f)
    x0, y0, x1, y1 = pic.box
    if not drawn:
        lines = (f"picture: nothing drawn: {pic.why}",)
    else:
        lines = (f"picture: {pic.path}",
                 f"  {pic.size[0]}x{pic.size[1]} px, cells {x0},{y0} to {x1},{y1} at zoom {pic.zoom}"
                 + (f", drawn in {pic.pieces} pieces" if pic.pieces > 1 else "")
                 + f", {seconds:.1f} s",
                 f"  built {pic.built} of {pic.entities} entities",
                 f"  nets: {pic.painted} carriers drawn full"
                 + (f", {pic.empty_carriers} empty (items not known)" if pic.empty_carriers else ""))
        if pic.nature or pic.nature_cleared:
            lines += (f"  terrain: {pic.nature} trees, rocks and nests"
                      + (f", {pic.nature_cleared} cleared by the build" if pic.nature_cleared else ""),)
        lines += tuple(f"  refused: {r}" for r in pic.refused[:20])
    findings = tuple(Finding("refused", r.rsplit(" at ", 1)[-1], f"the game would not build {r}")
                     for r in pic.refused)
    import dataclasses
    return dataclasses.replace(pic, lines=lines, findings=findings)


def viewer_state():
    """What the running viewer holds: {entities, tick, paused} (V2, V4), or None."""
    r = _try({"op": "state"}, timeout=60)
    return r["value"] if r and r["ok"] else None


def stop() -> bool:
    """Stop the running viewer, if there is one this toolkit started in its folder (``_ours``):
    a viewer another process started on the port is never stopped. Returns whether one was
    running and stopped."""
    if not _ours(_try({"op": "status"}, timeout=5)):
        return False
    r = _try({"op": "stop"}, timeout=10)
    if not r:
        return False
    for _ in range(100):
        if _try({"op": "status"}, timeout=1) is None:
            break
        time.sleep(0.2)
    return True


# -- the viewer process ----------------------------------------------------------------------------

def _port() -> int:
    return int(os.environ.get("FK_VIEW_PORT", "7731"))


def _folder() -> str:
    """The viewer's folder, its game's write-data with it: ``FK_VIEW_FOLDER``, else
    ``viewer-PORT`` under the project's ``.game`` folder, where every private game keeps its
    write-data (``fk.game.server.game_root``, as the planner's and the oracle's games do)."""
    # TEST: V1 the default folder is under C:\fk\.game (tests/test_picture_p28_viewer.py)
    p = _port()
    return os.environ.get("FK_VIEW_FOLDER") or os.path.join(_server.game_root(), f"viewer-{p}")


def _ours(st) -> bool:
    """Whether ``st`` (a status reply on the port) is from the viewer this toolkit started in
    ``_folder()``: the pid it answers with is the one its ``state.json`` names. A viewer another
    process started (another folder, or no state here) is never reused or stopped."""
    if not st or not st.get("ok"):
        return False
    pid = _state(_folder()).get("pid")
    return bool(pid) and st["value"].get("pid") == pid


def _exe(factorio) -> str:
    return _server.default_factorio(factorio) or STEAM_EXE


def _fingerprint() -> str:
    from .viewer import source_fingerprint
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


_alive = _server.alive


def _dead_start(folder) -> bool:
    """A start whose viewer process is gone (its starter was killed mid-start) left
    ``state.json`` at ``starting``: its lock is stale at once and nobody waits for it."""
    s = _state(folder)
    return s.get("state") == "starting" and not _alive(s.get("pid"))


def _viewer(factorio=None):
    """None when a viewer running this code answers (started if need be), else why not (V8).
    Nothing is started when the game's executable is not there."""
    exe = _exe(factorio)
    st = _try({"op": "status"}, timeout=5)
    if st and not _ours(st):
        # TEST: V8 a viewer this toolkit did not start answers on the port: not used, not stopped
        who = st.get("value", {}).get("pid") if isinstance(st.get("value"), dict) else None
        return (f"port {_port()} answers for a viewer this toolkit did not start in "
                f"{_folder()} (pid {who}): set FK_VIEW_PORT to a free port")
    if st and st["ok"] and st["value"].get("source") == _fingerprint() and st["value"]["alive"]:
        return None
    if st:
        stop()
    if not os.path.exists(exe):
        return f"the game is not installed at {exe}"
    folder = _folder()
    try:
        os.makedirs(folder, exist_ok=True)
        return _start(folder, exe)
    except OSError as exc:
        return f"the viewer could not be started: {exc}"


def _start(folder, exe):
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
            flags = (CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP) if os.name == "nt" else 0
            proc = subprocess.Popen(
                [sys.executable, "-m", "fk.picture.viewer.server", "--folder", folder,
                 "--port", str(_port()), "--idle", os.environ.get("FK_VIEW_IDLE", "600"),
                 "--exe", exe],
                cwd=ROOT, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                creationflags=flags, close_fds=True)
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
                with open(os.path.join(folder, "server.log"), encoding="utf-8",
                          errors="replace") as fh:
                    tail = fh.read()[-800:]
                return f"the viewer exited ({proc.returncode}): {tail.strip()}"
            time.sleep(0.5)
        return "the viewer did not start in 600 s"
    finally:
        if mine and os.path.exists(lock):
            os.remove(lock)

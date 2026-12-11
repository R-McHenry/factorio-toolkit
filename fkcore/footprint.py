r"""fkcore.footprint: the footprint, one tile mask a player can see, make and route with
(PLAN-FOOTPRINT, wave 1).

A **footprint** is a set of surface tiles: where something is, or where something may go. In
memory it is a :class:`fkcore.frame.Frame` (run-length rows, immutable, with ``|``, ``&``, ``-``,
``grow``, ``shrink``, ``complement``). Its coordinates are surface tiles, the ones ``fk look`` and
``--area`` use: a tile is (floor x, floor y), y grows south, a box is ``X0,Y0,X1,Y1``, its first
and last cells. A consumer that works in a factory frame (the route step) maps the tiles with
``terrain.to_frame``, as it does the terrain.

**The file** (``NAME.fp.json``, saved under the game folder's ``footprints\``)::

    {"fk_footprint": 2, "name": "coal-corridor", "surface": "nauvis",
     "made": "net:coal^2 - water", "box": [x0, y0, x1, y1], "area": 380,
     "runs": [[y, x0, x1], ...],                  a row and its first and last columns
     "art": ["####....", ...]}                    rows from box y0, columns from box x0

``runs`` is the truth (a file marked ``1`` holds runs with the last column left out, and
reading its runs is an error that says to make it again); ``art`` is written beside it when the box is at most :data:`ART_MAX`
tiles each way, so a plain read shows the shape. The reader takes any one of ``runs``, ``tiles``
(``[[x, y]]``), ``boxes`` (``[[x0, y0, x1, y1]]``, first and last cells, unioned), ``shape`` (a polygon, the ``.fk``
``shape`` rule) or ``art`` with ``at: [x, y]``, so a hand-written footprint can be a few boxes or
a drawing. ``made`` is the expression that made it (``fk fp NAME --remake`` evaluates it again).

**The expression** names a footprint wherever one is taken (``fk fp``, ``route --avoid``,
``route --within``). Atoms combine left to right with ``+`` (union), ``-`` (minus) and ``&``
(overlap), each written with spaces round it; ``atom^N`` grows an atom by N tiles (``^-N``
shrinks it) and parentheses group: ``"(net:coal + net:iron)^1 - water"``. The atoms are in
:data:`ATOMS`. Patterns take ``*`` and ``?`` (``net:mall/*``).

Pure, stdlib only, except the ``live`` atoms (the game link) and the PNG (``fkcore.png``).
"""
from __future__ import annotations

import fnmatch
import json
import os
import re

from . import cells
from .frame import Frame, ShapeError

__all__ = ["FootprintError", "ATOMS", "ART_MAX", "Sources", "evaluate", "parse", "load",
           "save", "to_dict", "from_dict", "path_for", "render_text", "render_png", "auto_zoom",
           "summary", "pieces"]

ART_MAX = 120
ZOOMS = (1, 2, 4, 8, 16, 32)
TEXT_W, TEXT_H = 160, 100           # the text picture's cells at most, for the automatic zoom
DIR = "footprints"

#: atom -> what it holds (the help text and the docs' table)
ATOMS = {
    "NAME / file.fp.json": "a saved footprint (footprints/NAME.fp.json)",
    "box:X0,Y0,X1,Y1": "a rectangle",
    "tiles:X,Y;X,Y": "single tiles",
    "net:[FACTORY/]NET": "every entity of the net: belts, pipes, undergrounds, splitters, its inserters",
    "inst:[FACTORY/]PATH": "every entity the instance owns, at any depth",
    "entity:NAME[,NAME]": "every designed entity of those names",
    "plot:FACTORY": "the plot's box",
    "frame:[FACTORY/]PATH": "a module instance's frame as the router reads it (hull, else claim)",
    "claim:... hull:... territory:...": "one source of that frame",
    "design": "every designed entity",
    "water cliffs blocked standing": "the terrain's layers (standing: read-terrain --entities)",
    "ore[:NAME] patch:NAME#k": "ore tiles, all or one resource; one patch",
    "free": "--area (else every plot) minus design minus blocked",
    "live[:NAME,...]": "what stands in the game in --area (the game link)",
}

_BARE = {"design", "water", "cliffs", "blocked", "standing", "ore", "free", "live"}
_KINDS = {"box", "tiles", "net", "inst", "entity", "plot", "frame", "claim", "hull", "territory",
          "ore", "patch", "live", "fp"}


FORM = 2          # the file's form: runs and boxes are first and last cells


class FootprintError(ValueError):
    pass


# -- the file ---------------------------------------------------------------------------------
def to_dict(f, name=None, surface=None, made=None):
    d = {"fk_footprint": FORM, "name": name, "surface": surface, "made": made,
         "box": list(f.box) if f.box else None, "area": f.area,
         "runs": [list(r) for r in f.runs()]}
    if f.box and f.size[0] <= ART_MAX and f.size[1] <= ART_MAX:
        d["art"] = f.rows_text()
    return d


def from_dict(d):
    """A Frame from a footprint object, in any of its forms (module docstring)."""
    if not isinstance(d, dict):
        raise FootprintError("a footprint is a JSON object")
    try:
        if d.get("runs") is not None:
            if d.get("fk_footprint") != FORM:
                raise FootprintError("its runs leave their last column out (it was written "
                                     "before runs were first and last columns): make it again "
                                     "(fk fp NAME --remake)")
            return Frame.from_runs(tuple(r) for r in d["runs"])
        if d.get("tiles") is not None:
            return Frame.from_tiles(tuple(t) for t in d["tiles"])
        if d.get("boxes") is not None:
            out = Frame({})
            for b in d["boxes"]:
                out = out | Frame.from_box(*cells.area(",".join(str(v) for v in b)))
            return out
        if d.get("shape") is not None:
            return Frame.from_polygon([tuple(v) for v in d["shape"]])
        if d.get("art") is not None:
            ax, ay = (d.get("at") or (d.get("box") or [0, 0])[:2])
            rows = {}
            for j, line in enumerate(d["art"]):
                for i, ch in enumerate(line):
                    if ch == "#":
                        rows.setdefault(int(ay) + j, []).append((int(ax) + i, int(ax) + i))
            return Frame(rows)
    except ShapeError as exc:
        raise FootprintError(f"shape: {exc}") from None
    except (TypeError, ValueError) as exc:
        raise FootprintError(f"bad footprint: {exc}") from None
    raise FootprintError("a footprint holds runs, tiles, boxes, shape or art")


def path_for(game, name):
    """The file of footprint ``name``: a path as given (relative to the game folder), else
    ``footprints/NAME.fp.json``."""
    if name.endswith(".json") or os.sep in name or "/" in name:
        return name if os.path.isabs(name) else os.path.join(game or ".", name)
    return os.path.join(game or ".", DIR, f"{name}.fp.json")


def load(path):
    """(Frame, the file's dict)."""
    try:
        with open(path, encoding="utf-8") as fh:
            d = json.load(fh)
    except OSError as exc:
        raise FootprintError(f"no footprint {path}: {exc.strerror}") from None
    except json.JSONDecodeError as exc:
        raise FootprintError(f"{path}: not JSON ({exc})") from None
    return from_dict(d), d


def save(f, path, name=None, surface=None, made=None):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    d = to_dict(f, name, surface, made)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        # one run or art row a line: a diff or a read shows the shape
        fh.write("{" + ",\n ".join(
            f"{json.dumps(k)}: " + (
                "[\n  " + ",\n  ".join(json.dumps(x) for x in v) + "]" if k in ("runs", "art") and v
                else json.dumps(v))
            for k, v in d.items()) + "}\n")
    return d


# -- the sources --------------------------------------------------------------------------------
class Sources:
    """What atoms read, each loaded on first use: the surface file, the composed design (every
    placed factory's .fkp), the terrain file, a factory's netlist (frames), the game (``rcon``,
    for ``live``). ``area`` (a box, its first and last cells) clips ``free`` and ``live``. Tests
    pass ``composed``/``terrain``."""

    def __init__(self, game=None, cat=None, area=None, rcon=None, surface_file=None,
                 composed=None, terrain=None, layouts=None):
        self.game, self.cat, self.area, self.rcon = game, cat, area, rcon
        self._sf, self._s, self._t, self._lays = surface_file, composed, terrain, layouts
        self._flats = {}
        self.used = set()                  # which sources an evaluation read (the summary line)
        self.notes = []                    # atoms that matched nothing

    @property
    def sf(self):
        if self._sf is None:
            from . import surface as surfacemod
            try:
                self._sf = surfacemod.load_game(self.game)
            except surfacemod.SurfaceError as exc:
                raise FootprintError(str(exc)) from None
        return self._sf

    def layouts(self):
        """{factory: its .fkp Layout}, for every placed factory with one."""
        if self._lays is None:
            from . import fkp
            self._lays = {}
            for p in self.sf.places.values():
                path = os.path.join(self.game, f"{p.module}.fkp")
                if os.path.exists(path):
                    lay = fkp.load(path)
                    lay.name = p.factory
                    self._lays[p.factory] = lay
        return self._lays

    @property
    def composed(self):
        if self._s is None:
            from . import compose, fkp, surface as surfacemod
            path = os.path.join(self.game, f"{self.sf.name}.fkp")
            lay = fkp.load(path) if os.path.exists(path) else surfacemod.floorplan(self.sf)
            self._s = compose.compose(lay, self.layouts(), self.cat)
        self.used.add("design")
        return self._s

    @property
    def terrain(self):
        if self._t is None:
            from . import terrain as terrainmod
            name = getattr(self.sf, "terrain", "none") or "none"
            path = os.path.join(self.game, f"{name}.terrain.json")
            if name == "none" or not os.path.exists(path):
                raise FootprintError(f"no terrain: the surface file says terrain {name}"
                                     + ("" if name == "none" else f", and {path} is missing"))
            self._t = terrainmod.load(path)
        self.used.add("terrain")
        return self._t

    def factories(self):
        if self._s is not None and self._sf is None:
            return sorted(self._s.plots)
        return sorted(self.sf.places)

    def split(self, arg):
        """``[FACTORY/]REST`` -> [(factory, rest)]: the factory named first, else every one."""
        head, _, rest = arg.partition("/")
        facs = self.factories()
        if rest and head in facs:
            return [(head, rest)]
        return [(f, arg) for f in facs]

    def flat(self, factory):
        if factory not in self._flats:
            from .elaborate import ElabError, elaborate_file
            from .lang import FkSyntaxError
            p = self.sf.places[factory]
            src = os.path.join(self.game, f"{p.module}.fk")
            try:
                self._flats[factory] = elaborate_file(src, self.cat, name=p.module,
                                                      layout=self.layouts().get(factory))
            except (ElabError, FkSyntaxError, OSError) as exc:
                raise FootprintError(f"{factory}: no netlist ({exc})") from None
        return self._flats[factory]

    def to_surface(self, factory, frame):
        """A factory-frame Frame -> the surface tiles its plot puts it on."""
        from . import terrain as terrainmod
        p = self.sf.places[factory]
        lay = self.layouts().get(factory)
        size = terrainmod.frame_size(p)          # 5.1: the plot's own frame
        if p.rot % 4 == 0:
            return frame.moved(p.x, p.y)
        return Frame.from_tiles(terrainmod.from_frame(t, p, size) for t in frame)


# -- atoms ----------------------------------------------------------------------------------------
def _entities(src, keep):
    s = src.composed
    rows = {}
    for e in s.entities.values():
        if keep(e):
            for x, y in e.tiles:
                rows.setdefault(y, []).append((x, x))
    return Frame(rows)


def _local(e, surface):
    """(factory, key in the factory) of a composed entity key ``surface:factory/key``."""
    rest = e.key.split(":", 1)[-1]
    fac, _, key = rest.partition("/")
    return (fac, key) if e.plot is not None else (None, rest)


def _match(pat, value):
    return value is not None and (fnmatch.fnmatchcase(value, pat))


def _a_net(src, arg):
    pairs = src.split(arg)
    want = {}
    for fac, net in pairs:
        want.setdefault(fac, []).append(net)

    def keep(e):
        if e.net is None:
            return False
        fac = e.plot
        return any(_match(p, e.net) for p in want.get(fac, ()))
    return _entities(src, keep)


def _a_inst(src, arg):
    want = {}
    for fac, path in src.split(arg):
        want.setdefault(fac, []).append(path.rstrip("/"))

    def keep(e):
        fac, key = _local(e, None)
        # a routed carrier is keyed ~NET/...: a net named inside the instance is the instance's
        owner = (key.rsplit("/", 1)[0] if "/" in key else "").lstrip("~")
        for p in want.get(fac, ()):
            if owner == p or owner.startswith(p + "/") or _match(p, owner) \
                    or _match(p + "/*", owner):
                return True
        return False
    return _entities(src, keep)


def _a_entity(src, arg):
    pats = [p for p in arg.split(",") if p]
    return _entities(src, lambda e: any(_match(p, e.name) for p in pats))


def _a_plot(src, arg):
    out = Frame({})
    s = src.composed
    for name, p in s.plots.items():
        if _match(arg, name):
            out = out | Frame.from_box(*p.box())
    return out


def _a_frame(src, arg, which):
    from . import expand, hull as hullmod
    out = Frame({})
    for fac, pat in src.split(arg):
        lay = src.layouts().get(fac)
        if lay is None:
            continue
        flat = src.flat(fac)
        hullmod.bind(flat)
        for path, rec in lay.insts.items():
            if path not in flat.insts or not _match(pat, path):
                continue
            inst = flat.insts[path]
            if which == "frame":
                got = expand.frame_shape_of(flat, lay, path, cat=src.cat)
            elif which == "claim":
                got = expand.claim_shape_of(flat, lay, path, src.cat)
            else:
                if inst.module is None:
                    continue
                own = hullmod.achieved(flat, path) if which == "hull" else \
                    hullmod.assigned(flat, path)
                if own is None:
                    continue
                got = own.placed(rec.transform())
            if got:
                out = out | src.to_surface(fac, got)
    return out


def _a_terrain(src, word, arg=None):
    t = src.terrain
    if word == "water":
        return Frame.from_tiles(t.water)
    if word == "cliffs":
        return Frame.from_tiles(t.cliff_tiles)
    if word == "blocked":
        return Frame.from_tiles(t.blocked)
    if word == "standing":
        return Frame.from_tiles(t.entities)
    if word == "ore":
        names = [n for n in (arg or "").split(",") if n] or list(t.resources)
        rows = {}
        for n in names:
            for x, y in t.resources.get(n, {}):
                rows.setdefault(y, []).append((x, x))
        return Frame(rows)
    if word == "patch":
        res, _, k = (arg or "").partition("#")
        pats = t.patches.get(res) or []
        k = int(k or 1)
        if not 1 <= k <= len(pats):
            raise FootprintError(f"patch:{arg}: {res} has {len(pats)} patches")
        return Frame.from_tiles(pats[k - 1].tiles)
    raise FootprintError(word)


def _a_live(src, arg):
    if src.rcon is None:
        raise FootprintError("live needs the game (fk fp runs it there when an atom says live)")
    if src.area is None:
        raise FootprintError("live needs --area X0,Y0,X1,Y1")
    from . import link
    from .scene import box_tiles
    from .terrain import BLOCK, NOT_OBSTACLES
    pats = [p for p in (arg or "").split(",") if p]
    x0, y0, x1, y1 = src.area
    rows = {}
    for bx in range(x0, x1 + 1, BLOCK):
        for by in range(y0, y1 + 1, BLOCK):
            box = [bx, by, min(bx + BLOCK - 1, x1), min(by + BLOCK - 1, y1)]
            snap = link.snapshot(src.rcon, src.sf.name, box, tag="fp", keep=False)
            for row in snap.get("things") or ():
                if not row.get("box") or row.get("t") in NOT_OBSTACLES and not pats:
                    continue
                if pats and not any(_match(p, row.get("n")) for p in pats):
                    continue
                for x, y in box_tiles(row["box"]):
                    rows.setdefault(y, []).append((x, x))
    src.used.add("live")
    return Frame(rows).overlap(Frame.from_box(*src.area))


def atom(src, text):
    """One atom -> Frame (module docstring, :data:`ATOMS`); one that names something and
    matches nothing adds a note to ``src.notes``."""
    got = _atom(src, text)
    if not got and text.partition(":")[0] in ("net", "inst", "entity", "plot", "frame", "claim",
                                                 "hull", "territory", "ore", "patch"):
        src.notes.append(f"{text} matches nothing (fk status lists the nets, fk explain an "
                         "instance)")
    return got


def _atom(src, text):
    kind, sep, arg = text.partition(":")
    if not sep:
        if text == "design":
            return _entities(src, lambda e: True)
        if text in ("water", "cliffs", "blocked", "standing", "ore"):
            return _a_terrain(src, text)
        if text == "free":
            box = src.area
            base = Frame.from_box(*box) if box else _a_plot(src, "*")
            got = base - _entities(src, lambda e: True)
            try:
                got = got - _a_terrain(src, "blocked")
            except FootprintError:
                pass
            return got
        if text == "live":
            return _a_live(src, "")
        kind, arg = "fp", text
    if kind == "fp":
        f, _d = load(path_for(src.game, arg))
        return f
    if kind == "box":
        try:
            b = cells.area(arg)
        except ValueError:
            raise FootprintError(f"box:{arg}: box:X0,Y0,X1,Y1, its first and last cells") from None
        return Frame.from_box(*b)
    if kind == "tiles":
        try:
            return Frame.from_tiles(tuple(int(float(v)) for v in p.split(","))
                                    for p in arg.split(";") if p)
        except ValueError:
            raise FootprintError(f"tiles:{arg}: tiles:X,Y;X,Y") from None
    if kind == "net":
        return _a_net(src, arg)
    if kind == "inst":
        return _a_inst(src, arg)
    if kind == "entity":
        return _a_entity(src, arg)
    if kind == "plot":
        return _a_plot(src, arg)
    if kind in ("frame", "claim", "hull", "territory"):
        return _a_frame(src, arg, kind)
    if kind in ("ore", "patch"):
        return _a_terrain(src, kind, arg)
    if kind == "live":
        return _a_live(src, arg)
    raise FootprintError(f"{text}: no atom {kind}: (atoms: {', '.join(sorted(_KINDS | _BARE))})")


# -- the expression -------------------------------------------------------------------------------
_TOKEN = re.compile(r"\s*(\(|\)(?:\^-?\d+)?|[+&]|-(?=\s|\(|$)|[^\s()]+)")


def _tokens(text):
    out, i = [], 0
    text = text.strip()
    while i < len(text):
        m = _TOKEN.match(text, i)
        if not m or m.end() == i:
            raise FootprintError(f"can't read {text[i:]!r}")
        out.append(m.group(1))
        i = m.end()
    return out


def parse(text):
    """The expression -> a tree: ("atom", text, grow) | (op, left, right) | ("grow", tree, n)."""
    toks = _tokens(text)
    pos = [0]

    def peek():
        return toks[pos[0]] if pos[0] < len(toks) else None

    def take():
        t = peek()
        pos[0] += 1
        return t

    def term():
        t = take()
        if t is None:
            raise FootprintError(f"{text!r}: ends where a footprint should be")
        if t == "(":
            node = expr()
            close = take()
            if close is None or not close.startswith(")"):
                raise FootprintError(f"{text!r}: a ( without its )")
            if close != ")":
                node = ("grow", node, int(close[2:]))
            return node
        if t in ("+", "-", "&") or t.startswith(")"):
            raise FootprintError(f"{text!r}: {t!r} where a footprint should be")
        name, caret, n = t.rpartition("^")
        if caret and re.fullmatch(r"-?\d+", n):
            return ("grow", ("atom", name), int(n))
        return ("atom", t)

    def expr():
        node = term()
        while peek() in ("+", "-", "&"):
            node = (take(), node, term())
        return node

    tree = expr()
    if peek() is not None:
        raise FootprintError(f"{text!r}: {peek()!r} after a whole footprint (an operator needs "
                             "spaces round it: a - b)")
    return tree


def _eval(src, node):
    kind = node[0]
    if kind == "atom":
        return atom(src, node[1])
    if kind == "grow":
        f = _eval(src, node[1])
        return f.grow(node[2]) if node[2] >= 0 else f.shrink(-node[2])
    a, b = _eval(src, node[1]), _eval(src, node[2])
    return a | b if kind == "+" else a - b if kind == "-" else a & b


def evaluate(text, src):
    """The footprint an expression names, clipped to ``src.area`` when there is one."""
    f = _eval(src, parse(text))
    return f.overlap(Frame.from_box(*src.area)) if src.area is not None else f


def has_live(text):
    return any(n[1] == "live" or n[1].startswith("live:") for n in _atoms(parse(text)))


def _atoms(node):
    if node[0] == "atom":
        yield node
    elif node[0] == "grow":
        yield from _atoms(node[1])
    else:
        yield from _atoms(node[1])
        yield from _atoms(node[2])


# -- reading it -----------------------------------------------------------------------------------
def pieces(f):
    """How many 4-connected pieces the footprint has."""
    seen, n = set(), 0
    tiles = set(f)
    for t in tiles:
        if t in seen:
            continue
        n += 1
        stack = [t]
        seen.add(t)
        while stack:
            x, y = stack.pop()
            for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if q in tiles and q not in seen:
                    seen.add(q)
                    stack.append(q)
    return n


def summary(label, f):
    if not f:
        return f"fp {label}: empty"
    b = f.box
    w, h = cells.box_size(b)
    return (f"fp {label}: {f.area} tiles, box {cells.area_text(b)} ({w}x{h}), "
            f"{pieces(f)} piece(s)")


def auto_zoom(box, w=TEXT_W, h=TEXT_H):
    """The smallest zoom that fits ``box`` (its first and last cells) in w x h characters."""
    bw, bh = cells.box_size(box)
    for z in ZOOMS:
        if -(-bw // z) <= w and -(-bh // z) <= h:
            return z
    return ZOOMS[-1]


def _cells(f, box, zoom):
    """{(col, row): tiles of f in that cell} over ``box`` (its first and last cells) at
    ``zoom``."""
    x0, y0, x1, y1 = box
    out = {}
    for y, runs in f.rows.items():
        if not y0 <= y <= y1:
            continue
        r = (y - y0) // zoom
        for a, b in runs:                       # a run's first and last columns
            for x in range(max(a, x0), min(b, x1) + 1):
                k = ((x - x0) // zoom, r)
                out[k] = out.get(k, 0) + 1
    return out


def render_text(layers, box, zoom=1, base=None):
    """Rows over ``box`` (its first and last cells) at ``zoom``, with x labels on top and each
    row's top-tile y on its left.
    One layer: ``#`` a full cell, ``+`` a partly full one, ``.`` none. Several: the layer's digit
    (1 the first), ``*`` where two or more meet. ``base`` (a Frame, the design) draws ``o`` where
    no layer is."""
    x0, y0 = box[0], box[1]
    bw, bh = cells.box_size(box)
    cols, rows = -(-bw // zoom), -(-bh // zoom)
    full = zoom * zoom
    got = [_cells(f, box, zoom) for _l, f in layers]
    under = _cells(base, box, zoom) if base is not None else {}
    lab_w = max(len(str(y0)), len(str(y0 + (rows - 1) * zoom))) + 1
    head = [" "] * cols
    step = 10
    for c in range(0, cols, step):
        s = str(x0 + c * zoom)
        if c + len(s) <= cols:
            head[c:c + len(s)] = list(s)
    out = [" " * lab_w + "".join(head).rstrip()]
    for r in range(rows):
        line = []
        for c in range(cols):
            hit = [i for i, cl in enumerate(got) if (c, r) in cl]
            if len(layers) == 1:
                if hit:
                    line.append("#" if got[0][(c, r)] >= min(full, _cap(box, zoom, c, r))
                                else "+")
                else:
                    line.append("o" if (c, r) in under else ".")
            elif len(hit) > 1:
                line.append("*")
            elif hit:
                line.append(str(hit[0] + 1) if hit[0] < 9 else "#")
            else:
                line.append("o" if (c, r) in under else ".")
        out.append(str(y0 + r * zoom).rjust(lab_w - 1) + " " + "".join(line))
    return out


def _cap(box, zoom, c, r):
    """The tiles a cell of ``box`` holds (an edge cell can be cut short)."""
    x0, y0, x1, y1 = box
    w = min(zoom, x1 + 1 - (x0 + c * zoom))
    h = min(zoom, y1 + 1 - (y0 + r * zoom))
    return w * h


PALETTE = ((255, 170, 0), (0, 200, 255), (255, 80, 160), (120, 230, 80), (200, 120, 255),
           (255, 255, 255))
_BG, _DESIGN, _WATER, _CLIFF, _ORE = (16, 16, 18), (70, 70, 74), (28, 56, 104), (104, 78, 46), \
    (52, 44, 30)


def render_png(path, layers, box, design=None, terrain=None, title=None):
    """A PNG of ``layers`` [(label, Frame)] over ``box`` (its first and last cells): the
    design's tiles grey and the terrain
    (water, cliffs, ore) under them, each layer tinted in :data:`PALETTE`, a legend below.
    -> (path, pixels a tile)."""
    from .png import FONT_H, Canvas
    x0, y0, x1, y1 = box
    w, h = cells.box_size(box)
    px = max(1, min(16, 1600 // max(w, 1), 1200 // max(h, 1)))
    legend = 12 + (FONT_H + 4) * (len(layers) + (1 if title else 0))
    c = Canvas(w * px, h * px + legend, _BG)

    def paint(f, rgb, alpha=1.0):
        for y, runs in f.rows.items():
            if not y0 <= y <= y1:
                continue
            for a, b in runs:                   # a run's first and last columns
                a, b = max(a, x0), min(b, x1)
                if a <= b:
                    c.rect((a - x0) * px, (y - y0) * px, (b - a + 1) * px, px, rgb, alpha)
    if terrain:
        for name, rgb in (("ore", _ORE), ("water", _WATER), ("cliffs", _CLIFF)):
            if terrain.get(name) is not None:
                paint(terrain[name], rgb)
    if design is not None:
        paint(design, _DESIGN)
    # the first footprint named is the subject: painted last, on top of the others
    for i, (_label, f) in reversed(list(enumerate(layers))):
        paint(f, PALETTE[i % len(PALETTE)], 0.8 if design is not None or terrain else 1.0)
    y = h * px + 6
    if title:
        c.text(6, y, title[:max(10, w * px // 6 - 2)], (220, 220, 220))
        y += FONT_H + 4
    for i, (label, f) in enumerate(layers):
        c.rect(6, y, FONT_H, FONT_H - 1, PALETTE[i % len(PALETTE)])
        c.text(6 + FONT_H + 6, y, f"{label}: {f.area} tiles"[:max(10, w * px // 6 - 4)],
               (220, 220, 220))
        y += FONT_H + 4
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    c.save(path)
    return path, px

"""fkcore.compose: a surface's composed layout, its cell index and whose a cell is.

The composed layout (CORE-V1.md §4.1) is every placed factory's .fkp turned into its plot plus the
surface's own .fkp. It is computed, never stored. A plot ``at X,Y rot R size WxH`` turns the
factory's frame (``size w x h``) R quarter turns clockwise, then moves it so the turned frame's
first cell lands on (X, Y): rotating never moves the corner you named. An entity turns with it
(:func:`turn_piece`): its footprint turns whole and its origin cell is the turned footprint's
(SPEC G11, G18). Keys become ``<surface>:<factory>/<owner>/<local>``; the surface's own entities
are ``<surface>:<owner>/<local>``. A composed entity (:class:`Placed`) holds its origin cell, its
direction and the cells it covers; :meth:`Surface.rows` gives the game's positions of them.

Circuit wires (2.0): each factory's ``w`` records come along with their ends' composed keys and
the net named ``<factory>/<net>``, as carriers' nets are; the surface's own keep theirs.

Composition reports the invariants it finds (two entities on a tile across plots, two plots
overlapping, an entity outside its plot, a plot with no factory, shared infrastructure inside a
plot, plus each factory's own) rather than raising: the caller decides; a writer refuses.
:meth:`Surface.whose` answers "whose tile is this?" for vision, diff and adopt. Pure, stdlib only.
"""
from __future__ import annotations

import functools
from dataclasses import dataclass, field

from . import arms as armsmod
from . import cells
from . import fkp as fkpmod
from . import frames

__all__ = ["Placed", "Surface", "compose", "turn", "unturn", "turn_cell", "unturn_cell", "turn_box",
           "turn_dir", "turn_piece", "render"]


@dataclass
class Placed:
    """A composed entity: its origin cell (x, y) on the surface, its direction, the cells it
    covers (``tiles``)."""
    key: str
    name: str
    x: int
    y: int
    dir: int | None
    attrs: dict
    plot: str | None              # the factory whose plot holds it; None for shared infra
    tiles: tuple

    @property
    def net(self):
        return self.attrs.get("net")


@dataclass
class Surface:
    name: str
    entities: dict = field(default_factory=dict)       # key -> Placed
    tiles: dict = field(default_factory=dict)          # (x, y) -> key
    plots: dict = field(default_factory=dict)
    claims: dict = field(default_factory=dict)
    marks: dict = field(default_factory=dict)
    problems: list = field(default_factory=list)
    wires: list = field(default_factory=list)          # [fkp.Wire], composed keys (2.0)
    cat: object = None                                 # the catalog it was composed with

    def whose(self, x, y):
        """(verdict, detail) for cell (x, y): entity, claim, mark, plot or sanctioned."""
        t = (x, y)
        key = self.tiles.get(t)
        if key is not None:
            e = self.entities[key]
            return "entity", {"key": key, "name": e.name, "net": e.net, "plot": e.plot}
        for c in self.claims.values():
            if cells.in_box((c.x0, c.y0, c.x1, c.y1), t):
                return "claim", {"key": f"{self.name}:claim/{c.name}", "reason": c.reason}
        for m in self.marks.values():
            if t in {tuple(c) for c in m.tiles}:
                return "mark", {"key": f"{self.name}:mark/{m.name}"}
        for p in self.plots.values():
            if cells.in_box(p.box(), t):
                return "plot", {"plot": p.factory}
        return "sanctioned", {}

    def rows(self, cat=None):
        """The composed entities as codec rows (sorted by key): the game's side, each ``x, y``
        its game position (``cat.centre_of``; ``cat`` None: the catalog it was composed with,
        else the default one)."""
        if cat is None:
            cat = self.cat
        if cat is None:
            from .hand import default_catalog
            cat = default_catalog()
        out = []
        for pe in sorted(self.entities.values(), key=lambda pe: fkpmod.natural_key(pe.key)):
            x, y = cat.centre_of(pe.name, (pe.x, pe.y), pe.dir)
            out.append({"src": pe.key, "name": pe.name, "x": _clean(x), "y": _clean(y),
                        "direction": pe.dir, "attrs": dict(pe.attrs)})
        return out


@functools.lru_cache(maxsize=4096)
def turn_rigid(rot, size) -> frames.Rigid:
    """The transform ``turn`` applies, as a ``frames.Rigid``: ``rot`` quarter turns clockwise
    about the origin, then the move that puts the turned ``size`` (w, h) frame's top-left back at
    (0, 0). Its ``inverse()`` is the exact way back for any w and h (ISOTROPY-AUDIT rule 5)."""
    w, h = size
    box = frames.apply(frames.Rigid(rot), frames.Box(0, 0, w, h))
    return frames.Rigid(rot, -box.x0, -box.y0)


def turn(x, y, d, rot, size):
    """A point and direction in a factory frame of ``size`` turned ``rot`` quarter turns
    clockwise, with the turned frame's top-left at (0, 0) (``turn_rigid``)."""
    r = turn_rigid(rot % 4, (size[0], size[1]))
    x, y = r.point(x, y)
    return x, y, (None if d is None else r.dir(d))


def unturn(x, y, rot, size):
    """The inverse of ``turn`` for a point: a point of the turned frame -> the unturned frame's.
    ``size`` is the **unturned** frame's (w, h), as ``turn`` takes it."""
    return turn_rigid(rot % 4, (size[0], size[1])).inverse().point(x, y)


# -- cells turned with their frame (SPEC part 2) ---------------------------------------------

def _low(rot, size):
    """The first cell of a frame of ``size`` (w, h), its first cell (0, 0), turned ``rot``
    quarter turns about cell (0, 0)."""
    return cells.turn_box((0, 0, int(size[0]) - 1, int(size[1]) - 1), rot)[:2]


def turn_cell(x, y, rot, size):
    """A cell of a frame of ``size`` (w, h) turned ``rot`` quarter turns clockwise, the turned
    frame's first cell set back on (0, 0): the cell ``turn`` puts the cell's area on."""
    rot %= 4
    if not rot:
        return x, y
    tx, ty = cells.turn(x, y, rot)
    lx, ly = _low(rot, size)
    return tx - lx, ty - ly


def unturn_cell(x, y, rot, size):
    """The inverse of :func:`turn_cell`: a cell of the turned frame -> the unturned frame's.
    ``size`` is the **unturned** frame's (w, h)."""
    rot %= 4
    if not rot:
        return x, y
    lx, ly = _low(rot, size)
    return cells.turn(x + lx, y + ly, -rot)


def turn_box(b, rot, size):
    """A box (first and last cells) of a frame of ``size`` turned with it (:func:`turn_cell`)."""
    return cells.box(*turn_cell(b[0], b[1], rot, size), *turn_cell(b[2], b[3], rot, size))


def turn_dir(cat, name, d, rot):
    """An entity's direction once its frame turns ``rot``: ``d`` turned, and None for one with
    none whose footprint is square (a 1x2 with none takes the turned north, so it covers 2x1)."""
    rot %= 4
    if d is None and (not rot or cat is None or not cat.has_entity(name)
                      or cat.size(name)[0] == cat.size(name)[1]):
        return None
    return cells.turn_dir(d, rot)


def turn_piece(cat, name, cell, d, rot, size):
    """((x, y), d): an entity at origin ``cell`` facing ``d`` in a frame of ``size`` (w, h),
    turned ``rot`` as :func:`turn_cell` turns the frame. Its footprint turns whole and its origin
    is the turned footprint's (SPEC G11, G18); a rail piece's cell is its game position's, and
    turns as a point of the frame does. A prototype the catalog lacks turns as one cell."""
    rot %= 4
    if not rot:
        return tuple(cell), d
    nd = turn_dir(cat, name, d, rot)
    if cat is None or not cat.has_entity(name):
        return turn_cell(cell[0], cell[1], rot, size), nd
    if cat.is_rail(name):
        # a rail's position is the north-west corner of its cell: turned, that corner is the
        # corner of the turned cell that faced north-west before, so the cell steps over by one
        # on the axes the turn reverses
        x, y = turn_cell(cell[0], cell[1], rot, size)
        step = ((0, 0), (1, 0), (1, 1), (0, 1))[rot]
        return (x + step[0], y + step[1]), nd
    b = turn_box(cat.box(name, cell, d), rot, size)
    f = cells.footprint((0, 0), cat.size(name), nd)
    return (b[0] - f[0], b[1] - f[1]), nd


def plot_frame(p):
    """(W, H): the factory frame a plot holds, unturned: the plot's own box turned back (a
    quarter-turned plot swaps W and H; ``terrain.frame_size``). 5.1 (ISOTROPY-AUDIT rule 12):
    every reader turns a factory into its plot about this box, by ``turn``, whatever the
    factory's own size; before, compose, the route's terrain and the cover turned by the
    factory's size and the place step by the plot's, which disagreed at rot 1, 2 and 3."""
    return (p.w, p.h) if p.rot % 2 == 0 else (p.h, p.w)


def compose(surface: fkpmod.Layout, factories: dict, cat) -> Surface:
    """``surface`` (a surface .fkp) + ``factories`` {name: factory .fkp} -> Surface."""
    if surface.level != "surface":
        raise ValueError(f"{surface.name} is a {surface.level} layout, not a surface")
    s = Surface(surface.name, plots=dict(surface.plots), claims=dict(surface.claims),
                marks=dict(surface.marks), cat=cat)
    names = sorted(surface.plots, key=fkpmod.natural_key)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if _overlap(surface.plots[a].box(), surface.plots[b].box()):
                s.problems.append(f"plots {a} and {b} overlap")

    def place(key, e, cell, d, plot, box, attrs=None):
        try:
            tiles = tuple(sorted(cat.cells(e.name, cell, d)))
        except (ValueError, KeyError) as exc:
            s.problems.append(f"{key}: {exc}")
            return
        for t in tiles:
            if t in s.tiles and s.tiles[t] in s.entities and \
                    fkpmod.rails_share(e.name, s.entities[s.tiles[t]].name):
                continue
            if t in s.tiles:
                s.problems.append(f"{key}: tile {t[0]},{t[1]} is already {s.tiles[t]}")
            else:
                s.tiles[t] = key
            if box is not None and not cells.in_box(box, t):
                s.problems.append(f"{key}: tile {t[0]},{t[1]} is outside plot {plot}")
        s.entities[key] = Placed(key, e.name, cell[0], cell[1], d,
                                 dict(e.attrs if attrs is None else attrs), plot, tiles)

    for name in names:
        p = surface.plots[name]
        fac = factories.get(name)
        if fac is None:
            s.problems.append(f"plot {name}: no factory layout called {name}")
            continue
        if fac.size is None:
            s.problems.append(f"plot {name}: the factory layout has no size line")
            continue
        # 5.1 (ISOTROPY-AUDIT rule 12): the factory's frame is the plot's own, turned about it
        # (``plot_frame``), so a factory that grows never moves on the map
        fw, fh = plot_frame(p)
        x0, y0, x1, y1 = fkpmod.extent(fac)
        if (x0, y0) != (0, 0) and (x0 < 0 or y0 < 0 or x1 >= fw or y1 >= fh):
            s.problems.append(f"plot {name}: the factory (its frame {x0},{y0}..{x1},{y1}) "
                              f"does not fit the plot's {fw}x{fh}")
        elif x1 >= fw or y1 >= fh:
            tw, th = (x1 + 1, y1 + 1) if p.rot % 2 == 0 else (y1 + 1, x1 + 1)
            s.problems.append(f"plot {name}: the factory ({tw}x{th} turned) does not fit "
                              f"{p.w}x{p.h}")
        s.problems.extend(f"{name}: {msg}" for msg in fkpmod.invariants(fac, cat))
        for key in sorted(fac.entities, key=fkpmod.natural_key):
            e = fac.entities[key]
            (x, y), d = turn_piece(cat, e.name, fac.xy(e), fac.dir(e), p.rot, (fw, fh))
            place(f"{surface.name}:{name}/{key}", e, (x + p.x, y + p.y), d, name,
                  p.box(), armsmod.turned(e.attrs, p.rot))
        s.wires += [fkpmod.Wire(f"{name}/{w.net}", w.colour, f"{surface.name}:{name}/{w.a}",
                                f"{surface.name}:{name}/{w.b}") for w in fac.wires]
    s.problems.extend(f"{surface.name}: {msg}" for msg in fkpmod.invariants(surface, cat))
    for key in sorted(surface.entities, key=fkpmod.natural_key):
        e = surface.entities[key]
        full = f"{surface.name}:{key}"
        place(full, e, surface.xy(e), surface.dir(e), None, None)
        for t in s.entities[full].tiles if full in s.entities else ():
            for p in surface.plots.values():
                if cells.in_box(p.box(), t):
                    s.problems.append(f"{full}: shared infrastructure inside plot {p.factory}")
                    break
    s.wires += [fkpmod.Wire(w.net, w.colour, f"{surface.name}:{w.a}", f"{surface.name}:{w.b}")
                for w in surface.wires]
    s.wires = fkpmod.sort_wires(s.wires)
    return s


def _clean(v):
    return int(v) if float(v).is_integer() else v


def _overlap(a, b):
    """Two boxes (first and last cells) share a cell."""
    return a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]


# -- render ---------------------------------------------------------------------------------------
_ARROW = {0: "^", 4: ">", 8: "v", 12: "<"}
_GLYPH = {"assembling-machine": "A", "furnace": "F", "mining-drill": "D", "lab": "L",
          "container": "C", "logistic-container": "C", "electric-pole": "+", "roboport": "R",
          "ammo-turret": "T", "splitter": "S", "pipe": "=", "pipe-to-ground": "%", "boiler": "B",
          "generator": "E", "offshore-pump": "W", "inserter": "i", "reactor": "N"}


def _glyph(cat, name, d, attrs):
    kind = cat.kind(name)
    if kind == "transport-belt":
        return _ARROW.get(d or 0, "?")
    if kind == "underground-belt":
        return "u" if attrs.get("ug") == "in" else "U"
    if kind == "assembling-machine" and name == "chemical-plant":
        return "H"
    if kind == "assembling-machine" and name == "oil-refinery":
        return "O"
    if name == "pumpjack":
        return "J"
    return _GLYPH.get(kind, "?")


def scene_grid(sc, cat):
    """{(x, y): glyph} of a scene, one glyph a tile, as :func:`render_scene` draws it (the last
    thing on a tile wins). fkcore.vision draws its zoom-1 layers over it."""
    grid = {}
    for t in sc["things"]:
        if t["force"] in ("enemy", "neutral") or t["type"] in ("character", "item-entity", "corpse"):
            continue
        if not cat.has_entity(t["name"]):
            glyph = "?"
        else:
            glyph = _glyph(cat, t["name"], t["direction"],
                           {"ug": {"input": "in", "output": "out"}.get(t.get("ug"))})
        for x, y in t["tiles"]:
            grid[(x, y)] = glyph
    return grid


def render_scene(sc, cat, box):
    """ASCII of a scene (``fkcore.scene``: the design or the live game) inside ``box`` (its first
    and last cells), with the same glyphs as :func:`render`; a ghost is drawn as its entity.
    Free tiles are ``.``. The design and a live capture of a finished apply render the same text
    (look parity)."""
    grid = scene_grid(sc, cat)
    rows = []
    for y in range(box[1], box[3] + 1):
        rows.append("".join(grid.get((x, y), ".") for x in range(box[0], box[2] + 1))
                    .rstrip("."))
    return "\n".join(rows)


def render(surface: Surface, cat, box=None) -> str:
    """ASCII of ``box`` (x0, y0, x1, y1, its first and last cells; default: everything):
    entities by glyph, ``.`` a free tile in a plot, ``:`` a claim, ``!`` a mark, a space
    sanctioned ground."""
    if box is None:
        xs = [t[0] for t in surface.tiles] + [p.x for p in surface.plots.values()] + \
             [p.x + p.w - 1 for p in surface.plots.values()]
        ys = [t[1] for t in surface.tiles] + [p.y for p in surface.plots.values()] + \
             [p.y + p.h - 1 for p in surface.plots.values()]
        box = (min(xs), min(ys), max(xs), max(ys))
    rows = []
    for y in range(box[1], box[3] + 1):
        line = []
        for x in range(box[0], box[2] + 1):
            verdict, detail = surface.whose(x, y)
            if verdict == "entity":
                pe = surface.entities[detail["key"]]
                line.append(_glyph(cat, pe.name, pe.dir, pe.attrs))
            else:
                line.append({"claim": ":", "mark": "!", "plot": "."}.get(verdict, " "))
        rows.append("".join(line).rstrip())
    return "\n".join(rows)

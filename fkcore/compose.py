"""fkcore.compose: a surface's composed layout, its cell index and whose a cell is.

The composed layout (CORE-V1.md §4.1) is every placed factory's .fkp turned into its plot plus the
surface's own .fkp. It is computed, never stored. A plot ``origin X,Y rot R box ...`` puts the
factory's cell (0, 0) on the surface's cell (X, Y) and turns the factory R quarter turns
clockwise about it (``Plot.transform``, SPEC G17). An entity goes with it
(:func:`place_piece`): its footprint turns whole and its origin cell is the turned footprint's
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

from dataclasses import dataclass, field

from . import arms as armsmod
from . import cells
from . import fkp as fkpmod
from .transform import Transform

__all__ = ["Placed", "Surface", "compose", "turn_dir", "place_piece", "render"]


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


def turn_dir(cat, name, d, rot):
    """An entity's direction once its frame turns ``rot``: ``d`` turned, and None for one with
    none whose footprint is square (a 1x2 with none takes the turned north, so it covers 2x1)."""
    rot %= 4
    if d is None and (not rot or cat is None or not cat.has_entity(name)
                      or cat.size(name)[0] == cat.size(name)[1]):
        return None
    return cells.turn_dir(d, rot)


def place_piece(cat, name, cell, d, t):
    """((x, y), d): an entity at origin ``cell`` facing ``d`` in an instance's or a factory's
    own cells, where ``t`` (a ``Transform``) puts it. Its footprint turns whole and its origin
    is the turned footprint's (SPEC G11, G18): one with no direction and a square footprint
    keeps none. A rail piece's cell is its game position's, and turns as a point does. A
    prototype the catalog lacks goes as one cell."""
    rot = t.rot
    if not rot:
        return (cell[0] + t.x, cell[1] + t.y), d
    nd = turn_dir(cat, name, d, rot)
    if cat is None or not cat.has_entity(name):
        return t.cell(cell[0], cell[1]), nd
    if cat.is_rail(name):
        # a rail's position is the north-west corner of its cell: turned, that corner is the
        # corner of the turned cell that faced north-west before, so the cell steps over by one
        # on the axes the turn reverses
        x, y = t.cell(cell[0], cell[1])
        step = ((0, 0), (1, 0), (1, 1), (0, 1))[rot]
        return (x + step[0], y + step[1]), nd
    b = t.box(cat.box(name, cell, d))
    f = cells.footprint((0, 0), cat.size(name), nd)
    return (b[0] - f[0], b[1] - f[1]), nd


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
        if fac.box is None:
            s.problems.append(f"plot {name}: the factory layout has no box line")
            continue
        # the factory stands in the plot's area (a box in its own cells about its origin),
        # whatever the factory's frame, so a factory that grows never moves on the map
        t = p.transform()
        x0, y0, x1, y1 = fkpmod.extent(fac)
        a0, b0, a1, b1 = p.area
        if x0 < a0 or y0 < b0 or x1 > a1 or y1 > b1:
            s.problems.append(f"plot {name}: the factory (its frame {x0},{y0}..{x1},{y1}) "
                              f"does not fit the plot's area {a0},{b0}..{a1},{b1}")
        s.problems.extend(f"{name}: {msg}" for msg in fkpmod.invariants(fac, cat))
        for key in sorted(fac.entities, key=fkpmod.natural_key):
            e = fac.entities[key]
            cell, d = place_piece(cat, e.name, fac.xy(e), fac.dir(e), t)
            place(f"{surface.name}:{name}/{key}", e, cell, d, name,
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
        boxes = [p.box() for p in surface.plots.values()]
        xs = [t[0] for t in surface.tiles] + [v for b in boxes for v in (b[0], b[2])]
        ys = [t[1] for t in surface.tiles] + [v for b in boxes for v in (b[1], b[3])]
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

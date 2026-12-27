"""The terrain file (Z1, Z3).

Data about the ground of a game over a box of cells. Every position in it is a cell. The file
is plain text a player may read directly::

    terrain 1 <surface> <x0>,<y0>,<x1>,<y1>
    blocked <tile name> <x>,<y>+<run> ...        cells that block building, as runs along x
    resource <name> <x>,<y>=<amount> ...
    cliff <x>,<y> ...
    tree <x>,<y> ...
    rock <name> <x>,<y> ...                      every cell the rocks' boxes overlap (a file
                                                 written earlier may hold centre cells alone)
    nest <name> <x>,<y> ...
    ungenerated <x>,<y>+<run> ...
    property <name> <value>                      the surface's properties (pressure, gravity...)

On a space platform the empty space is the tile ``empty-space`` among the blocked cells, and
foundation is every other generated cell of the box (``fk.terrain.platform``, Z7).
"""
from __future__ import annotations

from dataclasses import dataclass

__all__ = ["Terrain", "loads", "dumps", "load", "save"]


@dataclass(frozen=True)
class Terrain:
    """The contents of a terrain file, as documented data (Z3, B18). Cells are ``(x, y)``
    tuples in the game's cells (G7: cell (x, y) is tile (x, y))."""
    surface: str
    box: tuple                      # (x0, y0, x1, y1)
    blocked: object                 # {tile name: frozenset of cells}: water and other tiles
    resources: object               # {resource name: {cell: amount}}
    cliffs: frozenset = frozenset()
    trees: frozenset = frozenset()
    rocks: object = None            # {name: frozenset of cells}
    nests: object = None            # {name: frozenset of cells}
    ungenerated: frozenset = frozenset()
    properties: object = None       # {surface property: value} (Z7): what surface conditions read

    def __post_init__(self):
        # the file's forms: names to frozen cell sets; a missing group is empty
        fz = object.__setattr__
        fz(self, "box", tuple(int(v) for v in self.box))
        fz(self, "blocked", {k: frozenset(v) for k, v in (self.blocked or {}).items() if v})
        fz(self, "resources", {k: dict(v) for k, v in (self.resources or {}).items() if v})
        fz(self, "rocks", {k: frozenset(v) for k, v in (self.rocks or {}).items() if v})
        fz(self, "nests", {k: frozenset(v) for k, v in (self.nests or {}).items() if v})
        fz(self, "cliffs", frozenset(self.cliffs))
        fz(self, "trees", frozenset(self.trees))
        fz(self, "ungenerated", frozenset(self.ungenerated))
        fz(self, "properties", {str(k): float(v) for k, v in (self.properties or {}).items()})

    def blocking(self) -> frozenset:
        """Every cell a tile blocks. A convenience for a script; what to stay off is still the
        script's decision (Z4)."""
        out = set()
        for cells in self.blocked.values():
            out |= cells
        return frozenset(out)


def _runs(cells) -> list:
    """Cells -> (x, y, run) runs along x, in row order."""
    out = []
    for x, y in sorted(cells, key=lambda c: (c[1], c[0])):
        if out and out[-1][1] == y and out[-1][0] + out[-1][2] == x:
            out[-1][2] += 1
        else:
            out.append([x, y, 1])
    return out


def _run_text(cells) -> str:
    return " ".join(f"{x},{y}+{n}" for x, y, n in _runs(cells))


def _cell_text(cells) -> str:
    return " ".join(f"{x},{y}" for x, y in sorted(cells, key=lambda c: (c[1], c[0])))


def _cell(tok: str, line: int) -> tuple:
    try:
        x, y = tok.split(",")
        return int(x), int(y)
    except ValueError:
        raise ValueError(f"terrain line {line}: {tok!r} is not a whole cell x,y") from None


def _run_cells(tok: str, line: int) -> list:
    try:
        head, n = tok.split("+")
        x, y = _cell(head, line)
        return [(x + i, y) for i in range(int(n))]
    except ValueError:
        raise ValueError(f"terrain line {line}: {tok!r} is not a run x,y+length") from None


def loads(text: str) -> Terrain:
    """The file's text -> a Terrain. A bad line is a ValueError naming the line."""
    head = None
    blocked, resources, rocks, nests = {}, {}, {}, {}
    cliffs, trees, ungen = set(), set(), set()
    props = {}
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        word, *rest = line.split()
        if word == "terrain":
            if len(rest) != 3 or rest[0] != "1":
                raise ValueError(f"terrain line {n}: expected 'terrain 1 <surface> x0,y0,x1,y1'")
            try:
                box = tuple(int(v) for v in rest[2].split(","))
            except ValueError:
                box = ()
            if len(box) != 4:
                raise ValueError(f"terrain line {n}: the box is x0,y0,x1,y1 in whole cells")
            head = (rest[1], box)
        elif head is None:
            raise ValueError(f"terrain line {n}: the first line is the 'terrain 1' header")
        elif word == "blocked":
            blocked.setdefault(rest[0], set()).update(c for t in rest[1:] for c in _run_cells(t, n))
        elif word == "resource":
            mine = resources.setdefault(rest[0], {})
            for t in rest[1:]:
                at, _, amount = t.partition("=")
                mine[_cell(at, n)] = int(amount)
        elif word == "cliff":
            cliffs.update(_cell(t, n) for t in rest)
        elif word == "tree":
            trees.update(_cell(t, n) for t in rest)
        elif word == "rock":
            rocks.setdefault(rest[0], set()).update(_cell(t, n) for t in rest[1:])
        elif word == "nest":
            nests.setdefault(rest[0], set()).update(_cell(t, n) for t in rest[1:])
        elif word == "ungenerated":
            ungen.update(c for t in rest for c in _run_cells(t, n))
        elif word == "property":
            try:
                props[rest[0]] = float(rest[1])
            except (IndexError, ValueError):
                raise ValueError(f"terrain line {n}: expected 'property <name> <value>'") from None
        else:
            raise ValueError(f"terrain line {n}: unknown word {word!r}")
    if head is None:
        raise ValueError("terrain: no 'terrain 1' header")
    return Terrain(head[0], head[1], blocked, resources, frozenset(cliffs), frozenset(trees),
                   rocks, nests, frozenset(ungen), props)


def dumps(terrain: Terrain) -> str:
    """The terrain as text: sorted, one line per kind (and per name), runs along x for the
    blocked and ungenerated cells."""
    # TEST: Z1 every position written is a whole cell
    # TEST: Z3 loads(dumps(t)) == t
    t = terrain
    out = ["terrain 1 %s %s" % (t.surface, ",".join(str(int(v)) for v in t.box))]
    for name in sorted(t.blocked):
        if t.blocked[name]:
            out.append(f"blocked {name} {_run_text(t.blocked[name])}")
    for name in sorted(t.resources):
        rows = sorted(t.resources[name].items(), key=lambda r: (r[0][1], r[0][0]))
        if rows:
            out.append(f"resource {name} " + " ".join(f"{x},{y}={a}" for (x, y), a in rows))
    if t.cliffs:
        out.append("cliff " + _cell_text(t.cliffs))
    if t.trees:
        out.append("tree " + _cell_text(t.trees))
    for word, group in (("rock", t.rocks), ("nest", t.nests)):
        for name in sorted(group):
            if group[name]:
                out.append(f"{word} {name} {_cell_text(group[name])}")
    if t.ungenerated:
        out.append("ungenerated " + _run_text(t.ungenerated))
    for name in sorted(t.properties):
        out.append(f"property {name} {t.properties[name]:g}")
    return "\n".join(out) + "\n"


def load(path: str) -> Terrain:
    """One call gives a terrain file's contents as documented data (Z3)."""
    with open(path, encoding="utf-8") as f:
        return loads(f.read())


def save(terrain: Terrain, path: str) -> str:
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(dumps(terrain))
    return path

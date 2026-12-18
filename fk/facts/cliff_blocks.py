"""What a cliff refuses to each kind of entity, and what an underground may pass under, as read
from the game (``data/cliff_blocks.json``, ``tools/read_cliff_blocks.py``; Z1, Z4).

Measured in 2.1.27 with the check a player's hand gets (``can_place_entity`` with
``build_check_type = manual``):

- Every kind a player builds collides with a cliff: each collision mask shares a layer with the
  cliff's (belts and splitters by ``object``/``meltable``/``water_tile``, pipe-to-ground, which has
  no ``object`` layer, by ``item``/``meltable``/``water_tile``). Kinds differ only by the size of
  their collision box.
- The occupied cells of ``fk.facts.cliffs`` (where a belt or a chest is refused, the cells a
  terrain file lists) are never too few: wherever a kind's footprint is refused, it touches a
  occupied cell, for every kind measured but rails (which the game moves onto their own grid).
  They are exact for kinds whose box reaches within 0.15 of the footprint's edge (belts, pipes,
  chests, walls, combinators, splitters, pumps, drills, tanks, solar panels, accumulators,
  boilers, steam engines). For kinds with a smaller box (poles, inserters, lamps; furnaces,
  assemblers, beacons, labs, roboports, refineries: a box 0.3 inside the footprint) they are
  strict: 36 placements of 20 orientations' worth where the game allows the kind with a footprint
  cell occupied (a cliff only grazes the cell's edge). ``occupied_rule`` says which per kind.
- An underground's span is never refused by a cliff: two ends on free cells within the tier's
  reach pair across any occupied cells between them (every row and column through every
  orientation, each tier, pipe-to-ground too). The nauvis cliff occupies at most 5 cells in a line,
  so a yellow underground (reach 5: four cells between its ends) crosses 142 of 146 lines and
  every faster tier and pipe-to-ground crosses all.
- The cliffs of the other planets (``cliff-fulgora``, ``-gleba``, ``-vulcanus``) refuse exactly as
  ``cliff``; every cliff prototype but the crater's snaps to the 4-tile grid
  ``floor(q / 4) * 4 + (2, 2.5)``; ``crater-cliff`` stands where it is made.

Cells are G7 cells; an entity is addressed by its origin (its footprint's north-west cell); a
cliff's cells are relative to the cell its position falls in. Directions are 0 4 8 12 (north
east south west). Pure, stdlib only.
"""
from __future__ import annotations

import json
import math
import os

from . import pack as _pack
from . import cliffs as _cliffs

__all__ = ["PATH", "load", "kinds", "size", "refused", "occupied_rule", "blocks",
           "reach", "span_crosses", "grid", "snap"]

PATH = _pack.path("cliff_blocks.json")
_CACHE = {}


def load(path=None) -> dict:
    """The facts file as read; {} where it is missing (a pack that has not read it)."""
    path = os.path.abspath(path or PATH)
    if path not in _CACHE:
        try:
            with open(path, encoding="utf-8") as fh:
                _CACHE[path] = json.load(fh)
        except FileNotFoundError:
            _CACHE[path] = {}
    return _CACHE[path]


def kinds() -> tuple:
    """The entity kinds measured."""
    return tuple(sorted(load().get("kinds") or {}))


def size(kind, d: int = 0) -> tuple | None:
    """(w, h) of a measured kind's footprint facing ``d``."""
    row = (load().get("kinds") or {}).get(kind)
    if row is None:
        return None
    w, h = row["size"]
    return (h, w) if int(d) % 8 == 4 else (w, h)


def _class(kind, cliff):
    doc = load()
    cliff = (doc.get("same_as") or {}).get(cliff, cliff)
    for cl in (doc.get("classes") or {}).get(cliff) or ():
        if kind in cl["kinds"]:
            return cl
    return None


def refused(kind, cliff, orientation, at, d: int = 0) -> frozenset | None:
    """The origin cells where the game refuses ``kind`` facing ``d`` to a player, for a cliff
    ``cliff`` in ``orientation`` whose position falls in cell ``at``; None for a kind, cliff or
    orientation not measured."""
    cl = _class(kind, cliff)
    if cl is None:
        return None
    rows = cl["refused"].get(str(int(d) % 16)) or (cl["refused"].get("0")
                                                   if len(cl["refused"]) == 1 else None)
    if rows is None or orientation not in rows:
        return None
    x, y = at
    out = set()
    for t in rows[orientation].split(";"):
        if t:
            dx, dy = t.split(",")
            out.add((x + int(dx), y + int(dy)))
    return frozenset(out)


def _footprint(origin, w, h):
    x, y = origin
    return [(x + i, y + j) for j in range(h) for i in range(w)]


def occupied_rule(kind, cliff: str = "cliff") -> tuple | None:
    """How the occupied cells of ``fk.facts.cliffs`` (a terrain file's cliff cells) stand for what
    the game refuses ``kind``: ("exact", 0) where "the footprint touches a occupied cell" is
    exactly the game's refusal; ("strict", n) where the game also allows n placements (over every
    orientation and direction) with a footprint cell occupied; ("lax", n) where it refuses n
    placements with no footprint cell occupied (rails). None for a kind not measured."""
    cl = _class(kind, cliff)
    rows = (_cliffs.load().get((load().get("same_as") or {}).get(cliff, cliff)) or {})
    if cl is None or not rows:
        return None
    strict = lax = 0
    for d, by in cl["refused"].items():
        w, h = size(kind, int(d))
        for o, text in by.items():
            if o not in rows:
                continue
            cov = {tuple(c) for c in rows[o]["cells"]}
            got = {tuple(int(v) for v in t.split(",")) for t in text.split(";") if t}
            xs = [c[0] for c in cov] + [c[0] for c in got]
            ys = [c[1] for c in cov] + [c[1] for c in got]
            model = {(x, y) for x in range(min(xs) - w, max(xs) + 1)
                     for y in range(min(ys) - h, max(ys) + 1)
                     if any(c in cov for c in _footprint((x, y), w, h))}
            strict += len(model - got)
            lax += len(got - model)
    if lax:
        return ("lax", lax)
    return ("strict", strict) if strict else ("exact", 0)


def blocks(kind, cell, occupied, d: int = 0, size_=None) -> bool:
    """Whether ``kind`` with its origin at ``cell`` facing ``d`` has a footprint cell in
    ``occupied`` (a terrain file's cliff cells): the game refuses it there for every kind but the
    ones ``occupied_rule`` calls strict, which it may allow where a cliff only grazes a cell.
    ``size_`` (w, h) for a kind not measured."""
    wh = size_ or size(kind, d) or (1, 1)
    cov = occupied if isinstance(occupied, (set, frozenset)) else set(occupied)
    return any(c in cov for c in _footprint(tuple(cell), *wh))


def reach(kind) -> int | None:
    """The farthest an underground of ``kind`` reaches: its two ends at most this many cells
    apart (5 for a yellow underground: four cells between)."""
    return (load().get("reaches") or {}).get(kind)


def span_crosses(kind, a, b, occupied) -> bool:
    """Whether an underground of ``kind`` with ends at cells ``a`` and ``b`` (one row or column)
    stands and pairs over ground whose cliff cells are ``occupied``: both ends free of occupied
    cells and no farther apart than the tier's reach. The span itself is never refused by a cliff
    (measured for every tier). Raises ValueError for ends not on one line or a kind not
    measured."""
    r = reach(kind)
    if r is None:
        raise ValueError(f"{kind}: not an underground the facts measured")
    (ax, ay), (bx, by) = a, b
    if ax != bx and ay != by:
        raise ValueError(f"underground ends {a} and {b} are not on one row or column")
    cov = occupied if isinstance(occupied, (set, frozenset)) else set(occupied)
    dist = abs(ax - bx) + abs(ay - by)
    return tuple(a) not in cov and tuple(b) not in cov and 0 < dist <= r


def grid(cliff: str = "cliff") -> dict | None:
    """Where the game puts a cliff of ``cliff`` made at a position: {"step": [4, 4], "offset":
    [2, 2.5]} (it stands at floor(q / step) * step + offset), {"step": None} (where it is made:
    the crater's), None for a prototype not measured."""
    return (load().get("grid") or {}).get(cliff)


def snap(cliff, x, y) -> tuple:
    """The position the game gives a cliff of ``cliff`` made at (x, y)."""
    g = grid(cliff)
    if not g or not g.get("step"):
        return (x, y)
    (sx, sy), (ox, oy) = g["step"], g["offset"]
    return (math.floor(x / sx) * sx + ox, math.floor(y / sy) * sy + oy)


# TEST: Z1 tests/test_facts_p30_cliffs_pumps.py (the occupied cells never too few, per kind)

"""Free ground for a new piece: the free rectangles of an area, and the spots beside what stands
where a hand and a chest fit. Uses only ``fk.api`` (B18).

Both are functions of a reading (X1), the terrain of its area (Z1) and, optionally, a layout
still to be pasted; neither makes a game call (X2).

    from fk.api import read_reading, read_terrain, read_layout
    from scripts.room import rooms, taps
    reading, ground = read_reading("base.json"), read_terrain("base.terrain")
    r = rooms(reading, ground, 12, 8, area=(0, 0, 60, 40))
    print("\\n".join(r.lines))             # each free 12 by 8 rectangle, and what reaches it
    t = taps(reading, ground, carrying=("coal",))
    print("\\n".join(t.lines))             # where a hand and a chest fit beside a belt of coal

A cell is free when it is in the reading's area and the terrain's box, nothing of the reading
stands on it (a ghost and an entity ordered out take their cells too), the layout still to be
pasted does not cover it, and the ground lets a piece stand: no blocking tile, cliff, tree, rock
or nest, and generated. A resource is no obstacle; a room says what lies under it.

What reaches a room is asked of the covers' own checks (Q4, Q9): a cell is supplied when
``check_power`` finds a lamp on it in a standing pole's supply area, and robots reach it when
``check_robots`` finds a chest on it in a standing roboport's construction or logistic area
(its centre is in the area). A pole or a roboport that is a ghost or ordered out reaches nothing
here, unless ``ghosts=True`` counts the ghosts as standing.
"""
from __future__ import annotations

import dataclasses
import os
import sys

if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fk.api import Catalog, Layout, Misuse, Node, check_power, check_robots, join_standing

from scripts._common import DIR_WORDS, box_of, only, placed_cells, plural

#: what stands on a probed cell for the covers' checks: a lamp runs on electricity, a storage
#: chest is a logistic chest; each is one cell
PROBE_POWER, PROBE_ROBOTS = "small-lamp", "storage-chest"
#: the kinds a tap is listed for: belts, and what a hand takes from or puts into
BELTS = ("transport-belt", "underground-belt", "splitter")
TAPPED = BELTS + ("assembling-machine", "furnace", "rocket-silo", "container",
                  "logistic-container", "mining-drill", "lab", "reactor", "boiler")
_STEP = {"n": (0, -1), "e": (1, 0), "s": (0, 1), "w": (-1, 0)}
#: the direction a hand on that side of an entity faces to take from it (it faces the side it
#: picks from), and to feed it
_TAKE = {"n": 8, "e": 12, "s": 0, "w": 4}
_FEED = {"n": 0, "e": 4, "s": 8, "w": 12}


@dataclasses.dataclass(frozen=True)
class Room:
    """One free rectangle. ``box`` is its first and last cell; ``supplied``, ``construction``
    and ``logistic`` count its cells a standing pole supplies and a standing roboport's
    construction and logistic areas hold, of ``cells``; ``pole`` is the nearest standing pole
    as (name, cell, cells between it and the room); ``under`` the resources under it as
    ((name, cells), ...)."""
    box: tuple
    cells: int
    supplied: int = 0
    construction: int = 0
    logistic: int = 0
    pole: tuple | None = None
    under: tuple = ()


@dataclasses.dataclass(frozen=True)
class Rooms:
    """What ``rooms`` returns: the rooms, nearest the area's middle first among those robots
    construct all of, and the lines a player reads. ``free`` counts the area's free cells,
    ``unread`` its cells outside the reading's area or the terrain's box."""
    rows: tuple = ()
    lines: tuple = ()
    area: tuple = ()
    free: int = 0
    unread: int = 0


@dataclasses.dataclass(frozen=True)
class Tap:
    """A spot where a hand and a chest fit beside ``key`` (``name`` at origin ``cell``, of net
    ``net`` where the reading has one): the hand on ``hand``, on the entity's side ``side``,
    the chest on ``chest``. A hand there faces ``take`` to take from the entity into the chest
    and ``feed`` to feed it from the chest."""
    key: str
    name: str
    cell: tuple
    side: str
    hand: tuple
    chest: tuple
    take: int
    feed: int
    net: str | None = None


@dataclasses.dataclass(frozen=True)
class Taps:
    rows: tuple = ()
    lines: tuple = ()


# -- the free cells ------------------------------------------------------------------------------

def _standing(reading, ghosts=False):
    """The reading without what does not stand: ghosts (unless ``ghosts``) and what is ordered
    out."""
    gone = [k for k, s in reading.seen.items()
            if s.state == "ordered-out" or (s.state == "ghost" and not ghosts)]
    return _without(reading, gone)


def _without(reading, keys):
    """The reading without the entities of ``keys``, their wires and what was seen of them."""
    gone = set(keys)
    if not gone:
        return reading
    lay = only(reading.layout, [k for k in reading.layout.entities if k not in gone])
    return dataclasses.replace(reading, layout=lay, seen={
        k: s for k, s in reading.seen.items() if k not in gone})


def _ground(terrain) -> set:
    """The cells of a terrain no piece stands on (Z1, Z6): the script's own reading of the
    ground (Z4)."""
    off = set(terrain.blocking()) | set(terrain.cliffs) | set(terrain.trees) \
        | set(terrain.ungenerated)
    for cells in list(terrain.rocks.values()) + list(terrain.nests.values()):
        off |= set(cells)
    return off


def free_cells(reading, terrain, *, area=None, pasted=None, at=(0, 0, 0), catalog=None):
    """``(free, unread, box)``: the free cells of ``area`` (default the reading's area), its
    cells outside the reading's area or the terrain's box, and the area as a box."""
    cat = catalog or Catalog.load()
    box = box_of(area if area is not None else reading.area)
    if terrain is None or not hasattr(terrain, "blocking"):
        raise Misuse("room: the terrain of the area is the second argument (Z1)",
                     advice="`fk terrain read X0,Y0,X1,Y1 -o FILE` keeps one; read_terrain(FILE)")
    ra, tb = box_of(reading.area), box_of(terrain.box)
    x0, y0 = max(box[0], ra[0], tb[0]), max(box[1], ra[1], tb[1])
    x1, y1 = min(box[2], ra[2], tb[2]), min(box[3], ra[3], tb[3])
    lay = reading.layout
    taken = {c for e in lay.entities.values() for c in lay.cells(cat, e)}
    if pasted is not None:
        taken |= placed_cells(pasted, cat, at)
    taken |= _ground(terrain)
    free = {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)} - taken
    total = (box[2] - box[0] + 1) * (box[3] - box[1] + 1)
    read = max(0, x1 - x0 + 1) * max(0, y1 - y0 + 1)
    return free, total - read, box


# -- what reaches a cell: the covers' checks over probes (Q4, Q9) ----------------------------------

def _near(reading, box, cat):
    """The reading with only the poles and roboports whose areas can hold a cell of ``box``:
    those no further from it than their own supply distance or construction radius."""
    lay = reading.layout
    far = []
    for k, e in lay.entities.items():
        kind = cat.kind(e.name)
        if kind == "electric-pole":
            r = cat.pole_supply(e.name)
        elif kind == "roboport":
            row = cat.entity(e.name)
            r = max(row.get("construction_radius") or 0, row.get("logistic_radius") or 0)
        else:
            continue
        b = cat.box(e.name, lay.xy(e), lay.dir(e))
        gap = max(box[0] - b[2], b[0] - box[2], box[1] - b[3], b[1] - box[3], 0)
        if gap > r + 1:
            far.append(k)
    return _without(reading, far)


def reach(reading, cells, *, ghosts=False, catalog=None) -> dict:
    """{"supplied", "construction", "logistic"}: the cells of ``cells`` a standing pole
    supplies, and those in a standing roboport's construction area and logistic area, each as
    a set. The tests are the covers' own (``check_power``, ``check_robots``) over a probe on
    each cell."""
    cat = catalog or Catalog.load()
    cells = sorted(set(cells))
    if not cells:
        return {"supplied": set(), "construction": set(), "logistic": set()}
    box = (min(c[0] for c in cells), min(c[1] for c in cells),
           max(c[0] for c in cells), max(c[1] for c in cells))
    stands = _near(_standing(reading, ghosts), box, cat)
    base, _poles, _ports = join_standing(Layout(name="room", node=Node("room")), stands,
                                         catalog=cat)
    out = {}
    for what, probe, check in (
            ("supplied", PROBE_POWER, lambda lay, keys: check_power(lay, keys, catalog=cat)),
            ("construction", PROBE_ROBOTS,
             lambda lay, keys: check_robots(lay, "construction", keys, catalog=cat)),
            ("logistic", PROBE_ROBOTS,
             lambda lay, keys: check_robots(lay, "logistic", keys, catalog=cat))):
        probes = {f"probe/{x},{y}": (x, y) for x, y in cells}
        lay = base.with_entities(add=[base.entity(k, probe, c[0], c[1]) for k, c in probes.items()])
        missed = {f.where for f in check(lay, list(probes)) if f.code == "unserved"}
        out[what] = {c for k, c in probes.items() if k not in missed}
    return out


# -- rooms ---------------------------------------------------------------------------------------

def _sums(cells, box):
    """A summed table of a set of cells over a box, for counting the cells of a rectangle."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0 + 1, y1 - y0 + 1
    t = [[0] * (w + 1) for _ in range(h + 1)]
    for j in range(h):
        row, above, run = t[j + 1], t[j], 0
        for i in range(w):
            run += (x0 + i, y0 + j) in cells
            row[i + 1] = above[i + 1] + run
    return lambda ax, ay, bx, by: (t[by - y0 + 1][bx - x0 + 1] - t[ay - y0][bx - x0 + 1]
                                   - t[by - y0 + 1][ax - x0] + t[ay - y0][ax - x0])


def rooms(reading, terrain, w, h, *, area=None, pasted=None, at=(0, 0, 0), limit=40,
          ghosts=False, catalog=None) -> Rooms:
    """The free rectangles of ``w`` by ``h`` cells in ``area`` (default the reading's area):
    distinct ones (none overlaps one before it), those a roboport's construction area holds
    whole first, then nearest the area's middle, ``limit`` at most. ``pasted``: a layout still
    to be pasted at ``at`` = (x, y, rot), whose cells are taken. Each room says how many of its
    cells a standing pole supplies and a standing roboport's construction and logistic areas
    hold, the nearest standing pole, and the resources under it."""
    cat = catalog or Catalog.load()
    w, h = int(w), int(h)
    if w < 1 or h < 1:
        raise Misuse(f"rooms: a room is at least one cell each way, got {w}x{h}")
    free, unread, box = free_cells(reading, terrain, area=area, pasted=pasted, at=at, catalog=cat)
    x0, y0, x1, y1 = box
    count = _sums(free, box)
    spots = [(x, y) for y in range(y0, y1 - h + 2) for x in range(x0, x1 - w + 2)
             if (x, y) in free and count(x, y, x + w - 1, y + h - 1) == w * h]
    inside = {(i, j) for x, y in spots for i in range(x, x + w) for j in range(y, y + h)}
    got = reach(reading, inside, ghosts=ghosts, catalog=cat)
    sup, con, log = (_sums(got[k], box) for k in ("supplied", "construction", "logistic"))
    mx, my = (x0 + x1 + 1) / 2, (y0 + y1 + 1) / 2

    def rank(s):
        x, y = s
        b = (x, y, x + w - 1, y + h - 1)
        return (con(*b) != w * h, sup(*b) == 0,
                (x + w / 2 - mx) ** 2 + (y + h / 2 - my) ** 2, y, x)
    stands = _standing(reading, ghosts)
    lay = stands.layout
    poles = [(e.name, tuple(lay.xy(e))) for e in lay.entities.values()
             if cat.kind(e.name) == "electric-pole"]
    rows = []
    for x, y in sorted(spots, key=rank):
        if any(x < r.box[2] + 1 and r.box[0] < x + w and y < r.box[3] + 1 and r.box[1] < y + h
               for r in rows):
            continue
        b = (x, y, x + w - 1, y + h - 1)
        near = None
        for name, (px, py) in poles:
            gap = max(b[0] - px, px - b[2], b[1] - py, py - b[3], 0)
            if near is None or (gap, py, px) < (near[2], near[1][1], near[1][0]):
                near = (name, (px, py), gap)
        under = tuple(sorted(
            (name, n) for name, cells in terrain.resources.items()
            for n in [sum(1 for i in range(x, x + w) for j in range(y, y + h) if (i, j) in cells)]
            if n))
        rows.append(Room(b, w * h, sup(*b), con(*b), log(*b), near, under))
        if len(rows) >= int(limit):
            break
    return Rooms(tuple(rows), tuple(_room_lines(rows, w, h, box, len(free), unread, len(spots))),
                 box, len(free), unread)


def _share(n, of):
    return "all" if n == of else "none" if n == 0 else f"{n} of {of} cells"


def _room_lines(rows, w, h, box, free, unread, spots):
    whole = sum(1 for r in rows if r.construction == r.cells)
    head = (f"room {w}x{h} in {box[0]},{box[1]},{box[2]},{box[3]}: {len(rows)} distinct"
            + (f", robots construct all of {whole}" if rows else "")
            + f"; {free} free cells, a {w}x{h} fits at {plural(spots, 'cell')}"
            + (f"; {plural(unread, 'cell')} of the area outside the reading or the terrain"
               if unread else ""))
    out = [head]
    for r in rows:
        b = r.box
        pole = (f"nearest pole {r.pole[0]} {r.pole[1][0]},{r.pole[1][1]} ({r.pole[2]} off)"
                if r.pole else "no pole stands")
        out.append(f"  {b[0]},{b[1]} to {b[2]},{b[3]}  supplied {_share(r.supplied, r.cells)}  "
                   f"construction {_share(r.construction, r.cells)}  "
                   f"logistic {_share(r.logistic, r.cells)}  {pole}"
                   + ("  over " + ", ".join(f"{n} {name}" for name, n in r.under)
                      if r.under else ""))
    if not rows:
        out.append("  none: no free rectangle of that size (a resource is no obstacle; water, "
                   "cliffs, trees, rocks, nests, ungenerated ground, ghosts and what stands are)")
    return out


# -- taps ----------------------------------------------------------------------------------------

def taps(reading, terrain, *, area=None, pasted=None, at=(0, 0, 0), names=(), carrying=(),
         catalog=None) -> Taps:
    """The spots beside a standing belt, machine or chest of ``area`` where a hand and a chest
    fit: the hand's cell beside the entity and the chest's cell beyond it, both free. A belt
    is tapped from the two sides beside its run, anything else from every side. ``names``
    keeps those entities only, ``carrying`` only what holds one of those items."""
    cat = catalog or Catalog.load()
    free, _unread, box = free_cells(reading, terrain, area=area, pasted=pasted, at=at, catalog=cat)
    lay = reading.layout
    rows = []
    order = sorted(lay.entities.items(), key=lambda kv: (lay.xy(kv[1])[1], lay.xy(kv[1])[0], kv[0]))
    for key, e in order:
        s = reading.seen.get(key)
        kind = cat.kind(e.name)
        if kind not in TAPPED or (s is not None and s.state != "standing"):
            continue
        if names and e.name not in names:
            continue
        if carrying and not (set(carrying) & {i for _l, i, _n in (s.holds if s else ())}):
            continue
        x, y = lay.xy(e)
        if not (box[0] <= x <= box[2] and box[1] <= y <= box[3]):
            continue
        d = (lay.dir(e) or 0) % 16
        b = cat.box(e.name, (x, y), lay.dir(e))
        sides = []
        if kind not in BELTS or d in (0, 8):
            sides += [("w", (b[0], j)) for j in range(b[1], b[3] + 1)]
            sides += [("e", (b[2], j)) for j in range(b[1], b[3] + 1)]
        if kind not in BELTS or d in (4, 12):
            sides += [("n", (i, b[1])) for i in range(b[0], b[2] + 1)]
            sides += [("s", (i, b[3])) for i in range(b[0], b[2] + 1)]
        for side, (cx, cy) in sides:
            sx, sy = _STEP[side]
            hand, chest = (cx + sx, cy + sy), (cx + 2 * sx, cy + 2 * sy)
            if hand in free and chest in free:
                rows.append(Tap(key, e.name, (x, y), side, hand, chest, _TAKE[side], _FEED[side],
                                s.net if s else None))
    return Taps(tuple(rows), tuple(_tap_lines(rows, box)))


def _tap_lines(rows, box, most=8):
    by = {}
    for t in rows:
        by.setdefault(t.key, []).append(t)
    out = [f"taps in {box[0]},{box[1]},{box[2]},{box[3]}: {plural(len(rows), 'spot')} beside "
           f"{len(by)} {'entity' if len(by) == 1 else 'entities'}"]
    for ts in by.values():
        t = ts[0]
        out.append(f"  {t.name} {t.cell[0]},{t.cell[1]}" + (f" [{t.net}]" if t.net else "") + ": "
                   + "; ".join(f"{u.side} hand {u.hand[0]},{u.hand[1]} chest "
                               f"{u.chest[0]},{u.chest[1]}" for u in ts[:most])
                   + (f"; and {len(ts) - most} more" if len(ts) > most else ""))
    return out


def tap_plan(tap, way, *, hand="inserter", chest="iron-chest") -> tuple:
    """The two plan lines that paste a tap's hand and chest (X12): ``way`` is ``take`` (from
    the entity into the chest) or ``feed`` (from the chest into the entity)."""
    if way not in ("take", "feed"):
        raise Misuse(f"tap_plan: way is take (out of the entity) or feed (into it), got {way!r}")
    d = tap.take if way == "take" else tap.feed
    return (f"paste {hand} @{tap.hand[0]},{tap.hand[1]} {DIR_WORDS[d]}",
            f"paste {chest} @{tap.chest[0]},{tap.chest[1]}")


def _example():
    """Corpus ``sushi-red`` as a reading: its layout standing on open ground with a pole and a
    roboport beside it."""
    from fk.api import Reading, Seen, Terrain, elaborate, read_layout
    from scripts._common import corpus
    d = elaborate(corpus("sushi-red"))
    lay = read_layout(os.path.join(os.path.dirname(corpus("sushi-red")), "layout.fkp"), d)
    node = Node("reading")
    rl = Layout(name="reading", node=node)
    ents = [rl.entity(f"?/{lay.xy(e)[0]},{lay.xy(e)[1]},{e.name}", e.name, *lay.xy(e), lay.dir(e),
                      e.attrs) for e in lay.entities.values()]
    ents += [rl.entity("?/20,3,medium-electric-pole", "medium-electric-pole", 20, 3),
             rl.entity("?/30,20,roboport", "roboport", 30, 20)]
    rl = rl.with_entities(add=ents)
    area = (-4, -4, 40, 30)
    reading = Reading(area, 0, "nauvis", rl, {e.key: Seen() for e in ents})
    ground = Terrain("nauvis", area, {"water": {(x, y) for x in range(22, 27) for y in (8, 9)}},
                     {"iron-ore": {(x, y): 500 for x in range(16, 24) for y in range(12, 18)}})
    r = rooms(reading, ground, 8, 6, limit=6)
    print("\n".join(r.lines))
    t = taps(reading, ground, names=("transport-belt",), area=(3, 3, 6, 12))
    print("\n".join(t.lines))
    print("  as plan lines:", "; ".join(tap_plan(t.rows[0], "take")))


if __name__ == "__main__":
    _example()

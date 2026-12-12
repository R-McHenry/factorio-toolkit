"""fkcore.robots: robot coverage, the flow's ``cover robots`` step and its surface check (CORE-V1 §4.2).

A logistic chest (requester, provider, storage, buffer) works only inside a roboport's logistic
area, and robots build only inside a construction area of a network that holds the materials. The
V1 rehearsal found it (2026-10-20): a gear factory's requester stood half a tile outside the kit
roboport's square and got nothing.

:func:`cover_robots` puts roboports into a factory so every logistic chest of it is inside some
roboport's logistic square (``logistic_radius`` each way from its centre, catalog), a greedy set
cover over free 4x4 spots of the factory frame: the spot covering the most uncovered chests, ties
to the spot nearest the chests' centre, then north, then west. Roboports already in the layout
that are not the owner's own ``r<k>`` count as coverage and stay, and so do ``served`` squares:
the surface's main network in the factory's frame (:func:`served`, 1.2: the 0534 run's ``boot``
stood inside the kit roboport's square and got a roboport of its own anyway, from a stock of 4).
A factory without logistic chests gets none (building it is the network's job). With ``storage``
(the flow's default, ``storage-chest``) each roboport it places gets a storage chest beside it,
``<owner>/s<k>``, so what robots take up nearby is stored nearby (1.2: the run's rebuilds far
from spawn sent every taken-up item 110 tiles to the kit's chests). Run it before ``cover
power``, so the poles power the roboports too. :func:`apply_robots` returns the layout with them
and ``cover robots robots``. 1.7 (Rory, 2026-10-21: pin and patch): the committed roboports
(``pinned``) stay where they still fit and still reach a chest, so a rebuild adds roboports only
where none reaches and never moves the network that stands. 3.1 (Rory, 2026-11-08: the world
never feeds a step): the roboports that stand in the game do not decide where new ones go (2.1.3
had chained new roboports from the last diff's read); the design says, and :func:`report` (``fk
robots``) is where the standing roboports are judged against it.

:func:`report` is that read's pure half: the roboports standing on the surface (``fk robots``
reads them with :func:`lua_standing`) against the design's logistic chests, in an area or all of
them: which chests a powered roboport's logistic square covers and which not, which roboports
are redundant (every chest they reach another kept one reaches too, and taking them out splits
no network), and how many roboports :func:`cover_robots` would lay for the same chests on free
ground. It changes nothing.

:func:`check_surface` judges a composed surface: roboports join one logistic network when their
logistic squares meet (centres at most twice the radius apart on both axes); the **main** network
is the one holding a roboport outside every plot (shared infra: the kit's). Each factory's
logistic chests must be inside a square of the main network, and each of its entities inside the
main network's construction area, else a ``no-robots`` check line (never a gate). Pure, stdlib only.

90-keep (2026-11-22): an entity with a logistic condition (``set ...: logistic=``) reads the
logistic network it stands in, and outside every logistic square it reads none and stays off.
:func:`cover_robots` covers such entities like chests, and :func:`check_surface` names each one
outside every roboport's square (:func:`check_gates`), with or without a main network, so a free
surface, where the cover step places nothing, gets the line.

**Cells and reach** (SPEC G6). An entity is its origin cell (and direction); a square's test is
worked out when needed from twice the entity's centre (``cells.centre2``, whole numbers) against
twice the radius, so no half is held. A roboport square that comes from outside a layout (the
surface's network, ``served``; a read of what stands, ``standing``) is ``(x, y, radius ...)``
with (x, y) the roboport's origin cell: a roboport's sides are even, so its middle is that
cell's north-west corner and twice it is (2x, 2y). A composed surface's entities
(``compose.Placed``) are origin cells too.
"""
from __future__ import annotations

import math
import re
from collections import namedtuple
from dataclasses import dataclass

from . import cells
from . import fkp
from .compose import place_piece
from .spots import Placed, Spots as _Ground
from .elaborate import Check
from .fkp import natural_key

__all__ = ["ports", "reach", "Ports", "LOGISTIC_CHESTS", "RobotReport", "cover_robots",
           "apply_robots", "networks", "served", "check_surface", "check_gates", "is_gate",
           "OUT_OF_RANGE", "LOUD", "paste_reach",
           "lua_roboports",
           "lua_standing", "Standing", "StandingReport", "report", "minimal"]

#: the check code of an entity with a logistic condition outside every logistic area (90-keep,
#: Rory 2026-11-22: "logistic logic out of logistic range should be a loud problem")
OUT_OF_RANGE = "logistic-out-of-range"
LOUD = "LOGISTIC OUT OF RANGE"

LOGISTIC_CHESTS = frozenset({"requester-chest", "passive-provider-chest", "active-provider-chest",
                             "storage-chest", "buffer-chest"})
_OWN = re.compile(r"[rs]\d+")          # the cover's own: roboports r<k>, their storage chests s<k>
#: a roboport on the surface: its origin cell (x, y) there, no direction
_Port = namedtuple("_Port", "key name x y plot")


class RobotReport:
    def __init__(self, owner, roboports, chests, covered, uncovered, served=0, storage=(),
                 no_room=0, pinned=0, dnp=0, gates=0, gates_covered=0):
        self.owner, self.roboports, self.chests, self.covered, self.uncovered = (
            owner, roboports, chests, covered, uncovered)
        # 90-keep: the entities with a logistic condition (``logistic=``), which read a network
        # only inside a logistic square; ``chests`` and ``covered`` count the chests alone
        self.gates, self.gates_covered = gates, gates_covered
        self.served, self.storage, self.no_room = served, list(storage), no_room
        self.pinned = pinned           # of ``roboports``, the committed ones kept where they stand
        self.dnp = dnp                 # of ``roboports``, the ones only DNP chests need (91)
        self.checks = [Check(OUT_OF_RANGE if why.startswith(LOUD) else "no-robots", key, why)
                       for key, why in uncovered]

    def summary(self):
        text = f"cover {self.owner} robots: {len(self.roboports)} roboports"
        if self.pinned:
            text += f" ({self.pinned} kept where they stand)"
        if self.dnp:
            text += f" ({self.dnp} only for DNP chests, laid out, not built)"
        if self.storage or self.no_room:
            text += f", {len(self.storage)} storage chests beside them"
            if self.no_room:
                text += f" ({self.no_room} with no free tile beside it)"
        text += f"; {self.covered}/{self.chests} logistic chests inside a logistic area"
        if self.served:
            text += f" ({self.served} of them in the surface network's)"
        if self.gates:
            text += f"; {self.gates_covered}/{self.gates} logistic= gates inside one"
        return text


def _radius(cat, name, field):
    row = cat.entity(name)
    return float(row.get(field) or 0)


def _inside(a2, b2, r):
    """Doubled point ``a2`` inside the square of radius ``r`` round doubled point ``b2``."""
    return abs(a2[0] - b2[0]) <= 2 * r and abs(a2[1] - b2[1]) <= 2 * r


def _mid2(cat, name, cell, d=None):
    """Twice the centre of an entity of ``name`` at origin ``cell`` facing ``d`` (a rail piece's
    cell is its game position; a prototype the catalog lacks is one cell)."""
    if not cat.has_entity(name):
        return cells.centre2(tuple(cell))
    if cat.is_rail(name):
        return 2 * cell[0], 2 * cell[1]
    return cells.centre2(tuple(cell), cat.size(name), d)


def _ent2(cat, e, node):
    """Twice the centre of a layout entity of ``node``."""
    return _mid2(cat, e.name, e.xy(node), e.d(node))


def _at2(cat, e):
    """Twice the centre of a composed entity (``compose.Placed``, ``_Port``, :class:`Standing`):
    its origin cell ``x``, ``y`` and its ``dir``."""
    return _mid2(cat, e.name, (e.x, e.y), getattr(e, "dir", None))  # scan: origin cell, direction


def _sq2(x, y):
    """Twice the middle of a roboport square given by the roboport's origin cell (even sides)."""
    return 2 * x, 2 * y


def _is_own(e, owner):
    return e.owner == owner and _OWN.fullmatch(e.key[len(owner) + 1:]) is not None


def is_gate(e):
    """Entity ``e`` carries a logistic condition (``set ...: logistic=ITEM<N``): it
    reads the logistic network it stands in, and outside every logistic square it reads none and
    stays off for good (90-keep, 11-22: Mall1's capped hands more than 25 tiles from its one
    roboport had ``logistic_network == nil`` and ``disabled_by_control_behavior``)."""
    return bool(e.attrs.get("logistic")) and not e.attrs.get("dnp")


def cover_robots(lay, cat, owner="robots", keep_out=(), roboport="roboport", served=(),
                 storage=None, pinned=(), trim=True, gates=None):
    """-> (new Entities: roboports keyed ``<owner>/r<k>`` and, with ``storage`` (a chest
    prototype), a storage chest beside each keyed ``<owner>/s<k>``; RobotReport); every entity
    is of ``lay.node``. ``served``: [(x, y, radius)] logistic squares of the surface's network
    in this factory's frame, (x, y) a roboport's origin cell (:func:`served`).
    ``pinned``: the committed .fkp's own ``r<k>`` / ``s<k>``, entities of ``lay.node`` (1.7, pin
    and patch): a roboport
    that still fits and still reaches a chest of the factory stays where it stands, and so does
    its storage chest where that still fits; new roboports go only where no kept one reaches.
    Pure: nothing of the world comes in (3.1; whether robots can reach a new roboport is the
    diff's ``UNREACHED`` and report_bom's ``REACH`` to say).

    91-stage-cover (staging a design with ``dnp``, 11-22): the roboports are laid for every
    chest, the DNP ones too, so a stage has them where the full design has them; a roboport
    that no built chest needs and that reaches a DNP chest nothing built reaches comes with
    ``dnp=1`` (and its storage chest; ``cover power`` then leaves the poles only it needs DNP).
    4.0.22 laid none for DNP chests and kept a committed one built while any built chest was
    in its square (t1, 11-22: a roboport of the kit's few, for four chests of a later stage).
    The report counts the built chests, as before. ``trim`` False: every roboport is built (the
    network always there, as ``cover power --trim off`` keeps the grid).

    90-keep: an entity with a logistic condition (``logistic=``) is covered like a chest, and a
    DNP one like a DNP chest; the report counts the built ones apart (``gates``,
    ``gates_covered``) and one no spot reaches is ``logistic-out-of-range``. ``gates``: their
    keys where the caller knows them better than the layout's attributes do (the flow lays
    circuits after this step), None to read ``logistic`` off the entities."""
    node = lay.node
    r = _radius(cat, roboport, "logistic_radius")
    ents = sorted(lay.entities.values(), key=lambda e: natural_key(e.key))
    # 2.0.63: a DNP chest asks for no robots, and a DNP roboport serves none (never built).
    # 91: they are laid out for all the same (``every``, ``standing``)
    # 90-keep: an entity with a logistic condition is covered like a chest, a DNP one like a DNP
    # chest (laid out for; its roboport DNP while only DNP things need it)
    gated = [e for e in ents if e.name not in LOGISTIC_CHESTS and not _is_own(e, owner)
             and cat.kind(e.name) != "roboport"
             and (bool(e.attrs.get("logistic")) if gates is None else e.key in gates)]
    gate_keys = {e.key for e in gated}
    every = sorted([e for e in ents if e.name in LOGISTIC_CHESTS and not _is_own(e, owner)]
                   + gated, key=lambda e: natural_key(e.key))
    standing = [e for e in ents if cat.kind(e.name) == "roboport" and not _is_own(e, owner)]
    built_chests = [e for e in every if not e.attrs.get("dnp")]
    built_ports = [e for e in standing if not e.attrs.get("dnp")]
    chests, existing = every, standing
    mid = {c.key: _ent2(cat, c, node) for c in every}      # twice each chest's centre

    def at(c):
        return mid[c.key]

    outside = [c for c in chests
               if any(_inside(at(c), _sq2(sx, sy), sr) for sx, sy, sr in served)]
    taken = {}
    for e in ents:
        if _is_own(e, owner):
            continue
        for t in lay.cells(cat, e):
            taken[t] = e.key
    w, h = cat.size(roboport)
    ground = _Ground(taken, set(map(tuple, keep_out)), fkp.extent(lay), (w, h))
    avoid = _hands_and_fronts(cat, ents, node) if storage else set()
    old = {e.key[len(owner) + 1:]: e for e in pinned if _is_own(e, owner)}
    kept, kept_chests = [], {}
    for local in sorted((k for k in old if k.startswith("r")), key=natural_key):
        e = old[local]
        try:
            tiles = lay.cells(cat, e)
        except fkp.Mismatch:
            raise                    # an entity of another node: the caller's to fix
        except (KeyError, ValueError):
            continue
        spot = (min(x for x, _y in tiles), min(y for _x, y in tiles))
        if e.name != roboport or not ground.free(spot) or not any(
                _inside(at(c), _ent2(cat, e, node), r) for c in chests):
            continue
        ground.place(spot)
        kept.append((int(local[1:]), spot, lay.xy(e), _ent2(cat, e, node)))
    for k, _spot, _cell, _p2 in kept:
        c = old.get(f"s{k}")
        if c is None or not storage or c.name != storage:
            continue
        try:
            tile = min(lay.cells(cat, c))
        except fkp.Mismatch:
            raise
        except (KeyError, ValueError):
            continue
        if _free_tile(ground, tile, avoid):
            ground.placed.add(tile)
            kept_chests[k] = tile
    left = [c for c in chests if c not in outside
            and not any(_inside(at(c), _ent2(cat, p, node), r) for p in existing)
            and not any(_inside(at(c), p2, r) for _k, _s, _c, p2 in kept)]
    placed = []
    left = _lay(ground, left, r, w, h, placed, at)
    # 91: what is built of them. A built chest a DNP roboport of the layout alone reaches (never
    # built) gets a roboport of its own, as before
    def reached(c, squares):
        return any(_inside(at(c), p2, r) for p2 in squares)

    fixed = [_ent2(cat, p, node) for p in built_ports]
    need = [c for c in built_chests if c not in outside and not reached(c, fixed)]
    lone = [c for c in need if not reached(c, [p2 for _k, _s, _c, p2 in kept]
                                           + [p2 for _s, _c, p2 in placed])]
    lone_left = _lay(ground, lone, r, w, h, placed, at) if lone else []
    placed.sort(key=lambda p: (p[2][1], p[2][0]))           # north to south, by their middles
    top = max([k for k, *_rest in kept] + [-1]) + 1      # new ones are numbered after the kept
    ports = [(k, spot, cell, p2) for k, spot, cell, p2 in kept] + \
            [(top + k, spot, cell, p2) for k, (spot, cell, p2) in enumerate(placed)]
    # a roboport goes DNP, the newest first, when every built chest is in another built square
    # without it and it reaches a DNP chest that nothing of the layout or the surface reaches
    asleep = set()
    waiting = [c for c in every if c.attrs.get("dnp") and c not in outside
               and not reached(c, [_ent2(cat, p, node) for p in standing])]
    for k, _spot, _cell, p2 in sorted(ports, reverse=True) if trim else ():
        if not _reached_any(waiting, p2, r, at):
            continue
        rest = [q2 for pk, _s, _c, q2 in ports if pk != k and pk not in asleep]
        if all(reached(c, rest) for c in need):
            asleep.add(k)
    news = [lay.entity(f"{owner}/r{k}", roboport, cell[0], cell[1],
                       attrs={"dnp": 1} if k in asleep else {})
            for k, _spot, cell, _p2 in ports]
    chests_out, no_room = [], 0
    if storage:
        for k, spot, _cell, _p2 in ports:
            tile = kept_chests.get(k) or _beside(ground, spot, avoid)
            if tile is None:
                no_room += 1
                continue
            ground.placed.add(tile)
            chests_out.append(lay.entity(f"{owner}/s{k}", storage, tile[0], tile[1],
                                         attrs={"dnp": 1} if k in asleep else {}))
    why = "no free 4x4 spot inside the factory's frame reaches it"
    dark = [c for c in built_chests if c in left or c in lone_left]
    uncovered = [(c.key, (f"{LOUD}: its logistic condition reads no network, so it never "
                          f"fires; {why}" if c.key in gate_keys else why)) for c in dark]
    boxes = [c for c in built_chests if c.key not in gate_keys]      # the chests alone
    dark_gates = sum(1 for c in dark if c.key in gate_keys)
    rep = RobotReport(owner, [e.key for e in news], len(boxes),
                      len(boxes) - (len(dark) - dark_gates), uncovered,
                      served=sum(1 for c in outside if not c.attrs.get("dnp")
                                 and c.key not in gate_keys),
                      storage=[e.key for e in chests_out], no_room=no_room, pinned=len(kept),
                      dnp=len(asleep), gates=len(built_chests) - len(boxes),
                      gates_covered=len(built_chests) - len(boxes) - dark_gates)
    return news + chests_out, rep


def _reached_any(chests, p2, r, at):
    return any(_inside(at(c), p2, r) for c in chests)


def _lay(ground, left, r, w, h, placed, at):
    """The greedy cover of :func:`cover_robots`: roboports on free spots of ``ground`` until
    every chest of ``left`` is in a square, each the spot reaching the most chests still left
    (ties: nearest their centre, then north, then west), appended to ``placed`` [(spot, origin
    cell, twice its middle)]. ``at(chest)``: twice the chest's centre. Distances are doubled
    (``spots``). -> the chests no free spot reaches."""
    left = list(left)
    if left:
        cx = sum(at(c)[0] for c in left) / len(left)
        cy = sum(at(c)[1] for c in left) / len(left)
    reach = 2 * math.ceil(r)                    # scan: the radius in whole cells, doubled
    while left:
        best = None
        # every spot whose square can reach a chest left (the scan's edges, in whole cells)
        x0 = (min(at(c)[0] for c in left) - reach) // 2 - w - 1  # scan: doubled reach
        x1 = (max(at(c)[0] for c in left) + reach) // 2 + 1  # scan: doubled reach
        y0 = (min(at(c)[1] for c in left) - reach) // 2 - h - 1  # scan: doubled reach
        y1 = (max(at(c)[1] for c in left) + reach) // 2 + 1  # scan: doubled reach
        for j in range(y0, y1 + 1):
            for i in range(x0, x1 + 1):
                if not ground.free((i, j)):
                    continue
                p2 = ground.centre2((i, j))
                n = sum(1 for c in left if _inside(at(c), p2, r))
                if not n:
                    continue
                score = (-n, (p2[0] - cx) ** 2 + (p2[1] - cy) ** 2, j, i)
                if best is None or score < best[0]:
                    best = (score, (i, j))
        if best is None:
            break
        spot = best[1]
        ground.place(spot)
        p2 = ground.centre2(spot)
        placed.append((spot, ground.origin(spot), p2))
        left = [c for c in left if not _inside(at(c), p2, r)]
    return left


# -- roboports as a tool (12-08) ------------------------------------------------------------------
@dataclass
class Ports(Placed):
    """What :func:`ports` returns (``spots.Placed``): ``ports`` (its ``new``), the roboports to
    add, keys ``<owner>/port<k>``; ``uncovered`` (its ``missed``), [(chest key, reason)] for each
    chest no roboport's logistic area reaches; ``bill``, {item: count} of the new roboports.
    ``set_aside``: the keys of the layout's roboports outside ``keep``, laid without. ``cover``:
    the ``cover <owner> robots`` record. ``layout.with_(result)`` takes all of it in."""
    @property
    def ports(self):
        return self.new

    @property
    def uncovered(self):
        return self.missed


def _is_port(cat, name):
    return cat.has_entity(name) and cat.kind(name) == "roboport"


def ports(layout, cat, *, kinds=("roboport",), chests=None, keep=None, network=None,
          owner="robots", keep_out=()):
    """The roboports ``layout`` needs so every chest is inside some roboport's logistic area,
    as a :class:`Ports` result; ``layout`` is not changed.

    ``chests``: the keys (or entities) of the layout to cover; None: every logistic chest and
    every entity with a logistic condition (``logistic=``). ``keep``: the layout's roboports that
    stand (keys or entities; None: every one); one outside it is laid without (``set_aside``).
    ``network``: [(x, y, logistic radius)] squares of a network outside the layout (the
    surface's, in this frame: ``served``; (x, y) a roboport's origin cell) that reach chests
    already. ``kinds``: the roboport
    kinds allowed, first preferred; a later kind only for the chests no free spot of the first
    reaches. ``owner``: the new keys, ``<owner>/port<k>`` after the layout's own (a build does not
    carry them over from the committed layout, as it does not the old step's ``r<k>``: each
    build lays them again, the same ones for the same layout). ``keep_out``:
    cells no roboport may use. The search is :func:`cover_robots`' greedy one (the spot reaching
    the most chests left, ties nearest their centre, then north, then west) inside the layout's
    frame, on ``spots.Spots``.

    Pure geometry: no game, stock or avail read, nothing written, no storage chest, nothing
    marked or read DNP. Raises ValueError on a kind that is not a roboport or a key that is not
    the layout's."""
    from . import material
    kinds = tuple(dict.fromkeys((kinds,) if isinstance(kinds, str) else kinds))
    if not kinds:
        raise ValueError("ports: name a roboport kind")
    for k in kinds:
        if not _is_port(cat, k):
            raise ValueError(f"ports: {k} is not a roboport")
    if not owner or "/" in owner or " " in owner or owner.startswith("~"):
        raise ValueError(f"ports: owner {owner!r} is one word")
    rec = layout.covers.get(owner)
    if owner in layout.insts or (rec is not None and rec.kind != "robots"):
        raise ValueError(f"ports: owner {owner} is an instance or another cover of "
                         f"{layout.name}")
    ents = layout.entities
    node = layout.node
    have = {k for k, e in ents.items() if _is_port(cat, e.name)}
    kept = set(have) if keep is None else {getattr(k, "key", k) for k in keep}
    if kept - have:
        bad = sorted(kept - have, key=natural_key)
        raise ValueError(f"ports: keep names {', '.join(bad[:4])}, not a roboport of "
                         f"{layout.name}")
    if chests is None:
        todo = [e for e in ents.values() if e.name in LOGISTIC_CHESTS or (
            e.attrs.get("logistic") and not _is_port(cat, e.name))]
    else:
        keys = [getattr(c, "key", c) for c in chests]
        bad = [k for k in keys if k not in ents]
        if bad:
            raise ValueError(f"ports: chests names {', '.join(bad[:4])}, not in {layout.name}")
        todo = [ents[k] for k in dict.fromkeys(keys)]
    todo.sort(key=lambda e: natural_key(e.key))
    aside = sorted(have - kept, key=natural_key)
    taken = {}
    for k, e in ents.items():
        if k in have and k not in kept:
            continue
        try:
            for t in layout.cells(cat, e):
                taken[t] = k
        except fkp.Mismatch:
            raise                    # an entity of another node: the caller's to fix
        except (KeyError, ValueError):
            continue
    squares = [(_ent2(cat, ents[k], node), _radius(cat, ents[k].name, "logistic_radius"))
               for k in sorted(kept, key=natural_key)]
    squares += [(_sq2(sx, sy), float(sr)) for sx, sy, sr in network or ()]
    mid = {c.key: _ent2(cat, c, node) for c in todo}

    def at(c):
        return mid[c.key]

    left = [c for c in todo if not any(_inside(at(c), s2, sr) for s2, sr in squares)]
    placed, tiles = [], set()
    keep_out = {(x, y) for x, y in keep_out}
    for kind in kinds:
        if not left:
            break
        w, h = cat.size(kind)
        ground = _Ground(taken, keep_out, fkp.extent(layout), (w, h))
        ground.placed = tiles                    # one set of cells the roboports stand on
        got = []
        left = _lay(ground, left, _radius(cat, kind, "logistic_radius"), w, h, got, at)
        placed += [(cell, p2, kind) for _spot, cell, p2 in got]
    used = [int(m.group(1)) for k in ents
            if (m := re.fullmatch(re.escape(owner) + r"/port(\d+)", k))]
    first = max(used, default=-1) + 1
    placed.sort(key=lambda p: (p[1][1], p[1][0], p[2]))     # by their middles, north first
    new = [layout.entity(f"{owner}/port{first + i}", kind, cell[0], cell[1], attrs={})
           for i, (cell, _p2, kind) in enumerate(placed)]
    why = (f"no free spot of {', '.join(kinds)} inside the frame reaches it with its logistic "
           "area")
    return Ports(new=new, missed=[(c.key, why) for c in left], bill=material.bill_of(cat, new),
                 counts={"chests": len(todo), "covered": len(todo) - len(left),
                         "networks": len(networks([ents[k] for k in kept] + new, cat,
                                                  node))},
                 set_aside=aside, cover=fkp.Cover(owner, "robots", {"roboport": kinds[0]}))


def reach(layout, cat, roboports=None):
    """The entities of ``layout`` no roboport's construction area reaches (their centre outside
    every construction square), in key order: what robots of these roboports never build.
    ``roboports``: entities (the layout's own and :func:`ports`' new ones, say); None: the
    layout's roboports. Pure geometry: whether a roboport is powered or joined is not asked."""
    node = layout.node
    if roboports is None:
        roboports = [e for e in layout.entities.values() if _is_port(cat, e.name)]
    sq = [(_ent2(cat, p, node), _radius(cat, p.name, "construction_radius"))
          for p in roboports]
    return [e for e in sorted(layout.entities.values(), key=lambda e: natural_key(e.key))
            if not any(_inside(_ent2(cat, e, node), p2, r) for p2, r in sq)]


def paste_reach(rows, standing, cat):
    """REACH (2.1.3; ``reach`` until 12-08): of ``rows`` [(key, name, x, y[, dir])], what the
    paste lays (origin cells), the ones outside every construction area that stands or that the
    paste's own roboports give it. ``standing``: [(x, y, logistic radius, construction radius)]
    of the roboports that stand with power, (x, y) each one's origin cell. A roboport of the
    paste gives its construction area once it is inside one that stands (robots build it) and
    its logistic square meets that network's (it joins it, and its robots work from it), and so
    on outward. -> the rows out of reach, the
    paste's roboports among them first."""
    ports, todo = _grow(rows, [(_sq2(x, y), lr, cr) for x, y, lr, cr in standing], cat)
    out = [row for row in rows if not _built(ports, _row2(cat, row))]
    return sorted(out, key=lambda row: (row not in todo, natural_key(row[0] or "")))


def _row2(cat, row):
    """Twice the centre of a row (key, name, x, y[, dir]): its origin cell."""
    return _mid2(cat, row[1], (row[2], row[3]), row[4] if len(row) > 4 else None)


def _built(ports, a2):
    """Doubled point ``a2`` inside the construction area of some port (p2, lr, cr)."""
    return any(_inside(a2, p2, cr) for p2, _lr, cr in ports)


def _grow(rows, standing, cat):
    """The areas ``standing`` [(p2, lr, cr)] (p2 twice a roboport's middle) gives, grown by the
    roboports among ``rows`` that join it (:func:`paste_reach`): -> ([(p2, lr, cr)] every
    roboport that works, [the roboport rows that never join])."""
    ports = [(tuple(p2), float(lr), float(cr)) for p2, lr, cr in standing]

    def radii(name):
        row = cat.entity(name) if cat.has_entity(name) else {}
        return float(row.get("logistic_radius") or 0), float(row.get("construction_radius") or 0)

    todo = [row for row in rows if cat.has_entity(row[1]) and cat.kind(row[1]) == "roboport"]
    grew = True
    while grew:
        grew = False
        for row in list(todo):
            lr, cr = radii(row[1])
            a2 = _row2(cat, row)
            if _built(ports, a2) and any(_inside(a2, p2, lr + plr) for p2, plr, _cr in ports):
                ports.append((a2, lr, cr))
                todo.remove(row)
                grew = True
    return ports, todo


def lua_roboports(surface, force, tag):
    """Lua writing ``fk5/<tag>.json``: [[x, y, logistic radius, construction radius]] of every
    roboport of ``force`` on ``surface`` that stands with power (its cell transmits); it replies
    with the count. A free read. x, y: the game's position, which for a roboport (even sides) is
    its origin cell's numbers, as :func:`paste_reach` takes them."""
    q = (lambda t: "'" + str(t).replace("\\", "\\\\").replace("'", "\\'") + "'")
    return f"""
local s, f = game.get_surface({q(surface)}), game.forces[{q(force)}]
if not s or not f then rcon.print('no surface or force') return end
local out = {{}}
for _, r in pairs(s.find_entities_filtered{{type = 'roboport', force = f}}) do
  local c = r.logistic_cell
  if c and c.transmitting and c.construction_radius > 0 then
    out[#out + 1] = {{r.position.x, r.position.y, c.logistic_radius, c.construction_radius}}
  end
end
helpers.write_file('fk5/{tag}.json', helpers.table_to_json(out), false)
rcon.print(#out)
"""


def _free_tile(ground, t, avoid):
    """True when a 1x1 chest fits on tile ``t``: inside the frame, on no entity, keep-out or
    placed tile, and off ``avoid``."""
    b = ground.bounds
    if b is not None and not cells.in_box(b, t):
        return False
    return not (t in ground.taken or t in ground.keep_out or t in ground.placed or t in avoid)


def _hands_and_fronts(cat, ents, node):
    """Cells a chest beside a roboport keeps off: where an inserter picks or drops, where a drill
    drops, where a belt points (``fkcore.route``'s ground rules). The router's side holds
    centres: the entities (of ``node``) go across by ``fkcore.centres``; what comes back is
    cells."""
    from . import centres, route
    rows = [centres.entity_in(cat, e, node) for e in ents]
    return set(route._hand_tiles(cat, rows)) | set(route._belt_fronts(cat, rows))


def _beside(ground, spot, avoid):
    """The first free tile around a roboport's footprint (north row west to east, then the east,
    south and west sides), inside the frame, on no entity, keep-out or placed tile; else None."""
    i, j, w, h = spot[0], spot[1], ground.pw, ground.ph
    ring = ([(x, j - 1) for x in range(i - 1, i + w + 1)]
            + [(i + w, y) for y in range(j, j + h)]
            + [(x, j + h) for x in range(i + w, i - 2, -1)]
            + [(i - 1, y) for y in range(j + h - 1, j - 1, -1)])
    for t in ring:
        if _free_tile(ground, t, avoid):
            return t
    return None


def apply_robots(lay, cat, owner="robots", keep_out=(), roboport="roboport", served=(),
                 storage=None, pinned=(), trim=True, gates=None):
    """A new Layout: ``lay`` without ``owner``'s previous roboports and storage chests, with the
    new ones (the pinned ones that stay among them)."""
    news, rep = cover_robots(lay, cat, owner, keep_out, roboport, served, storage, pinned,
                             trim, gates)
    out = lay.copy()
    out.entities = {k: e for k, e in out.entities.items() if not _is_own(e, owner)}
    if news or owner in out.covers:
        old = out.covers.get(owner)
        params = dict(old.params) if old is not None else {}
        params["roboport"] = roboport
        out.covers[owner] = fkp.Cover(owner, "robots", params)
    for e in news:
        out.add(e)
    return out, rep


def served(places, infra, layouts, factory, cat):
    """[(x, y, logistic radius)] in ``factory``'s frame, (x, y) a roboport's origin cell there:
    the roboports of the surface's main network (the one holding a roboport outside every plot,
    as :func:`check_surface` judges it) that stand outside ``factory`` and whose logistic square
    reaches its frame. ``places``: {factory: surface.Place}; ``infra``: the surface .fkp's own
    entities, each read in its own node (the surface layout's); ``layouts``: {factory: Layout} as
    laid out so far. A factory's roboport comes onto the surface as ``compose`` places it
    (``place_piece``), and one on the surface into the factory's frame by the inverse of the
    plot's placement."""
    ports = []
    for e in infra:
        if cat.has_entity(e.name) and cat.kind(e.name) == "roboport":
            x, y = e.xy(e.node)
            ports.append(_Port(e.key, e.name, x, y, None))
    for name, lay in sorted(layouts.items()):
        p = places.get(name)
        if p is None or not lay.box:
            continue
        for e in lay.entities.values():
            if cat.has_entity(e.name) and cat.kind(e.name) == "roboport" \
                    and not e.attrs.get("dnp"):
                (x, y), _d = place_piece(cat, e.name, lay.xy(e), lay.dir(e),
                                         p.transform())
                ports.append(_Port(f"{name}/{e.key}", e.name, x, y, name))
    main = next((n for n in networks(ports, cat) if any(q.plot is None for q in n)), None)
    me, lay = places.get(factory), layouts.get(factory)
    if main is None or me is None or lay is None or not lay.box:
        return []
    x0, y0, x1, y1 = fkp.extent(lay)
    back = me.transform().inverse()
    out = []
    for q in main:
        if q.plot == factory:
            continue
        # its box on the surface, into the factory's frame cell by cell; its origin there
        b = cat.box(q.name, (q.x, q.y))
        fb = back.box(b)
        f = cells.north_box(cat.size(q.name))
        cell = (fb[0] - f[0], fb[1] - f[1])
        r = _radius(cat, q.name, "logistic_radius")
        fx2, fy2 = _mid2(cat, q.name, cell)
        # its square against the frame's cells, doubled
        if fx2 + 2 * r >= 2 * x0 and fx2 - 2 * r <= 2 * x1 + 2 \
                and fy2 + 2 * r >= 2 * y0 and fy2 - 2 * r <= 2 * y1 + 2:
            out.append((cell[0], cell[1], r))
    return out


def networks(ents, cat, node=None):
    """Logistic networks of roboports: [[entities]], joined when their logistic squares meet.
    ``ents``: layout entities of ``node``, or (``node`` None) composed ones (``compose.Placed``,
    an origin cell ``x``, ``y``)."""
    ports = sorted((e for e in ents if cat.kind(e.name) == "roboport"),
                   key=lambda e: natural_key(e.key))
    mid = [_at2(cat, e) if node is None else _ent2(cat, e, node) for e in ports]
    parent = list(range(len(ports)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for i, a in enumerate(ports):
        ra = _radius(cat, a.name, "logistic_radius")
        for j in range(i + 1, len(ports)):
            b = ports[j]
            reach = ra + _radius(cat, b.name, "logistic_radius")
            if _inside(mid[i], mid[j], reach):
                ri, rj = find(i), find(j)
                if ri != rj:
                    parent[max(ri, rj)] = min(ri, rj)
    groups = {}
    for i, p in enumerate(ports):
        groups.setdefault(find(i), []).append(p)
    return [groups[k] for k in sorted(groups)]


# -- fk robots: what stands against the design (3.1, a pure read) ---------------------------------
@dataclass
class Standing:
    """One roboport standing on the surface, as ``fk robots`` reads it (:func:`lua_standing`):
    its origin cell (x, y) on the map (:func:`standing_rows` takes the game's position in by
    ``cat.origin_of``)."""
    name: str
    x: int
    y: int
    lr: float                       # logistic radius (tiles each way from the centre)
    cr: float                       # construction radius
    powered: bool                   # its logistic cell transmits (robots work from it)

    @property
    def at(self):
        return f"{self.x},{self.y}"


def lua_standing(surface, force, tag, area=None):
    """Lua writing ``fk5/<tag>.json``: [[name, x, y, logistic radius, construction radius,
    powered]] of every roboport of ``force`` on ``surface`` (x, y its game position; inside
    ``area`` (x0, y0, x1, y1), its first and last cells, when given); it replies with the count.
    A free read, nothing changed."""
    q = (lambda t: "'" + str(t).replace("\\", "\\\\").replace("'", "\\'") + "'")
    filt = f"type = 'roboport', force = f"
    if area is not None:
        x0, y0, x1, y1 = area
        # the game's area: from the first cell's corner to the last cell's far corner
        filt += f", area = {{{{{x0}, {y0}}}, {{{x1 + 1}, {y1 + 1}}}}}"
    return f"""
local s, f = game.get_surface({q(surface)}), game.forces[{q(force)}]
if not s or not f then rcon.print('no surface or force') return end
local out = {{}}
for _, r in pairs(s.find_entities_filtered{{{filt}}}) do
  local c = r.logistic_cell
  local lr, cr, on = 0, 0, false
  if c then lr, cr, on = c.logistic_radius, c.construction_radius, c.transmitting and true or false end
  out[#out + 1] = {{r.name, r.position.x, r.position.y, lr, cr, on}}
end
helpers.write_file('fk5/{tag}.json', helpers.table_to_json(out), false)
rcon.print(#out)
"""


def standing_rows(rows, cat):
    """The read's rows -> [Standing], each at its origin cell (the game's position in by
    ``cat.origin_of``; a name the catalog lacks, the cell under it); a radius the game gave as 0
    (no cell) is the catalog's."""
    out = []
    for row in rows if isinstance(rows, list) else []:
        if len(row) < 6:
            continue
        name, x, y, lr, cr, on = row[:6]
        lr = float(lr) or (_radius(cat, name, "logistic_radius") if cat.has_entity(name) else 0.0)
        cr = float(cr) or (_radius(cat, name, "construction_radius") if cat.has_entity(name)
                           else 0.0)
        cx, cy = (cat.origin_of(str(name), float(x), float(y)) if cat.has_entity(str(name))
                  else cells.cell_of(float(x), float(y)))
        out.append(Standing(str(name), cx, cy, lr, cr, bool(on)))
    return sorted(out, key=lambda p: _at2(cat, p)[::-1])


def _square_meets(cat, p, area):
    """The logistic square of standing ``p`` meets the box ``area`` (first and last cells) with
    positive area, doubled."""
    x0, y0, x1, y1 = area
    p2 = _at2(cat, p)
    r2 = 2 * p.lr
    return (p2[0] - r2 < 2 * x1 + 2 and p2[0] + r2 > 2 * x0
            and p2[1] - r2 < 2 * y1 + 2 and p2[1] + r2 > 2 * y0)


def _groups_of(cat, ports):
    """Logistic networks among ``ports`` [Standing]: joined when their logistic squares meet."""
    parent = list(range(len(ports)))
    mid = [_at2(cat, p) for p in ports]

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for i, a in enumerate(ports):
        for j in range(i + 1, len(ports)):
            b = ports[j]
            if _inside(mid[i], mid[j], a.lr + b.lr):
                ri, rj = find(i), find(j)
                if ri != rj:
                    parent[max(ri, rj)] = min(ri, rj)
    return len({find(i) for i in range(len(ports))})


@dataclass
class StandingReport:
    area: tuple | None              # first and last cells
    standing: list                  # [Standing] that serve the area (their square meets it)
    chests: list                    # [(key, name, x, y)] the design's logistic chests there
    covered: dict                   # chest key -> [Standing] powered ones whose square holds it
    redundant: list                 # [Standing] powered ones the rest cover for
    minimal: list                   # [(x, y)] cover_robots' roboports for these chests alone
    networks: int                   # among the powered ones

    @property
    def powered(self):
        return [p for p in self.standing if p.powered]

    @property
    def unpowered(self):
        return [p for p in self.standing if not p.powered]

    @property
    def uncovered(self):
        return [c for c in self.chests if not self.covered.get(c[0])]

    def lines(self, surface, show=8):
        def few(items):
            return "; ".join(items[:show]) + (f"; ... {len(items) - show} more"
                                               if len(items) > show else "")
        where = f" area {cells.area_text(self.area)}" if self.area else ""
        n, on = len(self.standing), len(self.powered)
        out = [f"robots {surface}{where}: {n} roboport{'s' if n != 1 else ''} stand ({on} with "
               f"power, {self.networks} network{'s' if self.networks != 1 else ''}); "
               f"{len(self.chests)} logistic chests in the design"]
        if not self.chests:
            out.append("  no logistic chest to cover here: every roboport is redundant for them")
        else:
            bad = self.uncovered
            out.append(f"  covered: {len(self.chests) - len(bad)} of {len(self.chests)} chests "
                       f"inside a powered roboport's logistic square"
                       + ("" if not bad else "; uncovered: " + few(
                           [f"{k.split(':', 1)[-1]} at {x},{y}" for k, _n, x, y in bad])))
        idle = [p for p in self.redundant if not any(p in v for v in self.covered.values())]
        out.append(f"  redundant: {len(self.redundant)} of the {on} powered (every chest they "
                   f"reach another reaches too; taking them out splits no network)"
                   + (f", {len(idle)} of them reach no chest" if idle else "")
                   + (": " + few([p.at for p in self.redundant]) if self.redundant else ""))
        if self.chests:
            out.append(f"  minimal: {len(self.minimal)} roboport"
                       f"{'s' if len(self.minimal) != 1 else ''}"
                       f" would cover every chest (cover robots on these chests alone, free "
                       f"ground): " + few([f"{x},{y}" for x, y in self.minimal]))
        if self.unpowered:
            out.append(f"  without power: {len(self.unpowered)} (they serve nothing): "
                       + few([p.at for p in self.unpowered]))
        out.append("  nothing changed: the design says where roboports go (cover robots); a "
                   "roboport the design does not have is the diff's difference")
        return out


def minimal(chests, cat, roboport="roboport"):
    """[(x, y)] the origin cells of the roboports :func:`cover_robots` lays for ``chests``
    [(key, name, x, y)] (origin cells) alone, on free ground round them (nothing else of the
    design or the world in the way)."""
    if not chests:
        return []
    r = _radius(cat, roboport, "logistic_radius")
    w, h = cat.size(roboport)
    pad = int(r) + max(w, h) + 1
    x0 = min(c[2] for c in chests) - pad
    y0 = min(c[3] for c in chests) - pad
    x1 = max(c[2] for c in chests) + pad + 1
    y1 = max(c[3] for c in chests) + pad + 1
    text = (f"fkp 2 factory chests\nbox 0,0 {x1 - x0 - 1},{y1 - y0 - 1}\n"
            "inst m Literal origin 0,0 rot 0 sig -\n")
    for k, (_key, name, x, y) in enumerate(chests):
        name = name if name in LOGISTIC_CHESTS else "passive-provider-chest"
        text += f"e m/c{k} {name} {x - x0},{y - y0}\n"
    lay = fkp.loads(text)
    news, _rep = cover_robots(lay, cat, roboport=roboport)
    return sorted((lay.xy(e)[0] + x0, lay.xy(e)[1] + y0) for e in news
                  if cat.kind(e.name) == "roboport")


def report(standing, chests, cat, area=None, roboport="roboport") -> StandingReport:
    """The surface's roboports ``standing`` [Standing] against the design's logistic ``chests``
    [(key, name, x, y)], both origin cells on the map. With ``area`` (x0, y0, x1, y1), its first
    and last cells: the chests inside it and the roboports whose logistic square meets it.
    Coverage counts powered roboports; a redundant one is a powered roboport every chest of which
    another kept one covers, taken out one by one (fewest chests first) while the network count
    stays. The minimal set is :func:`minimal` on the same chests. Pure, changes nothing."""
    def chest2(c):
        return _mid2(cat, c[1], (c[2], c[3]))

    if area is not None:
        x0, y0, x1, y1 = area
        chests = [c for c in chests if 2 * x0 <= chest2(c)[0] < 2 * x1 + 2
                  and 2 * y0 <= chest2(c)[1] < 2 * y1 + 2]
        standing = [p for p in standing if _square_meets(cat, p, area)]
    chests = sorted(chests, key=lambda c: natural_key(c[0]))
    kept = [p for p in standing if p.powered]

    def covers(p, c):
        return _inside(chest2(c), _at2(cat, p), p.lr)

    covered = {c[0]: [p for p in kept if covers(p, c)] for c in chests}
    nets = _groups_of(cat, kept)
    redundant, again = [], True
    while again:                       # to a fixed point: a bridge to one that went is idle now
        again = False
        for p in sorted(kept, key=lambda p: (sum(1 for c in chests if covers(p, c)),)
                        + _at2(cat, p)[::-1]):
            rest = [q for q in kept if q is not p]
            if all(any(covers(q, c) for q in rest) for c in chests if covers(p, c)) \
                    and _groups_of(cat, rest) <= nets:
                kept = rest
                redundant.append(p)
                again = True
    return StandingReport(tuple(area) if area else None, list(standing), chests, covered,
                          redundant, minimal(chests, cat, roboport), nets)


#: how many rows out of reach a plot's check names one by one
_FAR_SHOWN = 4


def check_reach(s, standing, cat, read=""):
    """(lines, checks): every entity the composed surface ``s`` lays (DNP ones are never pasted)
    against the roboports that stood when the terrain was read (``standing`` [Standing], origin
    cells on the map), grown by the design's own roboports that join them (:func:`reach`). No game:
    Rory 2026-11-11, "roboport reach should be easy to do in the toolkit without the game". The
    bootstrap's stage was built clean (256 nets, 0 checks) while Sci's feed belts stood as ghosts
    for 200k ticks past every construction area, and S4's provider sat outside every logistic
    area (FRICTION 11-11).

    Checks: ``out-of-reach`` per plot (rows outside every construction area: robots never build
    them; ``stop_on out-of-reach`` holds the build), and ``no-robots`` per logistic chest or
    ``logistic=`` gate outside every logistic area (a gate there reads no network, so it never
    fires: Robo1's makers stood idle in v-s7c). Offline it cannot tell a row that already stands
    from one to lay, nor whether a roboport the design adds has power yet: the diff's ``REACH``
    judges the ghosts against the live read."""
    seeds = [(_at2(cat, p), p.lr, p.cr) for p in standing if p.powered]
    off = [p for p in standing if not p.powered]
    rows = [(k, e.name, e.x, e.y, e.dir, e) for k, e in sorted(  # scan: compose.Placed holds its origin cell and direction
        s.entities.items(), key=lambda kv: natural_key(kv[0]))
        if cat.has_entity(e.name) and not e.attrs.get("dnp")]
    ports, never = _grow([r[:5] for r in rows], seeds, cat)
    mine = len(ports) - len(seeds)
    lines = [f"robots (offline, the roboports{(' ' + read) if read else ''}): {len(seeds)} stand "
             f"with power" + (f", {len(off)} without" if off else "")
             + f"; the design's own add {mine}"
             + (f", {len(never)} of them out of reach themselves" if never else "")]
    checks = []

    def at(r):
        return f"{r[0].split(':', 1)[-1]} ({r[1]} {r[2]},{r[3]})"

    by_plot = {}
    for r in rows:
        by_plot.setdefault(r[5].plot, []).append(r)
    for plot in sorted(by_plot, key=lambda p: (p is None, p or "")):
        mine_rows = by_plot[plot]
        far = [r for r in mine_rows if not _built(ports, _row2(cat, r))]
        logi = [r for r in mine_rows if r[1] in LOGISTIC_CHESTS or r[5].attrs.get("logistic")]
        unserved = [r for r in logi if not any(_inside(_row2(cat, r), p2, lr)
                                               for p2, lr, _cr in ports)]
        where = plot or "shared infra"
        lines.append(f"  {where}: {len(mine_rows) - len(far)}/{len(mine_rows)} in a construction "
                     f"area" + (f", {len(logi) - len(unserved)}/{len(logi)} logistic chests and "
                                f"gates in a logistic area" if logi else ""))
        if far:
            xs, ys = [r[2] for r in far], [r[3] for r in far]
            ports_far = [r for r in far if cat.kind(r[1]) == "roboport"]
            checks.append(Check(
                "out-of-reach", f"{s.name} {where}",
                f"{len(far)} of its {len(mine_rows)} entities are outside every construction area "
                f"(map {min(xs)}..{max(xs)}, {min(ys)}..{max(ys)}): robots never build them ("
                + ", ".join(at(r) for r in far[:_FAR_SHOWN])
                + (" ..." if len(far) > _FAR_SHOWN else "") + ")"
                + (f"; {len(ports_far)} of them are roboports, which bring no robots where none "
                   "reach them" if ports_far else "")
                + "; a roboport within reach first, or `stop_on out-of-reach` holds the build"))
        for r in unserved:
            gate = bool(r[5].attrs.get("logistic")) and r[1] not in LOGISTIC_CHESTS
            what = ("its logistic= gate reads no network, so it never fires"
                    if gate else "robots will not serve it")
            checks.append(Check(OUT_OF_RANGE if gate else "no-robots", f"{s.name} {r[0]}",
                                (f"{LOUD}: " if gate else "")
                                + f"{r[1]} at {r[2]},{r[3]} is outside every "
                                f"logistic area: {what}"))
    return lines, checks


def check_gates(s, cat, free=False):
    """(lines, checks): every entity of the composed surface ``s`` with a logistic condition
    (:func:`is_gate`) against the logistic squares of the design's roboports, whichever network
    they are in: a gate reads the network it stands in, and outside every square it reads none
    and never fires (90-keep, 11-22). ``free``: the surface is a free one, where ``cover robots``
    places nothing, so the roboport has to be in the design."""
    ports = [(_at2(cat, e), _radius(cat, e.name, "logistic_radius"))
             for e in s.entities.values()
             if cat.has_entity(e.name) and cat.kind(e.name) == "roboport"
             and not e.attrs.get("dnp")]
    gates = [e for _k, e in sorted(s.entities.items(), key=lambda kv: natural_key(kv[0]))
             if is_gate(e)]
    if not gates:
        return [], []
    out = [e for e in gates if not any(_inside(_at2(cat, e), p2, r) for p2, r in ports)]
    lines = [f"  logistic= gates: {len(gates) - len(out)}/{len(gates)} inside a logistic area "
             f"of the design's {len(ports)} roboport{'s' if len(ports) != 1 else ''}"
             + (f"; {LOUD}: {len(out)} never fire" if out else "")]
    r = int(_radius(cat, "roboport", "logistic_radius")) if cat.has_entity("roboport") else 25
    fix = (f"put a `Roboport` in the design within {r} tiles of it (a free surface gets none "
           "from cover robots)" if free else
           f"`cover robots` lays one for it, or put a `Roboport` within {r} tiles of it")
    checks = [Check(OUT_OF_RANGE, f"{s.name} {e.key}",
                    f"{LOUD}: {e.name} at {e.x},{e.y} has logistic="  # scan: compose.Placed holds its origin cell and direction
                    f"{e.attrs['logistic']} and is outside every logistic area: it reads no "
                    f"network, so it never fires; {fix}") for e in out]
    return lines, checks


def check_surface(s, cat, free=False):
    """(lines, checks) for a composed surface: every factory's chests and entities against the
    main logistic network (the one holding a roboport outside every plot), and every entity with
    a logistic condition against the design's roboports (:func:`check_gates`; judged with or
    without a main network, on a free surface too)."""
    lines, checks = _check_main(s, cat)
    glines, gchecks = check_gates(s, cat, free)
    return lines + glines, checks + gchecks


def _check_main(s, cat):
    """(lines, checks) for a composed surface: every factory's chests and entities against the
    main logistic network (the one holding a roboport outside every plot)."""
    nets = networks(list(s.entities.values()), cat)
    main = next((n for n in nets if any(p.plot is None for p in n)), None)
    if main is None:
        return ["robots: no roboport outside the plots (the kit's): nothing to judge against"], []
    lines = [f"robots: {len(nets)} logistic network{'s' if len(nets) != 1 else ''}; the main one "
             f"has {len(main)} roboports"]
    checks = []
    sq = [(_at2(cat, p), _radius(cat, p.name, "logistic_radius"),
           _radius(cat, p.name, "construction_radius")) for p in main]
    for plot in sorted(s.plots):
        mine = [e for e in s.entities.values() if e.plot == plot]
        chests = [e for e in mine if e.name in LOGISTIC_CHESTS]
        out_log = [c for c in chests
                   if not any(_inside(_at2(cat, c), p2, lr) for p2, lr, _cr in sq)]
        out_con = [e for e in mine
                   if not any(_inside(_at2(cat, e), p2, cr) for p2, _lr, cr in sq)]
        lines.append(f"  {plot}: {len(chests) - len(out_log)}/{len(chests)} logistic chests in the "
                     f"main network, {len(mine) - len(out_con)}/{len(mine)} entities in its "
                     "construction area")
        for c in out_log:
            checks.append(Check("no-robots", f"{s.name} {c.key}", "outside every logistic area of "
                                "the main network: robots will not serve it"))
        if out_con:
            checks.append(Check("no-robots", f"{s.name} {plot}", f"{len(out_con)} entities are "
                                "outside the main network's construction area: robots will not "
                                "build them (a roboport within reach first)"))
    return lines, checks

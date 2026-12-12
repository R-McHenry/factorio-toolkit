"""fkcore.robots: robot coverage, the flow's ``cover robots`` step and its surface check (CORE-V1 §4.2).

A logistic chest (requester, provider, storage, buffer) works only inside a roboport's logistic
area, and robots build only inside a construction area of a network that holds the materials. The
V1 rehearsal found it (2026-10-20): a gear factory's requester stood half a tile outside the kit
roboport's square and got nothing.

:func:`ports` is the cover (SPEC part 16): the roboports a layout needs so every target is in a
roboport's area, in one of two modes (``logistic``: logistic chests and ``logistic=`` gates in a
logistic area; ``build``: every target in a construction area), joined into one logistic network
(logistic squares that touch or overlap). It returns them as data and keeps nothing of an earlier
build: a roboport that should stay is one the layout holds, and the ``cover robots`` step
(``fkcore.steps``) passes the player's own. The step lays them again each build from that build's
layout alone, the same ones for the same layout. 3.1 (Rory, 2026-11-08: the world never feeds a
step): the roboports that stand in the game do not decide where new ones go; :func:`report` (``fk
robots``) is where the standing roboports are judged against the design.

:func:`report` is that read's pure half: the roboports standing on the surface (``fk robots``
reads them with :func:`lua_standing`) against the design's logistic chests, in an area or all of
them: which chests a powered roboport's logistic square covers and which not, which roboports
are redundant (every chest they reach another kept one reaches too, and taking them out splits
no network), and how many roboports :func:`ports` would lay for the same chests on free
ground. It changes nothing.

:func:`check_surface` judges a composed surface: roboports join one logistic network when their
logistic squares meet (centres at most twice the radius apart on both axes); the **main** network
is the one holding a roboport outside every plot (shared infra: the kit's). Each factory's
logistic chests must be inside a square of the main network, and each of its entities inside the
main network's construction area, else a ``no-robots`` check line (never a gate). Pure, stdlib only.

90-keep (2026-11-22): an entity with a logistic condition (``set ...: logistic=``) reads the
logistic network it stands in, and outside every logistic square it reads none and stays off.
:func:`ports` covers such entities like chests, and :func:`check_surface` names each one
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
from dataclasses import dataclass, field

from . import cells
from . import fkp
from .compose import place_piece
from .spots import Placed, Spots as _Ground
from .elaborate import Check
from .fkp import natural_key

__all__ = ["ports", "check", "reach", "Ports", "MODES", "check_mode", "LOGISTIC_CHESTS", "networks", "served", "check_surface", "check_gates", "is_gate",
           "OUT_OF_RANGE", "LOUD", "paste_reach",
           "lua_roboports",
           "lua_standing", "Standing", "StandingReport", "report", "minimal"]

#: the check code of an entity with a logistic condition outside every logistic area (90-keep,
#: Rory 2026-11-22: "logistic logic out of logistic range should be a loud problem")
OUT_OF_RANGE = "logistic-out-of-range"
LOUD = "LOGISTIC OUT OF RANGE"

LOGISTIC_CHESTS = frozenset({"requester-chest", "passive-provider-chest", "active-provider-chest",
                             "storage-chest", "buffer-chest"})
#: a roboport on the surface: its origin cell (x, y) there, no direction
_Port = namedtuple("_Port", "key name x y plot")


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


def is_gate(e):
    """Entity ``e`` carries a logistic condition (``set ...: logistic=ITEM<N``): it
    reads the logistic network it stands in, and outside every logistic square it reads none and
    stays off for good (90-keep, 11-22: Mall1's capped hands more than 25 tiles from its one
    roboport had ``logistic_network == nil`` and ``disabled_by_control_behavior``)."""
    return bool(e.attrs.get("logistic")) and not e.attrs.get("dnp")


def _lay(ground, left, r, w, h, placed, at):
    """The greedy cover of :func:`ports`: roboports on free spots of ``ground`` until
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


# -- roboports as a tool (12-08; SPEC part 16, 12-12) -----------------------------------------------
#: ``ports``' modes (SPEC Q5): what a roboport's area must hold, and the catalog field of its radius
MODES = {"logistic": "logistic_radius", "build": "construction_radius"}


@dataclass
class Ports(Placed):
    """What :func:`ports` returns (``spots.Placed``): ``ports`` (its ``new``), the roboports to
    add, keys ``<owner>/port<k>``; ``uncovered`` (its ``missed``), [(target key, reason)] for each
    target no roboport's area reaches; ``bill``, {item: count} of the new roboports.
    ``set_aside``: the keys of the layout's roboports outside ``keep``, laid without. ``cover``:
    the ``cover <owner> robots`` record. ``split``: [[keys]] the parts of the network when the
    roboports (new, kept and the outside network's) are not one network, else []; an outside
    network's roboport is ``~net<i>``. ``idle``: keys of kept roboports that reach no target and
    join nothing that does. ``layout.with_(result)`` takes the new ones in."""
    split: list = field(default_factory=list)
    idle: list = field(default_factory=list)

    @property
    def ports(self):
        return self.new

    @property
    def uncovered(self):
        return self.missed


def _is_port(cat, name):
    return cat.has_entity(name) and cat.kind(name) == "roboport"


def check_mode(mode, who="ports"):
    """``mode`` is one of :data:`MODES`, else ValueError naming both (SPEC Q5: no default)."""
    if mode not in MODES:
        raise ValueError(f"{who}: mode logistic (every logistic chest and logistic= gate in a "
                         f"logistic area) or build (every target in a construction area), "
                         f"got {mode!r}")
    return MODES[mode]


def ports(layout, cat, *, mode, kinds=("roboport",), targets=None, keep=None, network=None,
          owner="robots", keep_out=(), connect=True, lay=True):
    """The roboports ``layout`` needs so every target is inside some roboport's area, joined
    into one logistic network, as a :class:`Ports` result; ``layout`` is not changed (SPEC
    Q1-Q10).

    ``mode`` (required, :data:`MODES`): ``logistic``, every target in a logistic area, the
    targets by default every logistic chest and every entity with a logistic condition
    (``logistic=``); ``build``, every target in a construction area, by default every entity of
    the layout. ``targets``: the keys (or entities) of the layout to serve instead. ``keep``: the
    layout's roboports that stand (keys or entities; None: every one); one outside it is laid
    without (``set_aside``). A kept roboport serves and joins, and is never moved (Q3).
    ``network``: [(x, y, logistic radius, construction radius)] roboports of a network outside the
    layout (the surface's, in this frame: :func:`served`; (x, y) a roboport's origin cell): they
    serve and join like kept ones. ``kinds``: the roboport kinds allowed, first preferred; a later
    kind only for the targets no free spot of the first reaches. ``owner``: the new keys,
    ``<owner>/port<k>`` after the layout's own. ``keep_out``: cells no roboport may use.
    ``connect``: lay roboports between the parts until the network is one (Q7), where free spots
    allow; what stays apart is ``split``. ``lay`` False: lay nothing, only judge (:func:`check`).

    An entity is in an area when its centre is (the game's test for both areas). Two roboports
    join when their logistic areas, squares, touch or overlap (Chebyshev distance between centres
    at most the sum of their logistic radii). The cover search is greedy: the spot reaching the
    most targets left, ties nearest their centre, then north, then west, inside the layout's
    frame, on ``spots.Spots``. The joining search lays, from the part holding the outside
    network (else a kept roboport, else the most roboports), the spot that joins the most other
    parts, else the one that comes nearest another part.

    Pure geometry: no game, stock or avail read, nothing written, nothing marked or read DNP.
    Raises ValueError on a missing mode, a kind that is not a roboport or a key that is not the
    layout's."""
    from . import material
    field_ = check_mode(mode)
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
    aside = sorted(have - kept, key=natural_key)
    if targets is None:
        if mode == "logistic":
            todo = [e for e in ents.values() if e.name in LOGISTIC_CHESTS or (
                e.attrs.get("logistic") and not _is_port(cat, e.name))]
        else:
            todo = [e for k, e in ents.items() if k not in aside]
    else:
        keys = [getattr(c, "key", c) for c in targets]
        bad = [k for k in keys if k not in ents]
        if bad:
            raise ValueError(f"ports: targets names {', '.join(bad[:4])}, not in {layout.name}")
        todo = [ents[k] for k in dict.fromkeys(keys)]
    todo.sort(key=lambda e: natural_key(e.key))
    taken = {}
    for k, e in ents.items():
        if k in aside:
            continue
        try:
            for t in layout.cells(cat, e):
                taken[t] = k
        except fkp.Mismatch:
            raise                    # an entity of another node: the caller's to fix
        except (KeyError, ValueError):
            continue
    # every roboport that stands: (key, twice its middle, logistic radius, its radius here)
    standing = [(k, _ent2(cat, ents[k], node), _radius(cat, ents[k].name, "logistic_radius"),
                 _radius(cat, ents[k].name, field_)) for k in sorted(kept, key=natural_key)]
    for i, row in enumerate(network or ()):
        if len(row) != 4:
            raise ValueError("ports: a network roboport is (x, y, logistic radius, construction "
                             f"radius), got {row!r}")
        sx, sy, lr, cr = row
        standing.append((f"~net{i}", _sq2(sx, sy), float(lr),
                         float(lr) if mode == "logistic" else float(cr)))
    mid = {c.key: _ent2(cat, c, node) for c in todo}

    def at(c):
        return mid[c.key]

    left = [c for c in todo if not any(_inside(at(c), p2, r) for _k, p2, _lr, r in standing)]
    placed, tiles = [], set()
    keep_out = {(x, y) for x, y in keep_out}
    grounds = {}
    for kind in kinds:
        w, h = cat.size(kind)
        ground = _Ground(taken, keep_out, fkp.extent(layout), (w, h))
        ground.placed = tiles                    # one set of cells the roboports stand on
        grounds[kind] = ground
        if not left or not lay:
            continue
        got = []
        left = _lay(ground, left, _radius(cat, kind, field_), w, h, got, at)
        placed += [(cell, p2, kind) for _spot, cell, p2 in got]
    # SPEC Q7: one network; what joins the parts, from the first kind's free spots
    nodes = [(k, p2, lr) for k, p2, lr, _r in standing] + \
            [(None, p2, _radius(cat, kind, "logistic_radius")) for _c, p2, kind in placed]
    if connect and lay and len(nodes) > 1:
        kind = kinds[0]
        for cell, p2 in _join(grounds[kind], nodes, _radius(cat, kind, "logistic_radius")):
            placed.append((cell, p2, kind))
            nodes.append((None, p2, _radius(cat, kind, "logistic_radius")))
    used = [int(m.group(1)) for k in ents
            if (m := re.fullmatch(re.escape(owner) + r"/port(\d+)", k))]
    first = max(used, default=-1) + 1
    order = sorted(range(len(placed)), key=lambda i: (placed[i][1][1], placed[i][1][0],
                                                       placed[i][2]))
    new = [layout.entity(f"{owner}/port{first + j}", placed[i][2], placed[i][0][0],
                         placed[i][0][1], attrs={}) for j, i in enumerate(order)]
    # the parts, keyed: the new ones by their keys
    keyed = [(k, p2, lr) for k, p2, lr in nodes if k is not None]
    keyed += [(new[j].key, placed[i][1], _radius(cat, placed[i][2], "logistic_radius"))
              for j, i in enumerate(order)]
    parts = _parts(keyed)
    serves = {k for k, p2, _lr, r in standing if any(_inside(at(c), p2, r) for c in todo)}
    serves |= {e.key for e in new}
    idle = sorted((k for k, _p2, _lr, _r in standing
                   if not k.startswith("~") and k not in serves
                   and not _bridges(k, keyed, serves)), key=natural_key)
    what = "logistic" if mode == "logistic" else "construction"
    why = (f"no free spot of {', '.join(kinds)} inside the frame reaches it with its {what} "
           "area") if lay else f"no roboport's {what} area reaches it"
    return Ports(new=new, missed=[(c.key, why) for c in left], bill=material.bill_of(cat, new),
                 counts={"targets": len(todo), "covered": len(todo) - len(left),
                         "networks": len(parts)},
                 set_aside=aside, cover=fkp.Cover(owner, "robots", {"roboport": kinds[0]}),
                 split=[sorted(p, key=natural_key) for p in parts] if len(parts) > 1 else [],
                 idle=idle)


def check(layout, cat, *, mode, targets=None, network=None):
    """SPEC Q11: the layout's roboports as they stand judged, nothing laid: a :class:`Ports`
    with no ``new``; ``uncovered``, the targets no roboport's area reaches (``mode`` and
    ``targets`` as for :func:`ports`); ``split``, the parts when the roboports (and ``network``)
    are not one logistic network; ``idle``, roboports that reach no target and join none that
    does. Every roboport of the layout counts, whoever laid it."""
    return ports(layout, cat, mode=mode, targets=targets, network=network, lay=False)


def _touch(a2, ar, b2, br):
    """Two roboports' logistic squares (doubled middles, radii) touch or overlap."""
    return _inside(a2, b2, ar + br)


def _parts(nodes):
    """[[key]] the networks of ``nodes`` [(key, twice its middle, logistic radius)], in order
    of their first node."""
    parent = list(range(len(nodes)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for i, (_a, a2, ar) in enumerate(nodes):
        for j in range(i + 1, len(nodes)):
            _b, b2, br = nodes[j]
            if _touch(a2, ar, b2, br):
                ri, rj = find(i), find(j)
                if ri != rj:
                    parent[max(ri, rj)] = min(ri, rj)
    groups = {}
    for i, (k, _p2, _r) in enumerate(nodes):
        groups.setdefault(find(i), []).append(k)
    return [groups[g] for g in sorted(groups)]


def _bridges(key, nodes, serves):
    """Taking roboport ``key`` out of ``nodes`` splits apart roboports that serve."""
    def count(ns):
        return sum(1 for p in _parts(ns) if any(k in serves for k in p))
    rest = [n for n in nodes if n[0] != key]
    return count(rest) > count(nodes)


def _join(ground, nodes, r):
    """[(origin cell, twice its middle)] roboports of logistic radius ``r`` on free spots of
    ``ground`` that join the networks of ``nodes`` [(key or None, twice the middle, logistic
    radius)] into one, from the anchor part (one holding an outside network's roboport ``~``,
    else a kept one, else the most roboports): each the spot touching the anchor that joins the
    most other parts (ties north, then west), else the spot touching it that comes nearest
    another part, while that is nearer than the anchor is now. Stops when no spot helps."""
    nodes = list(nodes)
    out = []
    reach = 2 * math.ceil(2 * r)               # scan: two radii in whole cells, doubled
    for _round in range(4 * len(nodes) + 64):
        groups = _parts([(i, p2, lr) for i, (_k, p2, lr) in enumerate(nodes)])
        if len(groups) < 2:
            break

        def rank(g):
            ks = [nodes[i][0] for i in g]
            return (not any(k and k.startswith("~") for k in ks), not any(ks), -len(g), g[0])
        groups.sort(key=rank)
        anchor, others = groups[0], groups[1:]
        a = [nodes[i] for i in anchor]
        o = [[nodes[i] for i in g] for g in others]

        def gap(p2, pr, part):
            return min(max(abs(p2[0] - q2[0]), abs(p2[1] - q2[1])) - 2 * (pr + qr)
                       for _k, q2, qr in part)
        now = min(gap(p2, pr, part) for _k, p2, pr in a for part in o)
        x0 = min(p2[0] for _k, p2, _r in a) - reach
        x1 = max(p2[0] for _k, p2, _r in a) + reach
        y0 = min(p2[1] for _k, p2, _r in a) - reach
        y1 = max(p2[1] for _k, p2, _r in a) + reach
        best = None
        for j in range(y0 // 2 - ground.ph - 1, y1 // 2 + 2):
            for i in range(x0 // 2 - ground.pw - 1, x1 // 2 + 2):
                if not ground.free((i, j)):
                    continue
                c2 = ground.centre2((i, j))
                if not any(_touch(c2, r, p2, pr) for _k, p2, pr in a):
                    continue
                joined = sum(1 for part in o if any(_touch(c2, r, q2, qr) for _k, q2, qr in part))
                near = min(gap(c2, r, part) for part in o)
                score = (-joined, near, j, i)
                if best is None or score < best[0]:
                    best = (score, (i, j), c2)
        if best is None or (best[0][0] == 0 and best[0][1] >= now):
            break
        ground.place(best[1])
        out.append((ground.origin(best[1]), best[2]))
        nodes.append((None, best[2], r))
    return out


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


def served(places, infra, layouts, factory, cat):
    """[(x, y, logistic radius, construction radius)] in ``factory``'s frame, (x, y) a roboport's origin cell there:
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
            out.append((cell[0], cell[1], r, _radius(cat, q.name, "construction_radius")))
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
    minimal: list                   # [(x, y)] ports' roboports for these chests alone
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
    """[(x, y)] the origin cells of the roboports :func:`ports` lays for ``chests``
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
    got = ports(lay, cat, mode="logistic", kinds=(roboport,), connect=False)
    return sorted((lay.xy(e)[0] + x0, lay.xy(e)[1] + y0) for e in got.new)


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

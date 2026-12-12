"""fkcore.cover: power coverage, the flow's ``cover power`` step (CORE-V1.md §4.2, §7, §9).

:func:`cover_power` takes a factory :class:`fkcore.fkp.Layout` and the catalog and returns the poles
to add (:class:`fkcore.fkp.Entity` rows keyed ``<owner>/p<k>``, no net) and a :class:`CoverReport`.
Two rules: every electric entity (``Catalog.is_electric``, plus the grid's own sources: generators,
solar panels, accumulators) overlaps some pole's supply area, and every pole, new or already in the
layout, is on ONE wire network. :func:`apply_cover` returns a new Layout with the poles and the
record ``cover <owner> power pole=<pole>``.

Geometry (v4, SPEC G6): a pole powers an entity when the entity's box (its first and last cells)
overlaps the pole's supply square, ``s`` = ``cat.pole_supply`` round the pole's centre, with
positive area. Every pole prototype has its square on whole tile edges, so this is exact for the
game's collision boxes too. Two poles are wired when their centres are at most the smaller
``cat.pole_reach`` apart. A pole is held by its origin cell and size; its centre is worked out
when a reach needs it, as twice the centre in integers (``cells.centre2``), against doubled
distances (``fkcore.spots``). Positions here are exact, so there is no cushion (v4 kept 0.25 for
live positions).

A pole goes on a **spot**: its footprint's first cell, every cell of it inside the layout's
frame, on no entity's cell and not in ``keep_out``. Nothing is read from the world: route
tiles, plot edges and anything else to keep clear come in as ``keep_out``. The steps:

1. **Cover**: greedy set cover over free spots, v4's rule: the spot powering the most still
   unpowered entities, ties to the spot nearest the existing poles' centroid, then north, then west.
2. **Bridge**: while the poles form more than one wire component, the fewest new poles joining the
   main component (the existing poles' one, else the first pick's) to the nearest other component
   that can be joined: a BFS over free spots, each step within wire reach, inside the box around
   both components plus ``BRIDGE_PAD`` tiles. A component nothing can join stays apart, reported.
3. **Prune**: drop each new pole, newest first, whose entities other poles power too and whose
   removal splits no component. Greedy cover leaves a few of those. The wired neighbours of a
   pole that went are looked at again (a bridge to it can be idle now).

New poles are numbered north to south, then west to east. Poles already under ``owner`` and named
``p<k>`` are the previous run's: they are ignored (neither obstacle nor wire node) and
:func:`apply_cover` replaces them; every other pole in the layout is an existing wire node that is
never moved. 1.7 (Rory, 2026-10-21: rebuilds pin what stands and patch, they don't regenerate):
``pinned`` poles, the committed .fkp's own ``p<k>``, stay where they still fit (no new entity or
keep-out tile under them) and power what they reach, so a rebuild adds poles only where coverage
is missing and never re-lays the grid that stands (both overnight players lost power to a re-laid
grid). New poles take numbers after the pinned ones; the prune step drops a pinned pole only when
it powers nothing at all and joins nothing (a new pole never replaces a standing one). What
cannot be done is a report line, never raised: ``NO_POWER`` for an entity no free spot can power
(with what takes the spots), ``power-split`` for a pole component left apart.

Taken from C:\\fk-lead\\repo (d6018d3), copied, never imported: from fk\\power.py ``cover`` (the
greedy cover, its tie-break, existing poles as wire nodes, the bridge loop), ``unpowered`` and
``_overlap`` (the supply rule), ``components`` / ``_groups`` (union-find over wire reach, minus
the game's network ids: a layout has none), ``_search_links`` (the fewest-pole BFS and its search
box) and ``bridge``; from fk\\reroute.py ``plan``: consumers in a fixed order, kept poles as
anchors, reserved tiles as a set the planner may not use (``_Reserved``, here ``keep_out``). New for
V1: the layout's frame, poles of any footprint, the prune step, owner-keyed poles and the report.
Pure, stdlib only, deterministic: the same layout gives the same poles whatever its entity order.
"""
from __future__ import annotations

import dataclasses
import functools
import math
import re
from collections import deque
from dataclasses import dataclass, field

from . import cells, fkp
from .elaborate import Check
from .fkp import natural_key
from .transform import Node
# the placement ground and the supply-area fit live in fkcore.spots (roboports search it too);
# circuits and domains use them under these names
from .spots import Spots as _Ground, overlap as _overlap, box_of as _box_of

__all__ = ["CoverReport", "cover_power", "apply_cover", "check_power", "power_state",
           "GRID_SOURCE_TYPES", "BRIDGE_PAD"]

_EPS = 1e-9
#: Entity types that put power on the grid: they need a pole's supply area like a consumer does.
GRID_SOURCE_TYPES = frozenset({"generator", "solar-panel", "accumulator",
                               "electric-energy-interface"})
#: How far (tiles) a bridge may detour outside the box of the two components it joins (v4).
BRIDGE_PAD = 24
_SHOW = 4


@dataclass
class CoverReport:
    owner: str
    pole: str
    poles: list                    # keys of the poles added, in key order
    total: int                     # electric entities in the layout
    covered: int                   # of them inside some pole's supply area, new or existing
    components: int                # wire-connected groups of every pole, new and existing
    uncovered: list                # [(key, reason)]
    splits: list                   # [[pole keys]]: each component apart from the main one
    bridges: int                   # new poles placed only to join components
    pruned: int                    # greedy picks dropped again as redundant
    existing: int                  # poles already in the layout (wire nodes)
    checks: list = field(default_factory=list)      # [Check]: NO_POWER, POWER_SPLIT
    pinned: int = 0                # of ``poles``, the committed ones kept where they stand (1.7)
    dnp: int = 0                   # of ``poles``, the ones only DNP pieces need: laid, not built
    allowed: tuple = ()            # 3.5 (Rory 11-11): the kinds --pole allows, first preferred
    by_kind: dict = field(default_factory=dict)     # of ``poles``, how many of each kind
    grid: int = 0                  # 3.5: the world grid's poles in reach, the cover's roots
    robust_lines: list = field(default_factory=list)  # P7 (Rory 11-12): --robust / --seed
    robust_added: int = 0          # P7: of ``poles``, the ones laid only to hold --robust/--seed
    woken: list = field(default_factory=list)   # 91: keys of the ``lend`` poles that are built

    @property
    def ok(self):
        return self.covered == self.total and self.components <= 1

    def lines(self):
        return [str(c) for c in self.checks]

    def summary(self):
        s = "" if self.components == 1 else "s"
        kept = f"{self.pinned} kept where they stand, " if self.pinned else ""
        # one kind allowed: the line as before 3.5 (goldens); several: the poles of each kind
        mixed = len(self.allowed) > 1
        kinds = (", ".join(f"{self.by_kind[k]} {k}" for k in self.allowed if self.by_kind.get(k))
                 or "none laid") + "; " if mixed else ""
        pole = ",".join(self.allowed) if mixed else self.pole
        return (f"cover {self.owner} power pole={pole}: {len(self.poles)} poles "
                f"({kinds}{kept}{self.bridges} bridging, {self.existing} existing"
                + (f"; {self.dnp} only for DNP pieces, laid out, not built" if self.dnp else "")
                + "); "
                f"{self.covered}/{self.total} electric entities covered; "
                f"{self.components} wire component{s}"
                + (f"; roots: {self.grid} pole{'s' if self.grid != 1 else ''} of the world grid"
                   + (", joined" if self.components == 1 else "") if self.grid else ""))


@dataclass
class _Node:
    """A pole as a wire node: an existing one (``key``) or a new one (``spot``), by its origin
    ``cell`` and its ``size`` (w, h; a pole faces north). ``x2``, ``y2``: twice its centre, worked
    out when a reach needs it."""
    cell: tuple
    size: tuple
    supply: float
    reach: float
    key: str | None = None
    spot: tuple | None = None
    bridge: bool = False
    dom: object = None             # 2.1: its power domain (codec.pole_domain); wired only within
    name: str | None = None        # 3.5: a new pole's kind when not the cover's first (--pole a,b)
    grid: object = None            # 3.5: a world grid root's network id: one component per id
    robust: bool = False           # P7: laid only to hold --robust / --seed

    @functools.cached_property
    def _c2(self):
        return cells.centre2(self.cell, self.size)

    @property
    def x2(self):
        return self._c2[0]

    @property
    def y2(self):
        return self._c2[1]


def _num(v):
    """A distance as a report prints it: a whole number plain, else as it is (7.5)."""
    v = float(v)
    return str(int(v)) if v.is_integer() else f"{v:g}"


def _where(e, node):
    """(origin cell, direction) of an entity of ``node``, or (``node`` None) of a composed one
    (``compose.Placed``: its origin cell ``x``, ``y`` on the surface, its ``dir``)."""
    if node is None:
        return (e.x, e.y), e.dir    # scan: compose.Placed holds its origin cell and direction
    return e.xy(node), e.d(node)


def _pole_node(cat, e, node, **kw):
    """A pole entity of ``node`` (None: a composed one) as a wire node."""
    return _Node(_where(e, node)[0], cat.size(e.name), cat.pole_supply(e.name),
                 cat.pole_reach(e.name), key=e.key, **kw)


def _root_node(cat, r):
    """A world grid root (``power.Root``) as a wire node."""
    return _Node(tuple(r.cell), cat.size(r.name), cat.pole_supply(r.name),
                 cat.pole_reach(r.name), key=r.key, grid=r.grid)


def _spot_node(g, spot, supply, reach, **kw):
    """A new pole on ``spot`` of ground ``g`` as a wire node."""
    return _Node(g.origin(spot), (g.pw, g.ph), supply, reach, spot=spot, **kw)


def _pole(node, key, name, cell, attrs=None):
    """A pole entity of ``node`` at origin ``cell``."""
    return fkp.Entity(key, name, node.piece(cell[0], cell[1]), dict(attrs or {}))


def _centre2(cat, e, node):
    """Twice an entity's centre (a rail piece's record cell is its game position)."""
    cell = e.xy(node)
    if cat.is_rail(e.name):
        return 2 * cell[0], 2 * cell[1]
    return cells.centre2(cell, cat.size(e.name), e.d(node))


# -- geometry -------------------------------------------------------------------------------------
def _wired(a, b, reach=None):
    """True when two poles are within wire reach of each other (the smaller of both): their
    doubled centres against the doubled reach."""
    limit = min(a.reach, b.reach) if reach is None else reach
    dx, dy = a.x2 - b.x2, a.y2 - b.y2
    return dx * dx + dy * dy <= (2 * (limit + _EPS)) ** 2


def networks(ents, cat, node=None):
    """The wire networks of an entity list (a layout's entities, all of ``node``, or with
    ``node`` None a composed surface's, ``compose.Placed``):
    ``[{"poles": [keys], "sources": [keys]}]``, a source being a grid source
    (generator, solar, accumulator ...) inside some pole's supply area. Poles wire to every pole
    in reach, as the game auto-wires them; wires are not recorded anywhere yet. 2.1: only poles
    of one power domain (``codec.pole_domain``) are wired together."""
    ents = sorted(ents, key=lambda e: natural_key(e.key))
    poles = [e for e in ents if cat.kind(e.name) == "electric-pole"]
    from .codec import pole_domain
    # 3.5: the world grid's poles (power.grid_rows, keys grid#<id>/p<i>) are one network by id
    nodes = [_pole_node(cat, e, node, dom=pole_domain({"src": e.key, "attrs": e.attrs}),
                        grid=e.key.split("/", 1)[0] if e.key.startswith("grid#") else None)
             for e in poles]
    sources = [(e.key, _box_of(cat.cells(e.name, *_where(e, node)))) for e in ents
               if cat.kind(e.name) in GRID_SOURCE_TYPES]
    out = []
    for group in _groups(nodes):
        found = sorted({k for k, rect in sources for i in group
                        if _overlap(rect, nodes[i].x2, nodes[i].y2, nodes[i].supply)},
                       key=natural_key)
        out.append({"poles": [nodes[i].key for i in group], "sources": found})
    return out


def _groups(nodes):
    """Wire components as lists of node indices, each in index order, by smallest index (v4)."""
    parent = list(range(len(nodes)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    # 2.1.26: only poles in neighbouring cells of a grid as wide as the longest reach can wire,
    # so each pole is checked against those, not every other pole. The live 20261030-2352 world's
    # cover_power called this once per pole it tried to prune: 30 s and more. The same pairs
    # join, and a root is always its component's smallest index, so the groups are the same.
    # A grid cell is ``cell2`` doubled units wide (the doubled centres' units)
    cell2 = 2 * (max([n.reach for n in nodes] + [1.0]) + _EPS)
    grid = {}
    for i, n in enumerate(nodes):
        grid.setdefault((math.floor(n.x2 / cell2), math.floor(n.y2 / cell2)),  # scan: reach buckets
                        []).append(i)
    for (cx, cy), here in grid.items():
        near = [j for dx in (-1, 0, 1) for dy in (-1, 0, 1) for j in grid.get((cx + dx, cy + dy), ())]
        for i in here:
            for j in near:
                if j > i and nodes[i].dom == nodes[j].dom and _wired(nodes[i], nodes[j]):
                    ri, rj = find(i), find(j)
                    if ri != rj:
                        parent[max(ri, rj)] = min(ri, rj)
    # 3.5 (Rory 11-11, the world grid as a global parameter): the grid's poles are one network
    # by the game's own id, wired outside the frame where the cover sees only those in reach
    first = {}
    for i, n in enumerate(nodes):
        if n.grid is None:
            continue
        if n.grid not in first:
            first[n.grid] = i
            continue
        ri, rj = find(i), find(first[n.grid])
        if ri != rj:
            parent[max(ri, rj)] = min(ri, rj)
    grouped = {}
    for i in range(len(nodes)):
        grouped.setdefault(find(i), []).append(i)
    return [grouped[r] for r in sorted(grouped)]


# -- bridging (v4 _search_links) ------------------------------------------------------------------
def bridge(ents, cat, keep_out=(), pole="medium-electric-pole", owner="bridge", more=(),
           grid=(), node=None):
    """Shared infrastructure (CORE-V1.md §6.2): new poles joining every wire network that reaches
    no grid source to one that does, on free cells outside ``keep_out`` (a surface passes every
    plot's and claim's cells: a bridge stands only in sanctioned space). ``ents``: entities of
    ``node``, and the new poles are too; or (``node`` None) the composed surface's
    (``compose.Placed``), and the new poles stand in a node of their own whose numbers are the
    surface's cells (``e.row(e.node)``). -> (poles, lines).

    The fewest-pole chain per network is :func:`_search_links` (v4's BFS); a network joined becomes
    a source for the next. Keys continue ``<owner>/p<k>`` after the owner's existing poles.

    3.5 (Rory 11-11): ``more``, the later kinds ``--bridge-power a,b`` allows, for a network the
    first kind's chain cannot reach; ``grid``, the keys among ``ents`` of the world grid's poles
    (``power.grid_rows``): a network holding one is fed, whatever generator it reaches."""
    ents = sorted(ents, key=lambda e: natural_key(e.key))
    nets = networks(ents, cat, node)
    grid = set(grid)
    for n in nets:
        if grid & set(n["poles"]) and not n["sources"]:
            n["sources"] = ["the world grid"]
    if not any(n["sources"] for n in nets):
        return [], ["no wire network reaches a grid source: nothing to bridge to"]
    by_key = {e.key: e for e in ents}
    taken = {}
    for e in ents:
        for t in cat.cells(e.name, *_where(e, node)):
            taken[t] = e.key
    ground = _Ground(taken, set(keep_out), None, cat.size(pole))
    out = node if node is not None else Node(owner)
    supply, reach = cat.pole_supply(pole), cat.pole_reach(pole)

    def nodes(keys):
        return [_pole_node(cat, by_key[k], node) for k in keys]

    used = [int(m.group(1)) for k in by_key
            if (m := re.fullmatch(rf".*\b{re.escape(owner)}/p(\d+)", k))]
    k = max(used) + 1 if used else 0
    sources = [n for net in nets if net["sources"] for n in nodes(net["poles"])]
    poles, lines = [], []
    for net in nets:
        if net["sources"]:
            continue
        targets = nodes(net["poles"])
        path, kind, g = _search_links(ground, sources, targets, supply, reach), pole, ground
        for other in more if path is None else ():
            g = _Ground(taken, ground.keep_out, None, cat.size(other))
            g.placed = ground.placed             # one set of tiles poles stand on, any kind
            path, kind = _search_links(g, sources, targets, cat.pole_supply(other),
                                       cat.pole_reach(other)), other
            if path is not None:
                break
        where = f"the network of {net['poles'][0]} ({len(net['poles'])} poles)"
        if path is None:
            lines.append(f"cannot bridge {where}: no chain of free sanctioned tiles reaches it")
            continue
        for n in path:
            g.place(n.spot)
            poles.append(_pole(out, f"{owner}/p{k}", kind, n.cell))
            n.key = f"{owner}/p{k}"
            k += 1
        sources += path + targets
        lines.append(f"bridged {where} with {len(path)} pole{'s' if len(path) != 1 else ''}"
                     + (f" ({kind})" if kind != pole else ""))
    return poles, lines


def _search_links(ground, sources, targets, supply, reach):
    """Fewest new spots joining some node of ``sources`` to some node of ``targets``.

    BFS over free spots: a step links two pole centres within wire reach. ``[]`` when a source
    already wires to a target; ``None`` when no chain exists inside the search box. Every
    distance here is doubled, as the nodes' centres are.
    """
    for a in sources:
        for b in targets:
            if _wired(a, b):
                return []
    every = list(sources) + list(targets)
    bx0 = min(p.x2 for p in every) - 2 * BRIDGE_PAD
    bx1 = max(p.x2 for p in every) + 2 * BRIDGE_PAD
    by0 = min(p.y2 for p in every) - 2 * BRIDGE_PAD
    by1 = max(p.y2 for p in every) + 2 * BRIDGE_PAD
    # 2.1.35: across a long gap, best first (A*): the hops so far plus the hops the straight gap
    # to the nearest target still needs at least (a plain BFS walked every spot around the
    # megabase grid's 20-pole gaps). A short gap keeps the BFS order (h = 0) and its chains
    import heapq
    reach2 = 2 * reach
    tpts = [(b.x2, b.y2) for b in targets]
    gap = math.sqrt(min((a.x2 - tx) ** 2 + (a.y2 - ty) ** 2 for a in sources for tx, ty in tpts))
    far = gap > 4 * reach2

    def h(x2, y2):
        if not far:
            return 0.0
        d = math.sqrt(min((x2 - tx) ** 2 + (y2 - ty) ** 2 for tx, ty in tpts))
        return max(0.0, d / reach2 - 1.0)

    nodes, parent, queue, seen, hops = [], [], [], set(), []
    for a in sources:
        nodes.append(a)
        parent.append(None)
        hops.append(0)
        heapq.heappush(queue, (h(a.x2, a.y2), h(a.x2, a.y2), len(nodes) - 1))
    offsets = {}
    while queue:
        _f, _h, index = heapq.heappop(queue)
        node = nodes[index]
        if parent[index] is not None and any(_wired(node, b) for b in targets):
            path, k = [], index
            while parent[k] is not None:
                path.append(nodes[k])
                k = parent[k]
            return path[::-1]
        if not (bx0 <= node.x2 <= bx1 and by0 <= node.y2 <= by1):
            continue
        step = min(node.reach, reach)
        # Spots whose centre lies within ``step`` of the node, as offsets from a base spot; the
        # list depends only on the step and whether the node's centre and a spot's centre sit
        # on the same grid (``fx``, ``fy``: 0 or 1 half cell), so it is cached. ``ox``: twice
        # the first cell of a spot centred on the node
        ox, oy = node.x2 - ground.pw, node.y2 - ground.ph
        bi, bj = ox // 2, oy // 2            # scan: doubled reach, the base spot's cell
        fx, fy = ox - 2 * bi, oy - 2 * bj
        offs = offsets.get((step, fx, fy))
        if offs is None:
            d = int(math.ceil(step)) + 1     # scan: a reach in whole cells
            lim2 = 4 * (step * step + _EPS)
            offs = [(di, dj) for dj in range(-d, d + 1) for di in range(-d, d + 1)
                    if (2 * di - fx) ** 2 + (2 * dj - fy) ** 2 <= lim2]
            offsets[(step, fx, fy)] = offs
        for di, dj in offs:
            spot = (bi + di, bj + dj)
            if spot in seen or not ground.free(spot):
                continue
            seen.add(spot)
            child = _spot_node(ground, spot, supply, reach, bridge=True)
            nodes.append(child)
            parent.append(index)
            hops.append(hops[index] + 1)
            # a child that wires to a target needs no more hops: it comes off the queue first
            # among its equals, the fewest spots still (the goal is tested as a node is taken)
            # ties go to the child nearer the target (none on a short gap: h is 0 there)
            hc = 0.0 if any(_wired(child, b) for b in targets) else max(1.0, h(child.x2, child.y2))
            heapq.heappush(queue, (hops[-1] + hc, hc, len(nodes) - 1))
    return None


# -- the step -------------------------------------------------------------------------------------
_OWN_POLE = re.compile(r"p\d+")


def _is_own_pole(e, owner, cat):
    """A pole a previous run of this cover placed: ``<owner>/p<k>``."""
    return (e.owner == owner and _OWN_POLE.fullmatch(e.key[len(owner) + 1:]) is not None
            and _kind(cat, e) == "electric-pole")


def _kind(cat, e):
    try:
        return cat.kind(e.name)
    except KeyError:
        return None


def _needs_power(cat, e):
    try:
        return cat.is_electric(e.name) or cat.kind(e.name) in GRID_SOURCE_TYPES
    except KeyError:
        return False


def _check_args(lay, cat, pole, owner):
    if not owner or owner.startswith("~") or " " in owner:
        raise ValueError(f"cover owner {owner!r}: a cover name is one word, not a net")
    if owner in lay.insts or any(p.startswith(owner + "/") for p in lay.insts):
        raise ValueError(f"cover owner {owner!r} is an inst path of {lay.name}")
    rec = lay.covers.get(owner)
    if rec is not None and rec.kind != "power":
        raise ValueError(f"cover {owner} is a {rec.kind} cover, not power")
    if not cat.has_entity(pole) or cat.kind(pole) != "electric-pole":
        raise ValueError(f"{pole} is not an electric pole in the catalog")


def cover_power(lay, cat, pole="medium-electric-pole", owner="power", keep_out=(), pinned=(),
                only=None, deny=(), attrs=None, frame=None, more=(), roots=(), robust=None,
                lend=(), trim=True):
    """``(poles, report)``: the poles to add to ``lay`` and a :class:`CoverReport`.

    ``lay``: a layout, or anything with its ``node``, ``name``, ``size``, ``insts``, ``covers``
    and ``entities``; every entity read and every pole returned is in ``lay.node``.

    ``frame`` (2.1.35): the box (x0, y0, x1, y1), its first and last cells, new poles stand in,
    in place of the layout's frame (a sealed unit's, :func:`cover_power_units`).

    ``keep_out`` is an iterable of ``(x, y)`` cells no pole may use (a route's cells, a reserved
    lane). ``pinned``: the committed poles to keep where they still fit, entities of ``lay.node``
    (they come back among ``poles``, under their own keys). A pinned pole of another kind than
    ``pole`` is not kept: it is laid again in the new kind (3.1, Rory 11-08: nothing the diff
    found built reaches the cover; 2.0.1 had kept a built pole of the old kind from
    ``out/standing.json``). ``lay`` is not changed.

    2.1 (power domains, ``fkcore.domains``): ``only``, the keys of the entities and poles of one
    domain (None: all of them); every other entity's tiles stay taken, and its poles are no wire
    nodes. ``deny``: the boxes of other domains' machines, which no new pole's supply
    area may reach (an entity that only such spots could power is a ``domain-overlap`` line).
    ``attrs``: the new poles' attrs (``domain=NAME``).

    3.5 (PLAN-POWER P2, Rory 11-11: "if multiple are allowed they can always be mixed"):
    ``more``, the later kinds ``--pole a,b`` allows, in order. The cover lays ``pole``; a load no
    free spot of it powers goes to the next kind, that load alone (FRICTION 11-11, "cover power:
    all 25 spots taken": the sim's powerfix.py put in the other kind by hand), and a component
    no chain of ``pole`` joins is bridged with the next. With no ``more`` nothing changes.

    3.5 (P1, Rory 11-11: "world power is a type of global parameter"): ``roots``, the world
    grid's standing poles near the frame (``power.Root``, in this layout's frame). They are wire
    nodes and power what their supply reaches; every root of one grid id is one component, which
    is the main one the cover bridges to; they are never laid, moved, pruned or returned.

    P7 (Rory 11-12, PLAN-POWER): ``robust``, a :class:`fkcore.robust.Spec` (its seed in this
    layout's frame): after the prune, poles are added (DNP poles built first) until no pole's
    loss strands more than the tier or budget allows and every box round the seed is one
    network, where a chain of free spots can do it; what is left is a ``power-fragile`` check.
    None (or an empty Spec) changes nothing.

    91-stage-cover (staging a design with ``dnp``, 11-22): ``lend``, the keys of DNP poles of
    ``lay`` that an earlier pass laid for DNP pieces (a sealed unit's, :func:`cover_power_units`).
    They are wire nodes and power what they reach, as they do in the build with nothing DNP, so
    the cover lays the same poles in both; the ones the built part needs to stay powered and
    joined come back as ``report.woken`` (the caller builds them), where 4.0.22 laid new poles
    beside them that the full design does not have (t1, 11-22: three in a stage's step file,
    ordered out again by the next stage's paste).

    ``trim`` (Rory 11-22: "one grid, that has got extra poles removed for the earlier stages, or
    just always there"): True, the poles that power nothing built and join nothing built are
    ``dnp=1`` (the grid trimmed to the stage, 2.0.63 and FRICTION 11-11); False, every pole is
    built, the lent ones too (the grid always there). Either way the poles laid are the same.
    """
    _check_args(lay, cat, pole, owner)
    node = lay.node
    lend = frozenset(lend)
    more = tuple(dict.fromkeys(k for k in more if k != pole))
    for k in more:
        if not cat.has_entity(k) or cat.kind(k) != "electric-pole":
            raise ValueError(f"{k} is not an electric pole in the catalog")
    s, wire = cat.pole_supply(pole), cat.pole_reach(pole)
    rows = sorted(lay.entities.values(), key=lambda e: natural_key(e.key))
    rows = [e for e in rows if not _is_own_pole(e, owner, cat)]

    # Tiles taken, existing poles as wire nodes, and the entities that need power.
    taken, existing, electric, unbuilt, enames, lent = {}, [], [], set(), [], []
    for e in rows:
        try:
            tiles = fkp.cells_of(cat, e, node)
        except fkp.Mismatch:
            raise                    # an entity of another node: the caller's to fix
        except (KeyError, ValueError):
            continue                                 # unknown or misplaced: invariants say so
        for t in sorted(tiles):
            taken.setdefault(t, e.key)
        kind = _kind(cat, e)
        if only is not None and e.key not in only:
            continue                                 # another domain's: its tiles stay taken
        if kind == "electric-pole" and e.attrs.get("dnp"):
            # 2.0.63: a DNP pole is never built, so it powers nothing; its tiles stay taken. What
            # a DNP piece would power still gets its poles, ready for when it is built (and DNP
            # themselves while only DNP pieces need them: _dnp_poles)
            if e.key in lend:
                # 91: a pole of the layout that is the cover's to build: a node in its place
                # among the others (the order decides the main component and the bridges)
                lent.append(_pole_node(cat, e, node))
                existing.append(lent[-1])
            continue
        if kind == "electric-pole":
            existing.append(_pole_node(cat, e, node))
        elif _needs_power(cat, e):
            if e.attrs.get("dnp"):
                unbuilt.add(len(electric))
            electric.append((e.key, _box_of(tiles)))
            enames.append(e.name)
    # the world grid's poles: wire roots that stand in the world (their cells are taken), first,
    # so that their component is the main one every other is bridged to
    grid_nodes = []
    for r in roots:
        try:
            for t in sorted(cat.cells(r.name, tuple(r.cell))):
                taken.setdefault(t, r.key)
        except fkp.Mismatch:
            raise                    # an entity of another node: the caller's to fix
        except (KeyError, ValueError):
            continue
        grid_nodes.append(_root_node(cat, r))
    ground = _Ground(taken, {(x, y) for x, y in keep_out}, fkp.extent(lay), cat.size(pole), deny,
                     s)
    if frame is not None:
        ground.bounds = tuple(frame)
    # 3.5: a ground per allowed kind (its footprint and supply), sharing the tiles poles stand on
    grounds = {pole: ground}
    for k in more:
        gk = _Ground(taken, ground.keep_out, fkp.extent(lay), cat.size(k), deny, cat.pole_supply(k))
        gk.bounds, gk.placed = ground.bounds, ground.placed
        grounds[k] = gk

    def ground_of(n):
        return grounds.get(n.name or pole, ground)

    # The committed poles of an allowed kind that still fit: kept as they stand (wire nodes,
    # prunable last). One of another kind is laid again (3.1).
    kept, names = [], {}
    for e in sorted(pinned, key=lambda e: natural_key(e.key)):
        try:
            tiles = fkp.cells_of(cat, e, node)
        except fkp.Mismatch:
            raise                    # an entity of another node: the caller's to fix
        except (KeyError, ValueError):
            continue
        spot = (min(x for x, _y in tiles), min(y for _x, y in tiles))
        if e.name not in grounds:
            continue
        if not grounds[e.name].free(spot):
            continue
        grounds[e.name].place(spot)
        kept.append(_pole_node(cat, e, node, spot=spot,
                               name=None if e.name == pole else e.name))
        names[e.key] = e.name
    keep_keys = {n.key for n in kept}
    own_poles = existing
    existing = grid_nodes + existing
    fixed = len(existing)                        # the layout's own wire nodes, never pruned
    existing = existing + kept

    def powered(rect, nodes):
        return any(_overlap(rect, n.x2, n.y2, n.supply) for n in nodes)

    # 1. Cover: greedy over the free spots that power entities the existing poles do not.
    pending = [i for i, (_k, rect) in enumerate(electric) if not powered(rect, existing)]
    ref = None
    # the tie-break's centroid is the design's own poles' (a root may stand far outside), in
    # doubled units as the centres are: a distance to compare, not a position
    near = own_poles + kept
    if near:
        ref = (sum(n.x2 for n in near) / len(near),
               sum(n.y2 for n in near) / len(near))

    def greedy(g, sup, reach, todo, kind=None):
        candidates = {}
        for i in sorted(todo):
            for spot in g.spots_powering(electric[i][1], sup):
                if g.free(spot):
                    candidates.setdefault(spot, set()).add(i)
        got, left = [], set(todo)
        while left:
            best, best_key = None, None
            for spot, covers in candidates.items():
                count = len(covers & left)
                if count == 0 or not g.free(spot):
                    continue
                dist = 0.0
                if ref is not None:
                    cx2, cy2 = g.centre2(spot)
                    dist = (cx2 - ref[0]) ** 2 + (cy2 - ref[1]) ** 2
                key = (count, -dist, -spot[1], -spot[0])
                if best_key is None or key > best_key:
                    best, best_key = spot, key
            if best is None:
                break
            g.place(best)
            got.append(_spot_node(g, best, sup, reach, name=kind))
            left -= candidates[best]
        return got, left

    chosen, left = greedy(ground, s, wire, pending)
    # 1b. The kind ladder (P2): what the first kind has no free spot for, the next kinds, in order
    for k in more:
        if not left:
            break
        got, left = greedy(grounds[k], cat.pole_supply(k), cat.pole_reach(k), left, k)
        chosen += got

    # 2. Bridge: join every component to the main one while some chain of free spots can.
    nodes = existing + chosen
    groups = _groups(nodes)
    while len(groups) > 1:
        main = groups[0]
        ranked = []
        for other in groups[1:]:
            d = min((nodes[i].x2 - nodes[j].x2) ** 2 + (nodes[i].y2 - nodes[j].y2) ** 2
                    for i in main for j in other)
            ranked.append((d, other[0], other))
        ranked.sort(key=lambda r: (r[0], r[1]))
        added = None
        for d, _first, other in ranked:
            # 2.1.35: first from the poles near the gap only (the megabase grid's band pass
            # walked out from every pole of a main grid hundreds strong, for each of 27 joins),
            # then, when that finds no chain, from them all
            src, dst = [nodes[i] for i in main], [nodes[i] for i in other]
            lim = (math.sqrt(d) + 2 * (2 * wire)) ** 2           # doubled, as ``d`` is
            near_src = [a for a in src
                        if min((a.x2 - b.x2) ** 2 + (a.y2 - b.y2) ** 2 for b in dst) <= lim]
            near_dst = [b for b in dst
                        if min((a.x2 - b.x2) ** 2 + (a.y2 - b.y2) ** 2 for a in near_src) <= lim]
            path = None
            if len(near_src) < len(src) or len(near_dst) < len(dst):
                path = _search_links(ground, near_src, near_dst, s, wire)
            if not path:
                path = _search_links(ground, src, dst, s, wire)
            if path:
                added = path
                break
        for k in more if added is None else ():
            # 3.5: a component no chain of the first kind joins, with the next kind (a smaller
            # footprint through a gap, a longer reach across one)
            for d, _first, other in ranked:
                path = _search_links(grounds[k], [nodes[i] for i in main],
                                     [nodes[i] for i in other], cat.pole_supply(k),
                                     cat.pole_reach(k))
                if path:
                    for n in path:
                        n.name = k
                    added = path
                    break
            if added is not None:
                break
        if added is None:
            break
        for n in added:
            ground_of(n).place(n.spot)
            nodes.append(n)
        groups = _groups(nodes)

    # 3. Prune: a new pole whose entities others power too, and whose loss splits nothing, goes.
    # New poles first (newest first), then the pinned ones, and a pinned pole only when it
    # powers nothing at all (a new one never replaces it). A bridge kept to join a pole that went
    # is looked at again.
    rects = [rect for _k, rect in electric]
    order = [n for n in reversed(nodes) if n.spot is not None and n.key not in keep_keys] + \
            [n for n in reversed(nodes) if n.key in keep_keys]
    pruned = 0
    while order:
        n = order.pop(0)
        if n.key in keep_keys and any(_overlap(r, n.x2, n.y2, n.supply) for r in rects):
            continue
        rest = [m for m in nodes if m is not n]
        if any(not powered(r, rest) for r in rects if _overlap(r, n.x2, n.y2, n.supply)):
            continue
        regrouped = _groups(rest)
        if len(regrouped) > len(groups):
            continue
        if n.key in keep_keys:
            # 67-router-keep R3: a new pole never replaces a pinned one, bridges included. A
            # pinned bridge goes only when it joins nothing even without the new poles that
            # power nothing (fk-s3: a new bridge to a new chest made a standing one redundant,
            # and it moved a tile in the game)
            bare = {id(m) for m in rest if m.key not in keep_keys and m.spot is not None
                    and not any(_overlap(r, m.x2, m.y2, m.supply) for r in rects)}
            base = [m for m in nodes if id(m) not in bare]
            if len(_groups([m for m in base if m is not n])) > len(_groups(base)):
                continue
        nodes, groups = rest, regrouped
        ground_of(n).lift(n.spot)
        pruned += 1
        # A neighbour kept only to join this one may be idle now: it is looked at again.
        order += [m for m in rest if m.spot is not None and _wired(m, n)
                  and all(m is not o for o in order)]

    idle = set()
    if trim and (unbuilt or lent):       # (not trim: every pole is built)
        built = [rect for i, (_k, rect) in enumerate(electric) if i not in unbuilt]
        # the lent poles are the cover's to build or leave, like its own: after the roots
        lent_ids = {id(n) for n in lent}
        stand = [n for n in nodes[:fixed] if id(n) not in lent_ids]
        idle = _dnp_poles(stand + [n for n in nodes if id(n) in lent_ids] + nodes[fixed:],
                          len(stand), built, powered)
    rob_net = None
    if robust:
        # P7: what holds the asked tier, budget and seed, on the network that is built
        def rob_net():
            return _robust_net(cat, nodes, idle, electric, enames, unbuilt)
        for n in _hold(robust, nodes, idle, rob_net, grounds, pole, more, cat):
            ground_of(n).place(n.spot)

    # Keys north to south, then west to east, after the pinned ones'; the report.
    new = sorted((n for n in nodes if n.spot is not None and n.key not in keep_keys),
                 key=lambda n: (n.spot[1], n.spot[0]))
    top = max([int(k.rsplit("/p", 1)[1]) for k in keep_keys] + [-1]) + 1
    poles = [_pole(node, f"{owner}/p{top + k}", n.name or pole, n.cell, attrs)
             for k, n in enumerate(new)]
    key_of = {id(n): e.key for n, e in zip(new, poles)}
    for n in nodes:
        if n.key is not None:
            key_of[id(n)] = n.key
    still = [n for n in nodes if n.key in keep_keys]
    poles += [_pole(node, n.key, names.get(n.key, pole), n.cell, attrs) for n in still]
    dnp_poles = 0
    if idle:
        for e, n in [(e, n) for n, e in zip(new, poles)] + [(e, n) for n, e in
                                                             zip(still, poles[len(new):])]:
            if id(n) in idle:
                e.attrs["dnp"] = 1
                dnp_poles += 1
    uncovered, checks = [], []
    for key, rect in electric:
        if not powered(rect, nodes):
            # a sealed unit's pass (cover_power_units) has no layout size, only its frame: the
            # 3.1.3 crash on plasticcol's edge beacon (fk-run2 FRICTION.md, PLAN-ORGANIC D3)
            reason = _why_not(ground, rect, s, pole, fkp.extent(lay), frame,
                              sealed=getattr(lay, "box", None) is None and frame is not None)
            if more:
                reason += f"; no free spot of {', '.join(more)} powers it either"
            uncovered.append((key, reason))
            checks.append(Check("domain-overlap" if "another power domain" in reason
                                else "NO_POWER", key, reason))
    splits = []
    for g in groups[1:]:
        keys = [key_of[id(nodes[i])] for i in g]
        splits.append(keys)
        shown = ", ".join(keys[:_SHOW]) + (f" ... {len(keys) - _SHOW} more" if len(keys) > _SHOW
                                           else "")
        checks.append(Check("power-split", f"cover {owner}",
                            f"{shown} ({len(keys)} pole{'s' if len(keys) != 1 else ''}) cannot be "
                            f"wired to the {'world' if grid_nodes else 'main'} grid: no chain of "
                            f"free spots at most {_num(wire)} tiles apart joins them"))
    by_kind = {}
    for e in poles:
        by_kind[e.name] = by_kind.get(e.name, 0) + 1
    rep = CoverReport(owner, pole, [e.key for e in poles], len(electric),
                      len(electric) - len(uncovered), len(groups), uncovered, splits,
                      sum(1 for n in new if n.bridge), pruned, fixed - len(grid_nodes), checks,
                      len(still), dnp_poles, (pole,) + more, by_kind, len(grid_nodes))
    rep.woken = [n.key for n in lent if id(n) not in idle]
    if rob_net is not None:
        rep.robust_added = sum(1 for n in new if n.robust)
        rep.robust_lines, more_checks = _robust_report(robust, rob_net(), nodes, pole, owner,
                                                       rep.robust_added)
        rep.checks += more_checks
    return poles, rep


def _dnp_poles(nodes, fixed, built, powered):
    """{id(node)}: the cover's poles that only DNP pieces need (FRICTION 11-11: a bootstrap stage
    of 1590 DNP rows and a 39-entity seed came with 94 poles, 4-22 of them needed). Kept: a greedy
    cover of the built electric entities (``built``, tile rects) the layout's own poles
    (``nodes[:fixed]``) do not power, and the shortest wire paths that join them to those poles,
    or to each other where a component has none. The rest stay laid out, DNP, ready for when
    their pieces are built."""
    roots = nodes[:fixed]
    root_ids = {id(n) for n in roots}
    ours = nodes[fixed:]
    left = [r for r in built if not powered(r, roots)]
    need = []
    while left:
        best = max(ours, key=lambda n: sum(_overlap(r, n.x2, n.y2, n.supply) for r in left),
                   default=None)
        if best is None or not any(_overlap(r, best.x2, best.y2, best.supply) for r in left):
            break
        need.append(best)
        left = [r for r in left if not _overlap(r, best.x2, best.y2, best.supply)]
    keep = {id(n) for n in need}
    for group in _groups(nodes):
        members = [nodes[i] for i in group]
        terms = [n for n in members if id(n) in keep]
        if not terms:
            continue
        tree = {id(n) for n in members if id(n) in root_ids} or {id(terms[0])}
        for _round in range(len(terms)):
            if all(id(t) in tree for t in terms):
                break
            # breadth first from the tree to the nearest terminal not on it
            prev, frontier, hit = {}, [n for n in members if id(n) in tree], None
            seen = {id(n) for n in frontier}
            while frontier and hit is None:
                nxt = []
                for a in frontier:
                    for b in members:
                        if id(b) in seen or not _wired(a, b):
                            continue
                        seen.add(id(b))
                        prev[id(b)] = a
                        if id(b) in keep and id(b) not in tree:
                            hit = b
                            break
                        nxt.append(b)
                    if hit is not None:
                        break
                frontier = nxt
            if hit is None:
                break
            n = hit
            while id(n) not in tree:
                tree.add(id(n))
                n = prev[id(n)]
        keep |= tree
    idle = {id(n) for n in ours if id(n) not in keep}
    if _keeps_power(nodes, fixed, built, idle):
        return idle
    return _prune_safely(nodes, fixed, built)


def _keeps_power(nodes, fixed, built, idle):
    """Rory 11-11: "a system that automatically removes power poles needs to ensure that it never
    causes something to de power". True when, without the ``idle`` poles: every built entity
    (``built``, its rect: grid sources among them, so a generator stays on its grid) still stands
    in a kept pole's supply area, and in every wire component of all the poles, the layout's own
    poles and the kept poles that power something built are still one wire component."""
    kept = [n for n in nodes if id(n) not in idle]
    for r in built:
        if not any(_overlap(r, n.x2, n.y2, n.supply) for n in kept) \
                and any(_overlap(r, n.x2, n.y2, n.supply) for n in nodes):
            return False                 # (one no pole powers at all is NO_POWER's, not ours)
    root_ids = {id(n) for n in nodes[:fixed]}
    now = {}
    for k, group in enumerate(_groups(kept)):
        for i in group:
            now[id(kept[i])] = k
    for group in _groups(nodes):
        terms = {now[id(nodes[i])] for i in group
                 if id(nodes[i]) in now and (id(nodes[i]) in root_ids
                                             or any(_overlap(r, nodes[i].x2, nodes[i].y2,
                                                             nodes[i].supply) for r in built))}
        if len(terms) > 1:
            return False
    return True


def _prune_safely(nodes, fixed, built):
    """The slow road when the greedy pick fails :func:`_keeps_power`: the cover's poles one at a
    time, newest first, each made DNP only when the check still holds without it."""
    idle = set()
    for n in reversed(nodes[fixed:]):
        trial = idle | {id(n)}
        if _keeps_power(nodes, fixed, built, trial):
            idle = trial
    return idle


# -- P7: robustness (Rory 2026-11-12) -------------------------------------------------------------
def _robust_net(cat, nodes, idle, electric, enames, unbuilt):
    """The built network as a :class:`fkcore.robust.Net`: every node but the DNP ones, the built
    loads with their draw (``facts.energy_w``, 0 when unknown), the grid sources as roots."""
    from . import facts, robust
    loads, sources, keys = [], [], []
    for i, (key, rect) in enumerate(electric):
        if i in unbuilt:
            continue
        name = enames[i]
        try:
            kind = cat.kind(name)
        except KeyError:
            kind = None
        if kind in GRID_SOURCE_TYPES:
            sources.append(rect)
            continue
        loads.append((rect, float(facts.energy_w(name) or 0.0)))
        keys.append(key)
    net = robust.Net(nodes, loads, sources, [i for i, n in enumerate(nodes) if id(n) in idle])
    net.keys = keys
    return net


class _InBox:
    """A ground whose free spots are only those whose centre stands within box distance ``r2``
    (doubled) of the doubled point ``seed2`` (P7's seed repair: a pole that joins a box's
    networks stands in that box)."""

    def __init__(self, ground, seed2, r2):
        self.g, self.seed2, self.r2 = ground, seed2, r2
        self.pw, self.ph = ground.pw, ground.ph

    def origin(self, spot):
        return self.g.origin(spot)

    def centre2(self, spot):
        return self.g.centre2(spot)

    def free(self, spot):
        if not self.g.free(spot):
            return False
        cx2, cy2 = self.g.centre2(spot)
        return max(abs(cx2 - self.seed2[0]), abs(cy2 - self.seed2[1])) <= self.r2 + 2 * _EPS


def _hold(spec, nodes, idle, net_of, grounds, pole, more, cat):
    """P7's repair: while a box round the seed is two networks, or a loss (a pole and the poles
    round it, :meth:`fkcore.robust.Net.area`) strands more than ``spec`` allows, join the cut
    side to the fed side round the lost area: first through DNP poles already laid out
    (``idle``, built from now on), else with a chain of new poles on free spots outside it (the
    bridge search, the allowed kinds in order). A round repairs every loss that touches no pole an
    earlier repair of the round touched, then the network is judged again (11-12: one repair a
    round took 11 to 19 minutes on 600-pole factories). Appends the new nodes to ``nodes`` and
    returns them; a cut nothing can join is left for the report."""
    from . import robust as robustmod
    added, stuck = [], set()
    for _round in range(2 * len(nodes) + 16):
        net = net_of()
        jobs = []
        if spec.seed is not None:
            sp = net.seed_split(spec.seed)
            if sp is not None and ("seed", sp.r2, tuple(sp.apart)) not in stuck:
                jobs = [(("seed", sp.r2, tuple(sp.apart)), sp.main, sp.apart,
                     (robustmod.seed2(spec.seed), sp.r2), None, ())]
        if not jobs:
            jobs = [(("loss",) + f.key, f.fed, f.cut, None, f.pole, f.gone)
                    for f in net.faults(spec) if ("loss",) + f.key not in stuck]
        if not jobs:
            break
        touched = set()
        for key, fed, cut, box, lost, gone in jobs:
            if touched.intersection(cut) or touched.intersection(gone):
                continue                         # the next round judges it on the new poles
            touched.update(cut)
            touched.update(gone)
            src = [nodes[i] for i in fed]
            dst = [nodes[i] for i in cut]
            if not src or not dst:
                stuck.add(key)
                continue
            away = None
            if lost is not None:
                away = (nodes[lost], spec.area)
            path = _wake(nodes, idle, src, dst, box, away)
            if path:
                for n in path:
                    idle.discard(id(n))
                continue
            path = _chain(grounds, pole, more, cat, src, dst, box, away)
            if not path:
                stuck.add(key)
                continue
            for n in path:
                n.robust, n.bridge = True, False
                grounds[n.name or pole].place(n.spot)
                nodes.append(n)
                added.append(n)
    return added


def _in_area(x2, y2, reach, away):
    """True when a pole of ``reach`` centred at the doubled point x2, y2 would go with
    ``away``'s loss ((the lost node, the area's width or None for the poles in wire reach of
    it))."""
    lost, width = away
    if width is None:
        r = min(reach, lost.reach) + _EPS
        return (x2 - lost.x2) ** 2 + (y2 - lost.y2) ** 2 <= (2 * r) ** 2
    h2 = 2 * (width / 2.0 + _EPS)      # scan: half the area's width, doubled (a reach)
    return abs(x2 - lost.x2) <= h2 and abs(y2 - lost.y2) <= h2


class _Away:
    """A ground whose free spots are those whose pole would not go with a loss (``away``):
    a bypass that stands in the lost area goes with it."""

    def __init__(self, ground, away, reach):
        self.g, self.away, self.reach = ground, away, reach
        self.pw, self.ph = ground.pw, ground.ph

    def origin(self, spot):
        return self.g.origin(spot)

    def centre2(self, spot):
        return self.g.centre2(spot)

    def free(self, spot):
        if not self.g.free(spot):
            return False
        cx2, cy2 = self.g.centre2(spot)
        return not _in_area(cx2, cy2, self.reach, self.away)


def _wake(nodes, idle, src, dst, box, away=None):
    """The fewest DNP poles (``idle``) that join ``src`` to ``dst``, pole to pole in reach, all
    inside ``box`` ((seed2, r2), doubled) when given and none in ``away``'s lost area; None when
    they cannot."""
    pool = [n for n in nodes if id(n) in idle
            and (box is None or max(abs(n.x2 - box[0][0]), abs(n.y2 - box[0][1]))
                 <= box[1] + 2 * _EPS)
            and (away is None or not _in_area(n.x2, n.y2, n.reach, away))]
    if not pool:
        return None
    prev, queue = {}, deque()
    for n in pool:
        if any(_wired(n, a) for a in src):
            prev[id(n)] = None
            queue.append(n)
    while queue:
        a = queue.popleft()
        if any(_wired(a, b) for b in dst):
            path = [a]
            while prev[id(path[-1])] is not None:
                path.append(prev[id(path[-1])])
            return path
        for b in pool:
            if id(b) not in prev and _wired(a, b):
                prev[id(b)] = a
                queue.append(b)
    return None


def _chain(grounds, pole, more, cat, src, dst, box, away=None):
    """The fewest new poles joining ``src`` to ``dst`` (:func:`_search_links`), the allowed kinds
    in order, inside ``box`` when given and outside ``away``'s lost area; their ``name`` set for
    a kind after the first."""
    for k in (pole,) + tuple(more):
        g = grounds[k]
        sup, reach = cat.pole_supply(k), cat.pole_reach(k)
        if box is not None:
            g = _InBox(g, box[0], box[1])
        if away is not None:
            g = _Away(g, away, reach)
        d = min((a.x2 - b.x2) ** 2 + (a.y2 - b.y2) ** 2 for a in src for b in dst)
        lim = (math.sqrt(d) + 2 * (2 * reach)) ** 2           # doubled, as ``d`` is
        near = [a for a in src
                if min((a.x2 - b.x2) ** 2 + (a.y2 - b.y2) ** 2 for b in dst) <= lim]
        path = _search_links(g, near, dst, sup, reach)
        if not path and len(near) < len(src):
            path = _search_links(g, src, dst, sup, reach)
        if path:
            for n in path:
                n.name = None if k == pole else k
            return path
    return None


def _at(n):
    return f"{n.cell[0]},{n.cell[1]}"


def _robust_report(spec, net, nodes, pole, owner, added):
    """(lines, checks) for ``spec`` on the built network ``net``: one line per measure, a
    ``power-fragile`` check per pole that breaks the tier or budget and one for the seed."""
    lines, checks = [], []
    from .robust import Spec
    hint = "; `stop_on power-fragile` holds the build"

    def pole_at(i):
        return f"the {nodes[i].name or pole} at {_at(nodes[i])}"

    if spec.loss:
        faults = net.faults(spec)
        worst = net.worst(spec.area)
        head = f"robust {Spec(spec.tier, spec.budget, area=spec.area).text()}"
        lost = ("the poles in its reach" if spec.area is None
                else f"the poles in the {_num(spec.area)}-tile box round it")
        if worst is None:
            lines.append(f"{head}: holds; no pole's loss, with {lost}, darkens more than their "
                         "own supply areas")
        else:
            w = (f"worst {pole_at(worst.pole)}: {len(worst.loads)} "
                 f"load{'s' if len(worst.loads) != 1 else ''}, {net.share(worst)}")
            lines.append(f"{head}: " + (f"{len(faults)} pole{'s' if len(faults) != 1 else ''} "
                                         f"break it; {w}" if faults else f"holds; {w}"))
        for f in faults[:_SHOW + 2]:
            cut = ", ".join(_at(nodes[i]) for i in f.cut[:_SHOW]) + \
                (f" ... {len(f.cut) - _SHOW} more" if len(f.cut) > _SHOW else "")
            gone = len(f.gone) - 1
            checks.append(Check(
                "power-fragile", f"cover {owner} {pole_at(f.pole)}",
                f"its loss, with {lost} ({gone} pole{'s' if gone != 1 else ''}), darkens "
                f"{len(f.loads)} load{'s' if len(f.loads) != 1 else ''} "
                f"({net.share(f)}) beyond their own supply areas: {len(f.cut)} "
                f"pole{'s' if len(f.cut) != 1 else ''} cut off ({cut}); no chain of free spots "
                f"joins them round it ({spec.text()}){hint}"))
        if len(faults) > _SHOW + 2:
            checks.append(Check("power-fragile", f"cover {owner}",
                                f"{len(faults) - _SHOW - 2} more poles break {spec.text()}{hint}"))
    if spec.seed is not None:
        s = f"seed {spec.seed[0]},{spec.seed[1]}"
        sp = net.seed_split(spec.seed)
        if sp is None:
            lines.append(f"{s}: every box round it is one network")
        else:
            apart = ", ".join(_at(nodes[i]) for i in sp.apart[:_SHOW]) + \
                (f" ... {len(sp.apart) - _SHOW} more" if len(sp.apart) > _SHOW else "")
            msg = (f"in the box of radius {_num(sp.r2 / 2)} round it, the poles at {apart} stand "  # scan: a radius
                   f"apart from the seed's network: a build growing out from it is dark there "
                   f"until poles further out are built")
            lines.append(f"{s}: {msg}")
            checks.append(Check("power-fragile", f"cover {owner} {s}",
                                f"{msg}; no chain of free spots in that box joins them{hint}"))
    if added:
        lines.append(f"robust: {added} pole{'s' if added != 1 else ''} laid for it")
    return lines, checks


def wire_cap(lay, cat):
    """P7 (Rory 11-12: "a pole cant have more then 6 wires attached ... worth a check and
    warning"): ``(lines, checks)``. The copper wires a paste lays (``codec.pole_wires``, a
    spanning forest of at most ``codec.MAX_POLE_WIRES`` a pole) against the poles in reach of
    each other: where the cap leaves two wire networks inside one reach network, a ``wire-cap``
    check names the pole at the cap and the poles left off it. Nothing when the wires span
    every reach network (the usual case). DNP poles are not built, so they are left out.
    4.0.11: the base game has no cap (``codec.MAX_POLE_WIRES`` None, measured), so nothing to say."""
    from . import codec
    if codec.MAX_POLE_WIRES is None:
        return [], []
    rows = [r for r in codec.rows_of(lay, cat) if not (r.get("attrs") or {}).get("dnp")]
    poles, edges = codec.pole_reach_edges(rows, cat)
    if len(poles) < 2:
        return [], []
    wires = codec.pole_wires(rows, cat, (poles, edges))

    def comps(pairs):
        parent = {i: i for i in poles}

        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a
        for i, j in pairs:
            a, b = find(i), find(j)
            if a != b:
                parent[max(a, b)] = min(a, b)
        return {i: find(i) for i in poles}

    reach = comps((i, j) for _d, i, j in edges)
    wired = comps(wires)
    degree = dict.fromkeys(poles, 0)
    for i, j in wires:
        degree[i] += 1
        degree[j] += 1
    checks, seen = [], set()
    for _d, i, j in edges:
        if wired[i] == wired[j] or (wired[i], wired[j]) in seen:
            continue
        seen |= {(wired[i], wired[j]), (wired[j], wired[i])}
        hub, off = (i, j) if degree[i] >= codec.MAX_POLE_WIRES else (j, i)
        r, o = rows[hub], rows[off]
        left = [k for k in poles if wired[k] == wired[off]]
        at = lay.xy(lay.entities[r["src"]])
        checks.append(Check(
            "wire-cap", f"pole {r['src']}",
            f"{r['name']} at {at[0]},{at[1]} has {degree[hub]} copper wires, "
            f"the cap ({codec.MAX_POLE_WIRES}): {o['src']} and {len(left) - 1} more pole"
            f"{'s' if len(left) != 2 else ''} in reach of it get no wire to its network, so the "
            f"paste builds them as a network of their own; a pole beside it takes some of its "
            f"neighbours (`stop_on wire-cap` holds the build)"))
    if not checks:
        return [], []
    n = len(set(reach.values()))
    return [f"wire cap: {len(set(wired.values()))} wire networks where {n} reach network"
            f"{'s' if n != 1 else ''} stand (at most {codec.MAX_POLE_WIRES} copper wires a "
            "pole)"], checks


def cover_power_units(lay, cat, units, pole="medium-electric-pole", owner="power", keep_out=(),
                      attrs=None, more=(), roots=(), pinned=(), robust=None, trim=True):
    """2.1.35 (Rory 2026-11-07: power in the hierarchy, as the routing is): ``(poles, report)``
    as :func:`cover_power`, laid unit by unit. ``units``: [(path, (x0, y0, x1, y1), twin)] of the
    sealed modules, innermost first; ``twin`` is what makes two units alike (their kind and turn),
    None for none.

    Each unit gets the poles its own electric entities need and the bridges between its
    children's poles, standing in its frame; a unit alike to one laid already (the same twin, the
    same entities and keep-out in its frame) takes that one's poles, moved. A last pass over the
    whole layout powers what no unit could and joins the units' grids (the band and row
    backbones). The megabase grid's flat cover tried every spot of 6263 machines for each of its
    600 poles: ten minutes.

    3.5 (Rory 11-11): ``more``, the later allowed kinds, for every unit's pass and the last one
    (the same ladder as :func:`cover_power`); ``roots``, the world grid's poles, for the last
    pass only: it is the one that joins the units' grids, so it joins them to the world's.

    67-router-keep R3 (fk-s3 seed v2, 11-12: a new coal belt up the corridor beside v1's chain,
    and five of its poles moved a tile): ``pinned``, the committed poles; the last pass keeps the
    ones outside every unit's frame where they still fit, as :func:`cover_power` keeps its own.
    It was laid fresh each build, so any change to the top level's ground could move every pole
    of it (a unit's own poles depend only on what stands in it, and stay laid fresh).

    P7: ``robust``, for the last pass too: it judges the whole layout, the units' poles
    standing.

    91-stage-cover (11-22): a unit's poles that only its DNP pieces need are DNP, and they are
    lent to every pass above it (a parent unit's, the last one): a pass that needs one to power
    or join what is built builds it, and lays nothing new in its place, so a build with parts DNP
    has the poles of the build with nothing DNP, some of them DNP, and under the same keys.
    And a unit keeps its committed poles too (``pinned`` inside its frame, the innermost unit's
    first; one its pass has no use for is the next pass's to keep): t1, 11-22, one maker added
    to a committed mall moved three of its poles, the unit being laid fresh each build.
    ``trim``: as :func:`cover_power`'s, for every pass."""
    _check_args(lay, cat, pole, owner)
    from types import SimpleNamespace
    node = lay.node
    S = 32
    own = [e for e in lay.entities.values() if not _is_own_pole(e, owner, cat)]
    tiles_of, buckets = {}, {}
    for e in own:
        try:
            tiles_of[e.key] = fkp.cells_of(cat, e, node)
        except fkp.Mismatch:
            raise                    # an entity of another node: the caller's to fix
        except (KeyError, ValueError):
            continue
        xs = [t[0] for t in tiles_of[e.key]] or [e.xy(node)[0]]
        ys = [t[1] for t in tiles_of[e.key]] or [e.xy(node)[1]]
        for bx in range(min(xs) // S, max(xs) // S + 1):
            for by in range(min(ys) // S, max(ys) // S + 1):
                buckets.setdefault((bx, by), []).append(e)
    ko_b = {}
    for x, y in keep_out:
        ko_b.setdefault((x // S, y // S), set()).add((x, y))
    paths = [u[0] for u in units]
    pset = set(paths)

    def unit_of(key):
        parts = key.split("/")[:-1]
        best = ""
        for i in range(1, len(parts) + 1):
            if "/".join(parts[:i]) in pset:
                best = "/".join(parts[:i])
        return best

    def in_box(e, box):
        """The entity's centre stands in the box (its cells, from its first cell's corner to
        its last cell's far corner), doubled."""
        x2, y2 = _centre2(cat, e, node)
        x0, y0, x1, y1 = box
        return 2 * x0 <= x2 < 2 * x1 + 2 and 2 * y0 <= y2 < 2 * y1 + 2

    def rel(e, x0, y0):
        """An entity's origin cell, from the cell (x0, y0)."""
        x, y = e.xy(node)
        return x - x0, y - y0

    def near(box, extra=()):
        x0, y0, x1, y1 = box
        seen, out = set(), []
        for bx in range(x0 // S, x1 // S + 1):
            for by in range(y0 // S, y1 // S + 1):
                for e in buckets.get((bx, by), ()):
                    if e.key not in seen:
                        seen.add(e.key)
                        ts = tiles_of[e.key]
                        if any(cells.in_box(box, t) for t in ts) or in_box(e, box):
                            out.append(e)
        out += [p for p in extra if in_box(p, box)]
        return out

    def ko_in(box):
        x0, y0, x1, y1 = box
        out = set()
        for bx in range(x0 // S, x1 // S + 1):
            for by in range(y0 // S, y1 // S + 1):
                out |= {t for t in ko_b.get((bx, by), ()) if cells.in_box(box, t)}
        return out

    def stands(p):
        """A pole as it stands: its kind and origin cell."""
        return (p.name,) + p.xy(node)

    mine = {}
    for e in own:
        mine.setdefault(unit_of(e.key), set()).add(e.key)
    placed, twins, laid, reused = [], {}, 0, 0
    pool = sorted(pinned, key=lambda e: natural_key(e.key))     # the committed poles not kept yet
    nospot = []                  # (unit, box, entity key, why): no spot inside the unit's frame
    for i, (path, box, twin) in enumerate(units):
        own_keys = mine.get(path, set())
        rows = near(box, placed)
        kids = [p for p in placed if in_box(p, box)]
        kid_keys = {p.key for p in kids}
        if not any(_needs_power(cat, e) for e in rows if e.key in own_keys) and len(kids) < 2:
            continue
        x0, y0 = box[0], box[1]
        ko = ko_in(box)
        pins = [p for p in pool if in_box(p, box)]
        key = None
        if twin is not None:
            key = (twin, box[2] - x0, box[3] - y0,
                   tuple(sorted((e.name,) + rel(e, x0, y0) + (
                                 -1 if e.d(node) is None else e.d(node),
                                 e.key in own_keys or e.key in kid_keys,
                                 # 4.0.1 (onebase 11-13, the Science island): a twin with other
                                 # cells built is not alike; its poles' dnp marks follow what it
                                 # builds
                                 bool((e.attrs or {}).get("dnp"))) for e in rows)),
                   tuple(sorted((t[0] - x0, t[1] - y0) for t in ko)),
                   tuple(sorted((p.name,) + rel(p, x0, y0) for p in pins)))
        if key is not None and key in twins:
            src_x, src_y, src_poles, src_dark, src_woken = twins[key]
            for p in kids:               # the children's poles the twin's pass built, here too
                if rel(p, x0, y0) in src_woken:
                    p.attrs.pop("dnp", None)
            got = []
            for k, p in enumerate(src_poles):
                x, y = p.xy(node)
                got.append(_pole(node, f"{owner}~{i}/p{k}", p.name,
                                 (x - src_x + x0, y - src_y + y0), p.attrs))
            reused += 1
            at = {rel(e, x0, y0): e.key for e in rows if e.key in own_keys}
            dark = [(at[r], why) for r, why in src_dark if r in at]
        else:
            sub = SimpleNamespace(name=lay.name, size=None, insts={}, covers={},
                                  entities={e.key: e for e in rows}, node=node)
            only = own_keys | {p.key for p in kids}
            asleep = {p.key: p for p in kids if p.attrs.get("dnp")}
            poles = None
            if pins:
                # SPEC U1 (example compact, 12-07): the last pass lays poles inside a unit's
                # frame too (for what stands there and is not the unit's), and the next build
                # offered them to the unit as its own committed poles: it kept two of the last
                # pass's, had no use left for one of its own, and the layout lost a pole with
                # nothing changed. So where everything the unit would lay with nothing committed
                # already stands, that is what it keeps, and the other committed poles in its
                # frame stay the passes' above it
                stood = {stands(p) for p in pins}
                poles, urep = cover_power(sub, cat, pole=pole, owner=f"pw{i}", keep_out=ko,
                                          only=only, attrs=attrs, frame=box, more=more,
                                          lend=asleep, trim=trim)
                if not all(stands(p) in stood for p in poles):
                    poles = None
            if poles is None:
                poles, urep = cover_power(sub, cat, pole=pole, owner=f"pw{i}", keep_out=ko,
                                          only=only, attrs=attrs, frame=box, more=more,
                                          lend=asleep, pinned=pins, trim=trim)
            for k in urep.woken:
                asleep[k].attrs.pop("dnp", None)
            got = [_pole(node, f"{owner}~{i}/p{k}", p.name, p.xy(node), p.attrs)
                   for k, p in enumerate(poles)]
            laid += 1
            # 43-hierarchy (PLAN-ORGANIC D3): an entity of the unit no spot inside its frame
            # powers (the lab's beacon on a cell's edge) is a check line, not a crash; the last
            # pass may still power it from outside, and the line says the cell does not
            dark = [(k, why) for k, why in urep.uncovered if k in own_keys]
            if key is not None:
                # (copies: a pass above may build a DNP pole of ``got`` later)
                twins[key] = (x0, y0, [dataclasses.replace(p, attrs=dict(p.attrs)) for p in got],
                              [(rel(sub.entities[k], x0, y0), why) for k, why in dark],
                              {rel(asleep[k], x0, y0) for k in urep.woken})
        nospot += [(path, box, k, why) for k, why in dark]
        here = {stands(p) for p in got}
        pool = [p for p in pool if stands(p) not in here]
        placed += got
        for p in got:
            tiles_of[p.key] = fkp.cells_of(cat, p, node)
    # the last pass: the whole layout, the units' poles standing as wire nodes
    whole = SimpleNamespace(name=lay.name, box=lay.box, insts=lay.insts, covers=lay.covers,
                            node=node,
                            entities={**{e.key: e for e in own}, **{p.key: p for p in placed}})
    top = pool
    asleep = {p.key: p for p in placed if p.attrs.get("dnp")}
    last, rep = cover_power(whole, cat, pole=pole, owner=owner, keep_out=keep_out, attrs=attrs,
                            more=more, roots=roots, pinned=top, robust=robust, lend=asleep,
                            trim=trim)
    for k in rep.woken:
        asleep[k].attrs.pop("dnp", None)
    for path, box, k, why in nospot:
        x0, y0 = box[0], box[1]
        w, h = cells.box_size(box)
        rep.checks.append(Check(
            "no-pole-spot", k,
            f"no free tile inside {path}'s {w}x{h} frame at {x0},{y0} holds a {pole} "
            f"that powers it ({why.split(': ', 1)[-1]}); a sealed module powers its own frame: "
            "move it into the parent, or leave a tile free beside it"))
    # Keys: a pole that stands where a committed one of its kind stood keeps that one's key (91:
    # one pole more in the mall renumbered every pole south of it); the others north to south,
    # then west to east (by their centres), after them. With nothing committed that is p0.. by
    # place, as before.
    was = {stands(p): p.key for p in pinned if _is_own_pole(p, owner, cat)}
    allp = sorted(placed + last, key=lambda p: _centre2(cat, p, node)[::-1])
    old = [p for p in allp if stands(p) in was]
    top = max([int(was[stands(p)].rsplit("/p", 1)[1]) for p in old] + [-1]) + 1
    fresh = iter(range(top, top + len(allp)))
    poles = [dataclasses.replace(p, key=was.get(stands(p)) or f"{owner}/p{next(fresh)}",
                                 attrs=dict(p.attrs)) for p in allp]
    poles.sort(key=lambda p: natural_key(p.key))
    rep.poles = [p.key for p in poles]
    rep.dnp = sum(1 for p in poles if p.attrs.get("dnp"))       # the units' among them
    rep.pinned = len(old)                                        # and the units' kept ones
    rep.by_kind = {}
    for p in poles:
        rep.by_kind[p.name] = rep.by_kind.get(p.name, 0) + 1
    rep.existing = max(0, rep.existing - len(placed))
    rep.units = (laid, reused)
    return poles, rep


def power_state(lay, cat, owner=None, roots=()):
    """The design's own poles judged, as data (:func:`check_power`'s and ``power.check``'s):
    ``(nodes, loads, dark, groups)``. ``nodes``: the wire nodes, the built poles of ``lay`` that
    are not ``owner``'s ``p<k>`` (None: every pole) and then ``roots`` (``power.Root``);
    ``loads``: [(entity, box)] of the built electric entities; ``dark``: [(entity,
    reason)] of those outside every supply area, the reason naming the nearest pole;
    ``groups``: the wire networks, as lists of indices into ``nodes``. DNP rows are not built:
    neither judged nor counted."""
    node = lay.node
    nodes, loads = [], []
    for e in sorted(lay.entities.values(), key=lambda e: natural_key(e.key)):
        if (owner is not None and _is_own_pole(e, owner, cat)) or e.attrs.get("dnp"):
            continue
        if _kind(cat, e) == "electric-pole":
            nodes.append(_pole_node(cat, e, node))
        elif _needs_power(cat, e):
            try:
                loads.append((e, _box_of(fkp.cells_of(cat, e, node))))
            except fkp.Mismatch:
                raise                    # an entity of another node: the caller's to fix
            except (KeyError, ValueError):
                continue
    for r in roots:
        nodes.append(_root_node(cat, r))
    dark = []
    for e, rect in loads:
        if any(_overlap(rect, n.x2, n.y2, n.supply) for n in nodes):
            continue
        ex2, ey2 = _centre2(cat, e, node)
        near = min(nodes, key=lambda n: (n.x2 - ex2) ** 2 + (n.y2 - ey2) ** 2, default=None)
        where = "the design has no pole" if near is None else (
            f"the nearest is {near.key} at {_at(near)}, "
            f"{_num(round(math.hypot(near.x2 - ex2, near.y2 - ey2) / 2, 1))} tiles away")  # scan: a distance
        x, y = e.xy(node)
        dark.append((e, f"{e.name} at {x},{y} is in no pole's supply area ({where})"))
    return nodes, loads, dark, _groups(nodes)


def check_power(lay, cat, owner="power", roots=()):
    """``cover power --check`` (91, Rory 11-22: "the plan simply takes responsibility for
    planning power"): the design's own poles judged, no pole laid. ``(lines, checks)``: the
    built poles of ``lay`` that are not ``owner``'s (``Pole`` instances, a Literal's) and the
    world grid's ``roots``; a ``NO_POWER`` check for each built electric entity outside every
    supply area, with the nearest pole and how far it is, and a ``power-split`` check for each
    wire network past the first. DNP rows are not built: neither judged nor counted."""
    nodes, loads, dark, groups = power_state(lay, cat, owner, roots)
    checks = [Check("NO_POWER", e.key, f"{why}; --check lays no pole: pin one beside it")
              for e, why in dark]
    dark = len(dark)
    for g in groups[1:]:
        keys = [nodes[i].key for i in g]
        shown = ", ".join(keys[:_SHOW]) + (f" ... {len(keys) - _SHOW} more" if len(keys) > _SHOW
                                           else "")
        checks.append(Check("power-split", f"cover {owner}",
                            f"{shown} ({len(keys)} pole{'s' if len(keys) != 1 else ''}) are out "
                            "of wire reach of the first network; --check lays no pole"))
    n = len(groups)
    return [f"cover {owner} power --check: no pole laid; {len(nodes)} poles of the design, "
            f"{len(loads) - dark}/{len(loads)} built electric entities powered, "
            f"{n} wire network{'s' if n != 1 else ''}"], checks


def _why_not(ground, rect, s, pole, size, frame=None, sealed=False):
    """Why no pole powers an entity (``rect``: its box): what takes each spot that could.
    ``size``: the layout's frame as a box (``fkp.extent``) or None. ``frame``: the box the
    poles stand in when it is not the layout's (a sealed unit's, ``cover_power_units``; 43-
    hierarchy: a cell's cover has ``size`` None, and the beacon on fen's cell edge that no spot
    inside the cell could power crashed here, FRICTION 11-08). ``sealed``: the pass is one
    sealed unit's, whose poles stand only inside its frame (44-levels): the line says the rule."""
    spots = ground.spots_powering(rect, s)
    count, owners = {}, []
    for spot in spots:
        why = ground.why(spot)
        if why is None:                  # free, yet no pole: the greedy cover stopped short
            return f"a free spot at {spot[0]},{spot[1]} powers it, but no {pole} was placed"
        count[why] = count.get(why, 0) + 1
        if why == "entity":
            for t in ground.spot_cells(spot):
                if t in ground.taken:
                    owner = ground.taken[t].rsplit("/", 1)[0]
                    if owner not in owners:
                        owners.append(owner)
    parts = []
    if count.get("entity"):
        owners.sort(key=natural_key)
        more = f" ... {len(owners) - _SHOW} more" if len(owners) > _SHOW else ""
        parts.append(f"{count['entity']} on entities ({', '.join(owners[:_SHOW])}{more})")
    if count.get("keep_out"):
        parts.append(f"{count['keep_out']} keep-out")
    if count.get("pole"):
        parts.append(f"{count['pole']} under other poles")
    if count.get("frame"):
        if frame is not None:
            w, h = cells.box_size(frame)
            where = f"the {w}x{h} frame at {frame[0]},{frame[1]}"
        elif size is not None and tuple(size[:2]) != (0, 0):
            where = f"the frame {size[0]},{size[1]}..{size[2]},{size[3]}"
        elif size is not None:
            w, h = cells.box_size(size)
            where = f"the {w}x{h} frame"
        else:
            where = "the frame"
        parts.append(f"{count['frame']} outside {where}"
                     + ("; a sealed cell powers only its own frame: free a tile inside it for a "
                        "pole, or move the entity into the parent module" if sealed else ""))
    if count.get("domain"):
        parts.append(f"{count['domain']} would power another power domain's machines too")
    return f"all {len(spots)} spots a {pole} could power it from are taken: " + "; ".join(parts)


def apply_cover(lay, cat, pole="medium-electric-pole", owner="power", keep_out=(), pinned=(),
                only=None, deny=(), attrs=None, poles=None, more=(), roots=()):
    """A new Layout: ``lay`` without ``owner``'s previous poles, with the pinned ones that still
    fit, the new ones and the record ``cover <owner> power pole=<pole>`` (3.5: and
    ``poles=<a>,<b>`` when several kinds are allowed; ``pole`` stays the first, which circuits'
    gap poles read). ``lay`` is not changed. ``poles``: :func:`cover_power`'s, when the caller
    has them already."""
    more = tuple(dict.fromkeys(k for k in more if k != pole))
    if poles is None:
        poles, _rep = cover_power(lay, cat, pole, owner, keep_out, pinned, only, deny, attrs,
                                  more=more, roots=roots)
    out = lay.copy()
    out.entities = {k: e for k, e in out.entities.items() if not _is_own_pole(e, owner, cat)}
    old = out.covers.get(owner)
    params = dict(old.params) if old is not None else {}
    params["pole"] = pole
    if more:
        params["poles"] = ",".join((pole,) + more)
    else:
        params.pop("poles", None)
    out.covers[owner] = fkp.Cover(owner, "power", params)
    for e in poles:
        out.add(e)
    return out

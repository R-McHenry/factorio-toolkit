"""fkcore.route: the router chunk (CORE-V1.md §9): a factory's nets -> keyed route carriers.

Input: the flat netlist, the factory layout (its fragments placed, each role with an attach
point) and the catalog. For every net that has no carriers of its own yet, the router lays the
belts between the attach points: from each driver role's product belt (the route starts on the
tile its belt points into) to each consumer role's input belt (the route ends on the tile behind
its first belt, pointing into it). Output: carriers keyed ``~<net>/b<k>`` (belts), ``u<k>``
(undergrounds) and ``s<k>`` (splitters), ``net=<net>``, plus a report line per net. A net it
can't route is reported with the reason, never raised; nothing else is moved.

The search is ``fkcore.steiner`` (v4's tree router, copied): one net is a tree of belt steps,
underground jumps and splitters. Every driver must reach every consumer (CORE: a route is any
connected graph joining every driver to every consumer); a net is laid in one of three shapes:

- **forward** (one driver belt): the tree grows from it to all consumers, splitting where it
  branches.
- **reverse** (one consumer belt): the tree grows from the consumer to all drivers and is laid
  reversed, so the splitters become merges (``Tree.entities(reverse)``).
- **hub** (everything else: several drivers and several consumers, a machine driver into a
  machine, a machine driver into several consumers, several drivers into one machine): every
  driver merges into one trunk, which then splits to every consumer. The trunk is a hub of two
  tiles, H and F = H + f: a reversed tree from H to the drivers (laid as merges, H's belt pointing
  into F) and a forward tree from F to the consumers, grown on the ground the first one left.
  Merge-then-split is the shape that joins every driver to every consumer with the fewest
  splitters: each driver joins once and each consumer leaves once (k - 1 merges, m - 1
  splitters), where pairwise trees would need k * m paths and a crossbar of splitters; the trunk
  carries everything, which V1 does not rate (throughput is V2). The hub is searched: free tiles
  ranked by the belt distance (around obstacles, tunnels included) from every driver to H and
  from F to every consumer, 3 tiles apart, tried in order; the cheapest pair of trees of the
  first three that route wins. A hub within 2 tiles of an end, on a side with several ends,
  ranks last: a tree whose first branch ends at once has no straight belt left to cut its next
  splitter into. One machine driver into one machine: a single inserter, where one reaches.

A consumer that is a single machine (a chest, an assembler cell: its role has no attach tile) is
reached by direct insertion: a fast (or long-handed) inserter beside the belt picks into it
(``steiner.TapSink``), keyed ``~<net>/i<k>``. A single machine as a driver works the same way on a
reversed tree, so its inserter turns round to pick from the machine. A driver that puts its output
down itself (3.0: a drill, a recycler; ``Catalog.drop_tile``, the game's drop vector) is reached
by a belt over its drop tile, any heading and no inserter (``steiner.DropSink``,
``NetJob.drops``); the tile is its net's end, so the through-belt of a cell may pass it. A
recycler no belt reaches that way is emptied by an inserter. One whose drop tile lies in a
consumer of its net (a drill into a furnace or a chest) feeds it straight: nothing to lay
(``NetJob.direct``).

Two nets that share a belt (``lanes A | B``, 2.0) are one job, ``A|B``: each net from its drivers
to its side of a join, and one route of both lanes from the join to every consumer
(``fkcore.pairs``, which lays it through ``_route_one`` part by part; ``NetJob.parts``).

A **fluid net** (every item a fluid) is not a belt job: it goes to the fluid plug-in,
``fkcore.fluid_route.route(flat, lay, cat, nets, blocked, box, limit, budget) -> (added, how,
failed)``
(``{net: [Entity]}``, ``{net: report text}``, ``{net: reason}``), called after the belt nets
with the belts already laid. Its job carries the plug-in's ``reserved`` tiles (its machines'
connection tiles, an offshore pump's water), which are among its ends, so no belt takes them, and
the plug-in's ``why_not`` as its skip reason. Without the plug-in a fluid net is reported, not
routed.

Per net the ground is: every entity tile, every placed instance's whole frame (the empty tiles
inside a row are kept for poles), every other net's start and end tiles, every tile another
net's belt points into (any belt tier; an underground of unknown type counts as an exit), every
tile another net's inserter picks from or drops onto and every tile a drill drops onto,
``blocked`` (terrain: water, cliffs) and everything outside ``bounds``. A Bus's frame is not
ground of its own: its belts and splitters are entities, and the empty tiles of its two outer
rows (where its ports meet it) let a route cross it by an underground, as one crosses a main
bus (four belts and those two rows: a yellow tunnel spans the belts).

**The underground guard.** The game pairs an underground entrance with the nearest end of the same
name facing the same way within its reach (``fkcore.connect`` has the same rule). So no new
tunnel may hide another same-axis underground end, and no new end may sit in another tunnel:
``_ug_spans`` gives the search, per axis, every underground end of the layout (any tier; paired,
alone, or of unknown type as a Literal imported from an entity list has them) and the hidden
tiles of every tunnel, paired as the game pairs them; ``steiner`` refuses a jump whose span
touches one, and its own tree's spans likewise. A net that only the guard stops is refused with
the tiles it protects. Laid reversed, a merge splitter's spare output may not point at a belt
(``Grid.keep_clear``) and a tapped belt never starts a tunnel (``Grid.drop_taps``: reversed it is
an exit, which takes no drop); a tapped belt's last tile never points into another net's belt.

Nets are routed one at a time, each seeing the ones before it; a net that fails moves to the
front and the pass is retried, and the pass that routes the most nets is kept. ``fkcore.connect``
is the judge: a routed layout is done when every net is connected with no SPILL. The router runs it
on its own result: a net whose route leaks or does not connect is re-routed around the tiles at
fault (twice at most), else refused with the judge's line.

**A rebuild patches what stands** (2.0, Rory 2026-10-21: "Pin what stands and make patch changes
rather than regenerating the base"). ``route --only stale`` hands the router, as ``patch``, the
committed route of every net none of whose ends moved. The judge reads it against the netlist as
it is now, not by the net's name: a route that joins every driver to every consumer, leaks
nowhere and has no carrier that serves no end stands as it is. Any other keeps what still serves,
loses a dropped end's branch, and gets one branch per new end from the router's own search: a new
consumer off where every standing driver reaches it (a dead-end belt extended, a splitter in
place of a straight belt, an inserter off a belt), a new driver into where it reaches every
consumer (side-loaded onto a belt, into the back of a belt nothing feeds, an inserter onto one).
A lane pair is patched by its two nets, each new driver on its own lane (2.0.2). A patch that
can't be laid or that the judge refuses is routed again as a whole, with the reason.

**Promotion** (2.0.78): a net that finds no route is tried once more with other nets' straight
route belts as ground it may cross (``_promotable``); each tile its route takes turns that net's
belts behind, on and ahead of it into an underground pair (``_promote``), pinned or not, when no
inserter, drill or side-load touches them. ``promoted`` lines name each one.
Pure, stdlib only, deterministic.
"""
from __future__ import annotations

import hashlib
import heapq
import itertools
import math
import os
import re
import time
from fnmatch import fnmatchcase
from dataclasses import dataclass, field, replace as _replace

from . import arms as armsmod
from . import catalog as catalogmod
from . import compiled as compiledmod
from . import connect as connectmod
from . import facts as factsmod
from . import fkp as fkpmod
from . import hull as hullmod
from . import steiner as steinermod
from .expand import attach_points, claim_shape_of, frame_of, frame_shape_of, port_edges, record_misfit
from .steiner import DropSink, FixedSink, Grid, TapSink, Tree, grow
from .ladder import RouteCtx
from . import handopts as handoptsmod
from .steiner import _astar as _search      # one A* from many start states: grow()'s own step
from .steiner import _UNSUPPORTED

__all__ = ["NetJob", "Routed", "jobs", "route_layout", "fluid_nets"]

_H = {0: 0, 4: 1, 8: 2, 12: 3}
_DX = (0, 1, 0, -1)
_DY = (-1, 0, 1, 0)
_BELT_KINDS = frozenset({"transport-belt", "underground-belt", "splitter"})
#: each inserter's reach (4.0.10: the game's, ``facts.json`` ``reach``; the hand-written table
#: before it had no bulk or stack inserter, so ``--hand bulk-inserter`` was refused)
_REACH = {"fast-inserter": 1, "inserter": 1, "burner-inserter": 1, "long-handed-inserter": 2,
          **factsmod.inserter_reach()}
_HUBS = 8          # hub candidates tried at most
_HUB_WINS = 3      # stop after this many hubs that route
_NEAR = 12         # tiles around a net's own ends it is searched in first (2.0.45)
_REPAIRS = 2       # judge-and-reroute rounds before a leaking net is refused
#: 3.0 (Rory, 2026-11-01: "routing multiple nets when we can, budgeting like 3 seconds by default
#: before starting to fall back to 1 at a time"): a net that fails is laid again together with the
#: nets laid this run in its way (at most GROUP_MAX, their carriers within GROUP_MARGIN tiles of the
#: way it finds with them lifted), in new orders for up to GROUP_BUDGET s; then it is left to
#: itself. The build script sets both (``route --group-budget S --group-max N``)
GROUP_BUDGET = 3.0
GROUP_MAX = 8
GROUP_MARGIN = 1
#: 3.0: a net that failed is not searched again while its ends and the ground it was searched on
#: stand as they did (``route --again NET`` tries it); the 20261030-2352 world's six nets that
#: never route cost 5-10 s each in every build. Bump it when the router can find more.
MEMO_VERSION = 1
#: 2.1 ``route --m2m``: many-to-many nets above one lane go to ``fkcore.m2m`` (``route_layout``);
#: True on both lanes (2.1.21), "left" on the left lane only (version 1): ``RouteCtx.m2m``
#: 4.0.17 ``route --cost belt=2,ug=8,split=5``: the prices the search weighs a route by, laid over
#: ``steiner.COSTS`` (and the lane search's copy) for one ``route_layout``. belt is a belt tile's
#: price, turn a turn's on top, ug an underground pair's (whatever its span), split a splitter's.
#: A jump of j tiles costs ug where belts cost j * belt, j at most max_ug (5, yellow). The search
#: offers a jump only over a blocked tile, unless a pair can beat its belts (ug < max_ug * belt;
#: at the defaults 6 against 5, never): then ``ug_open`` lets it tunnel over open ground too,
#: a yellow pair two placements over up to six tiles (Rory 11-16: undergrounds cut the robots'
#: work).
#: 4.1 (Rory 11-23: "a cost weight on any item"): ``tap`` an inserter between a belt and a
#: machine, ``long_tap`` a long-handed one, ``carry`` an inserter that carries the net on from one
#: hold tile to the next (a branch off a belt in a splitter's place, a hop between two belts or
#: two chests; naming it turns the move on), ``chest`` a hold tile laid as a chest. An item's
#: name prices every key it is laid under (``PRICE_ITEMS``); ``belts=N`` every belt item at N
#: times its default.
PRICE_KEYS = ("belt", "turn", "ug", "split", "tap", "long_tap", "carry", "chest")
PRICE_ITEMS = {"transport-belt": ("belt",), "underground-belt": ("ug",), "splitter": ("split",),
               "inserter": ("tap", "carry"), "fast-inserter": ("tap", "carry"),
               "long-handed-inserter": ("long_tap",), "wooden-chest": ("chest",),
               "iron-chest": ("chest",)}
_DEFAULT_COSTS = dict(steinermod.COSTS)
#: 2.1.19 (the live run, ~4525k: a real paste routed 15+ min with nothing said): a callable the
#: route loop tells how far it is, at most every PROGRESS_EVERY seconds; None says nothing
PROGRESS = None
PROGRESS_EVERY = 30.0
_progress_at = [0.0, 0.0]                  # [the last line, the route's start] (monotonic)
#: 2.1.26: [the net routing now, when it began]. The line used to name only the net starting, so
#: the 20261030-2352 run's 300 s on coal read as "net 2 of 43 (larea/b)", the net after it
_progress_net = [None, 0.0]


def _progress(attempt, k, order, net, promo=False, which=None):
    if PROGRESS is None:
        return
    import time
    now = time.monotonic()
    # 2.1.28: the promoting pass is attempt retries + 1, which read as "pass 280". 2.1.29: the
    # fluid nets say so (``which``); they were silent, minutes on end
    if which is None:
        which = "the promoting pass" if promo else f"pass {attempt + 1}"
    last, since = _progress_net
    _progress_net[0], _progress_net[1] = net, now
    if last is not None and now - since >= PROGRESS_EVERY:
        _progress_at[0] = now
        PROGRESS(f"route: {now - _progress_at[1]:.0f}s in, {which}: {last} took "
                 f"{now - since:.0f} s; next net {k + 1} of {len(order)} ({net})")
        return
    if now - _progress_at[0] < PROGRESS_EVERY:
        return
    _progress_at[0] = now
    PROGRESS(f"route: {now - _progress_at[1]:.0f}s in, {which}, net {k + 1} of "
             f"{len(order)} ({net})")


#: ``NetJob.straight`` of a net the source declares straight (5.0, D4: `net NAME straight:`):
#: truthy as a stack cell's is, and the lane job is its only search (no bent route after it)
STRAIGHT_NET = "net"


@dataclass
class NetJob:
    net: str
    starts: list = field(default_factory=list)     # [(tile, heading)] the tile a driver belt feeds
    goals: list = field(default_factory=list)      # [(tile, heading)] the tile behind a consumer
    taps: list = field(default_factory=list)       # [(machine key, tile rect)] direct insertion
    sources: list = field(default_factory=list)    # [(machine key, tile rect)] a machine driver
    owners: list = field(default_factory=list)     # "<inst>.<role>" per start/goal, for the report
    skip: str | None = None
    fluid: bool = False                            # a fluid net: the fluid plug-in routes it
    reserved: list = field(default_factory=list)   # tiles a fluid net's connections need
    anchors: dict = field(default_factory=dict)    # "<inst>.<role>" -> what the route is laid to
    parts: tuple = ()                              # two nets on one belt: (A, B, both) jobs
    straight: bool = False                         # a stack cell's net: a straight run first
    wide: bool = False                             # 2.0.54: one net on both lanes (its parts)
    pin: str | None = None                         # 2.0.54: the lane it ends on (L or R)
    drv: list = field(default_factory=list)        # [(start or source, instance path)]
    rates: dict = field(default_factory=dict)      # 4.0: {source key | start tile: items/s} a wide net's drivers put on
    alone: dict = field(default_factory=dict)      # 4.0.5: a pair's {(goal tile, heading): "l" | "r"}: an end that takes one net's item alone
    m2m: dict | None = None                        # 2.1 route --m2m: fkcore.m2m.spec_of
    drops: dict = field(default_factory=dict)      # 3.0: {source key: tile} a drill drops onto
    direct: list = field(default_factory=list)     # 3.0: [(driver, consumer)] dropped straight in
    # PLAN-LANES phase 2: {tile: (need, feeds)}, a tile other carriers feed (a pair's join):
    # need {lane: labels} what its carrier must hold, feeds [(heading 0-3, {lane: labels})] what
    # comes in; lanephys says which carriers the search may put there (was 2.1.31's no_bend)
    lanes: dict = field(default_factory=dict)
    # 53-lanetrace: the items the netlist gives the net (its lane's goal: a lane of it holds
    # these and nothing else); not part of the signature
    items: tuple = ()
    feeds: dict = field(default_factory=dict)   # 53-lanetrace: {tile: {"L", "R": items}} a
    #                                          sealed unit's out-port puts on the belt there
    # Rory 11-11: {(driver, consumer): net} the pairs another net's hand (laid this run, or
    # standing) already joins (``_ridden``): the net rides on it instead of laying its own; not
    # part of the signature
    shared: dict = field(default_factory=dict)
    # 5.0 step 2.3c: {machine key: [(net, side)]} the other belt nets on this net's machines
    # with nothing laid yet (``_later_on``): their hands' tiles are left free; not part of the
    # signature
    later: dict = field(default_factory=dict)

    def ends(self):
        return [t for t, _h in self.starts] + [t for t, _h in self.goals] + list(self.reserved) \
            + sorted(set(self.drops.values()))

    def signature(self):
        """Everything a route of this net is laid to: per role, its start or goal tiles with their
        headings and the tiles of the machines it inserts into or picks from; and the reserved
        tiles. A committed fluid route is kept (``route --only stale``) only while this is the
        same: a chest moved one tile changes no belt end, only its machine's tiles (1.2, the 0534
        run). A belt route is kept or patched while no end moved (``moved_ends``)."""
        return (tuple(sorted((o, tuple(sorted(a))) for o, a in self.anchors.items())),
                tuple(sorted(self.reserved)))

    def moved(self, other):
        """The roles whose anchors differ between this job and ``other`` (the same net, another
        layout), sorted."""
        roles = set(self.anchors) | set(other.anchors)
        return sorted(r for r in roles if sorted(self.anchors.get(r, ())) !=
                      sorted(other.anchors.get(r, ())))

    def moved_ends(self, old):
        """The roles with an end that no longer stands where it stood in ``old`` (the same net on
        the committed layout), sorted: a belt end on another tile or heading, a machine of the
        role on other tiles. A role or a machine only one of the two has is an end added or
        dropped, not moved: the committed route is patched for it (2.0, Rory 2026-10-21: "Pin
        what stands and make patch changes rather than regenerating the base")."""
        out = []
        for role in sorted(set(self.anchors) & set(old.anchors)):
            now, was = self.anchors[role], old.anchors[role]
            rects = {a[1]: a[2] for a in now if len(a) == 3}
            if any(a not in now if len(a) == 2 else rects.get(a[1], a[2]) != a[2] for a in was):
                out.append(role)
        return out

    def drivers(self):
        return len(self.starts) + len(self.sources)

    def consumers(self):
        return len(self.goals) + len(self.taps)

    @property
    def mode(self):
        """forward (one driver belt) | reverse (one consumer belt) | hub (the rest)."""
        if len(self.starts) == 1 and not self.sources:
            return "forward"
        if len(self.goals) == 1 and not self.taps:
            return "reverse"
        return "hub"


@dataclass
class Routed:
    layout: object                 # the factory Layout with the route carriers added
    lines: list                    # one report line per net
    routed: list                   # net names routed this run
    failed: dict                   # net -> reason
    kept: list                     # nets whose carriers stand as they were (pinned)
    passes: int = 1
    patched: dict = field(default_factory=dict)    # net -> what its patch laid and kept
    again: dict = field(default_factory=dict)      # net -> why its committed route was not kept
    maxflow: dict = field(default_factory=dict)    # 2.1 --m2m: net -> why its max-flow is short
    memo: dict = field(default_factory=dict)       # 3.0: net -> {key, why} of a net that failed
    #: 3.1, the compile store: sealed unit -> {module, key, nets (its own, in order), from
    #: ("routed", "twin <unit>", "store", or None: not keyed), stored (1 when this run wrote it),
    #: refused (names the force can't build in the stored entry, which was not taken)}
    compiled: dict = field(default_factory=dict)
    #: 3.1.5: the nets of ``routed`` that lay nothing (two ports that meet on one edge, a drill
    #: dropping straight into its consumer): counted apart from the nets searched, so a build's
    #: summary says what it searched (a stack base's 584 pass-through nets read as "584 routed")
    passthrough: list = field(default_factory=list)
    #: PLAN-ORGANIC R2: the negotiation's history per unit (FK_NEGOTIATE=1 only), unit path ('' the
    #: top level) -> {module, key, frame [w, h], rounds, pres, tiles [[x, y, hist], ...] relative to
    #: the unit's unturned frame}; ``fk layout --from`` seeds its price field from it
    pressure: dict = field(default_factory=dict)
    #: PLAN-ORGANIC D5: what each level searched this build, unit path ('' the top level) ->
    #: {nets: [the nets laid this run at that level], took: seconds}; a unit laid from the store
    #: or as a twin searched nothing and is not here. fkcore.flow's `level` lines read it
    levels: dict = field(default_factory=dict)
    #: 5.0: the inserter sizing this build routed with, {"taps": ctx.taps, "need": ctx.need,
    #: "hand": ctx.hand_rate} (the build's ``RouteCtx`` is gone on return: read it here)
    sizing: dict = field(default_factory=dict)


#: PLAN-ORGANIC D5: the seconds one level (the top, or one sealed unit) may search before the
#: build's `level` line calls it `flat`; elaborate.LEVEL_NETS is the count on paper
LEVEL_SECONDS = 60.0


class _Bounded(Grid):
    """A Grid that is also blocked outside a box, so no search wanders off the factory.
    ``belts`` (the tiles belts stand on) makes it the ground of a tree laid reversed: no merge's
    spare output may point at one, and taps drop onto their belt. ``ctx``: the route's settings;
    the grid takes its soft ground (``RouteCtx.softened``: a negotiated round)."""

    def __init__(self, blocked, box, spans=None, belts=None, *, ctx):
        super().__init__(blocked, (), spans, soft=ctx.soft, ug_open=bool(ctx.costs.get("ug_open")))
        self.box = box
        if belts is not None:
            self.keep_clear = set(belts)
            self.drop_taps = True

    def blocked(self, t):
        x0, y0, x1, y1 = self.box
        return not (x0 <= t[0] < x1 and y0 <= t[1] < y1) or t in self.occ

    blocked.native_bounded = True     # steiner's native kernel knows this rule (box, then occ)


def fluid_nets(flat, cat) -> set:
    """The nets whose items are all fluids (pipes, not belts)."""
    return {name for name, net in flat.nets.items()
            if net.items and all(cat.is_fluid(i) for i in net.items)}


def _fluid_plugin():
    try:
        from . import fluid_route
    except ImportError:
        return None
    return fluid_route


def jobs(flat, lay, cat, *, ctx=None) -> dict:
    """{net: NetJob} from every placed instance's attach points (a fluid net: flagged only).
    ``ctx``: the route's settings (``route_ctx``); none: the defaults (a caller outside a
    build)."""
    ctx = ctx if ctx is not None else RouteCtx()
    out = {}
    fluids = fluid_nets(flat, cat)
    plugin = _fluid_plugin() if fluids else None
    for name in sorted(fluids):
        if plugin is None:
            out[name] = NetJob(name, fluid=True, skip="a fluid net: pipes are routed by the fluid "
                                                       "plug-in, not built yet")
        else:
            out[name] = NetJob(name, fluid=True, skip=plugin.why_not(flat, lay, cat, name),
                               reserved=plugin.reserved(flat, lay, cat, name))
    for path, rec in sorted(lay.insts.items()):
        if rec.kind == "Literal" or path not in flat.insts \
                or getattr(flat.insts[path], "kind", None) == "Literal":
            continue                    # a Literal's ends are _literal_ends' (by either's kind)
        for role, side, net, (x, y, d) in attach_points(flat, lay, path, cat):
            if net is None or net in fluids:
                continue
            job = out.setdefault(net, NetJob(net))
            mine = job.anchors.setdefault(f"{path}.{role}", [])
            if d is None:
                for key in flat.insts[path].machines:
                    if key not in lay.entities:          # an older layout, before the machine
                        continue
                    ts = fkpmod.tiles_of(cat, lay.entities[key])
                    rect = (min(t[0] for t in ts), min(t[1] for t in ts),
                            max(t[0] for t in ts) + 1, max(t[1] for t in ts) + 1)
                    (job.sources if side == "out" else job.taps).append((key, rect))
                    if side == "out":
                        job.drv.append(((key, rect), path))
                    mine.append((side, key, rect))
                job.owners.append(f"{path}.{role}")
                continue
            h = _H[int(d)]
            tile = (math.floor(x), math.floor(y))
            if side == "out":
                job.starts.append(((tile[0] + _DX[h], tile[1] + _DY[h]), h))
                job.drv.append((job.starts[-1], path))
                mine.append((side, job.starts[-1]))
            else:
                job.goals.append(((tile[0] - _DX[h], tile[1] - _DY[h]), h))
                mine.append((side, job.goals[-1]))
            job.owners.append(f"{path}.{role}")
    _literal_ends(flat, lay, cat, out, fluids)
    _drill_drops(lay, cat, out)
    for net, job in out.items():
        if net in flat.nets:
            job.items = tuple(flat.nets[net].items)
    if getattr(flat, "pairs", None):
        from . import pairs
        pairs.merge(flat, out)
    if ctx.m2m:
        _mark_m2m(flat, cat, out, ctx=ctx)
    _widen(flat, cat, out)
    for net, job in out.items():
        if job.skip is not None or job.fluid or _abuts(job):
            continue
        if not job.drivers():
            job.skip = "no driver role is placed"
        elif not job.consumers():
            job.skip = "no consumer role is placed"
    return out


def _drop_tile(cat, e):
    """The tile an entity puts its output down on itself (``Catalog.drop_tile``: a drill, a
    recycler), or None (none, a pumpjack, or an undirected one)."""
    if not cat.has_entity(e.name) or _heading(e) is None:
        return None
    return cat.drop_tile(e.name, e.x, e.y, _heading(e) * 4)


class _Drop(tuple):
    """A drop tile; ``hand``: an inserter may take the output instead (a recycler)."""
    hand = False


def _drill_drops(lay, cat, out):
    """3.0: every machine driver with a drop tile (a drill, a recycler) puts its output down
    there, no inserter. One whose drop tile lies in a consumer of its net feeds that consumer
    straight (a drill into a furnace or a chest): nothing to lay between them. A recycler whose
    drop tile something else stands on is emptied by an inserter."""
    taken = None
    for job in out.values():
        for key, _rect in job.sources:
            e = lay.entities.get(key)
            t = None if e is None else _drop_tile(cat, e)
            if t is None:
                continue
            into = [k for k, (x0, y0, x1, y1) in job.taps if x0 <= t[0] < x1 and y0 <= t[1] < y1]
            hand = cat.kind(e.name) != "mining-drill"   # an inserter may empty a recycler
            if into:
                job.direct.append((key, into[0]))
                continue
            if hand:
                if taken is None:
                    taken = {u for x in lay.entities.values() for u in fkpmod.tiles_of(cat, x)}
                if t in taken:
                    continue
            job.drops[key] = _Drop(t)
            job.drops[key].hand = hand
        if not job.direct:
            continue
        gone = {d for d, _c in job.direct}
        job.sources = [s for s in job.sources if s[0] not in gone]
        job.drv = [d for d in job.drv if d[0][0] not in gone]
        if not job.sources and not job.starts:
            fed = {c for _d, c in job.direct}
            job.taps = [t for t in job.taps if t[0] not in fed]


def _literal_ends(flat, lay, cat, out, fluids):
    """2.1 (PLAN-2.1 H): a Literal's named machine on a net is an end the router reaches from
    outside the Literal's entities, as it reaches a single machine: an inserter beside it, on a
    free tile. Only named machines: the rest of a Literal is laid by hand, its own carriers."""
    for path, names in sorted(getattr(flat, "literal_names", {}).items()):
        if path not in lay.insts:
            continue
        for name, key in sorted(names.items()):
            if key not in lay.entities:
                continue
            m = flat.machines.get(key)
            if m is not None and m.extra.get("belt_end"):
                _belt_end(flat, lay, out, fluids, path, name, key)
                continue
            if m is not None and m.extra.get("pipe_end"):
                continue                         # a fluid port: the fluid plug-in's end
            ts = fkpmod.tiles_of(cat, lay.entities[key])
            rect = (min(t[0] for t in ts), min(t[1] for t in ts),
                    max(t[0] for t in ts) + 1, max(t[1] for t in ts) + 1)
            for side, hold in (("out", flat._out_hold), ("in", flat._in_hold)):
                for net in sorted({n for (k, _i), ns in hold.items() if k == key for n in ns}):
                    if net in fluids or net not in flat.nets:
                        continue
                    job = out.setdefault(net, NetJob(net))
                    owner = f"{path}.{name}"
                    mine = job.anchors.setdefault(owner, [])
                    (job.sources if side == "out" else job.taps).append((key, rect))
                    if side == "out":
                        job.drv.append(((key, rect), path))
                    mine.append((side, key, rect))
                    if owner not in job.owners:
                        job.owners.append(owner)


def _belt_end(flat, lay, out, fluids, path, name, key):
    """2.1.19: a Literal's named belt on a net, as a port's edge is: a net into it ends on the tile
    behind it flowing its way, a net out of it starts on the tile in front."""
    e = lay.entities[key]
    h = _heading(e)
    tile = (math.floor(float(e.x)), math.floor(float(e.y)))
    edge = port_side(flat, lay, key)
    ug = flat.machines[key].extra.get("ug") if key in flat.machines else None
    for side, hold in (("out", flat._out_hold), ("in", flat._in_hold)):
        if ug is not None and edge is None and (ug == "in") == (side == "out"):
            continue      # 3.0: an underground's entry only takes, its exit only gives
        for net in sorted({n for (k, _i), ns in hold.items() if k == key for n in ns}):
            if net in fluids or net not in flat.nets:
                continue
            job = out.setdefault(net, NetJob(net))
            owner = f"{path}.{name}"
            mine = job.anchors.setdefault(owner, [])
            if edge is not None:
                # 3.0, a Literal port: the net meets the carrier across its frame edge
                t = (tile[0] + _DX[edge], tile[1] + _DY[edge])
                if side == "out":
                    job.starts.append((t, edge))
                    job.drv.append((job.starts[-1], path))
                    mine.append((side, job.starts[-1]))
                else:
                    job.goals.append((t, (edge + 2) % 4))
                    mine.append((side, job.goals[-1]))
            elif side == "out":
                job.starts.append(((tile[0] + _DX[h], tile[1] + _DY[h]), h))
                job.drv.append((job.starts[-1], path))
                mine.append((side, job.starts[-1]))
            else:
                job.goals.append(((tile[0] - _DX[h], tile[1] - _DY[h]), h))
                mine.append((side, job.goals[-1]))
            if owner not in job.owners:
                job.owners.append(owner)


def port_side(flat, lay, key):
    """3.0: the heading (N E S W = 0..3) out of a Literal port's frame edge, turned with the
    Literal, or None when ``key`` is no Literal port."""
    m = flat.machines.get(key)
    side = m.extra.get("lit_port") if m is not None else None
    if side is None:
        return None
    from .literal import SIDES
    rec = lay.insts.get(key.rsplit("/", 1)[0])
    return (SIDES[side] + (int(rec.rot) if rec is not None else 0)) % 4


# -- the ground -----------------------------------------------------------------------------------
def _heading(e):
    """N E S W = 0..3 of a directed entity (no direction counts as north, as in connect)."""
    return _H.get(int(e.dir or 0) % 16)


def _is_belt(cat, e):
    return cat.has_entity(e.name) and cat.kind(e.name) in _BELT_KINDS


def _belt_fronts(cat, ents):
    """{tile: net} for every tile a belt, an underground exit or a splitter points into (any
    tier; an underground of unknown type counts as an exit)."""
    out = {}
    for e in ents:
        if not _is_belt(cat, e) or e.attrs.get("ug") == "in":
            continue
        h = _heading(e)
        if h is None:
            continue
        for tx, ty in fkpmod.tiles_of(cat, e):
            out.setdefault((tx + _DX[h], ty + _DY[h]), e.net)
    return out


def _hand_tiles(cat, ents):
    """{tile: net} for every tile an inserter picks from or drops onto, and every tile a drill
    drops onto (net None): another net's belt there would be picked from or fed."""
    out = {}
    for e in ents:
        if not cat.has_entity(e.name):
            continue
        kind = cat.kind(e.name)
        if kind == "inserter":
            (tile,) = fkpmod.tiles_of(cat, e)
            got = armsmod.tiles(e.name, e.dir, e.attrs, tile)
            for t in got or ():
                out.setdefault(t, e.net)
        else:
            t = _drop_tile(cat, e)
            if t is not None:          # its own net may still lay on it: it is that net's end
                out.setdefault(t, None)
    return out


def _ug_spans(cat, ents):
    """Per axis, the tiles no new same-axis tunnel may cover (the game would pair it wrong):
    every underground end (any tier, paired or alone; ``ug`` known or not) and the hidden tiles of
    every tunnel. A tunnel is paired as the game pairs it (2.0.77, ``connect._pair_undergrounds``):
    each end looks along its tunnel side (ahead of an entrance, behind an exit), up to its tier's
    reach; the first end of the same name on that axis decides, and one whose tunnel faces back
    links with it: an entrance and its exit, or two entrances pointing at each other (two exits
    back to back), which the game links by turning one round. An end of unknown type counts as
    either."""
    spans = {0: set(), 1: set()}
    ugs = {}
    for e in ents:
        if not cat.has_entity(e.name) or cat.kind(e.name) != "underground-belt":
            continue
        h = _heading(e)
        if h is None:
            continue
        t = (math.floor(e.x), math.floor(e.y))
        ugs[t] = (e, h)
        spans[h % 2].add(t)

    def sides(e, h):
        """The headings its tunnel may run: ahead of an entrance, behind an exit, either."""
        ug = e.attrs.get("ug")
        return {h} if ug == "in" else {(h + 2) % 4} if ug == "out" else {h, (h + 2) % 4}

    for (x, y), (e, h) in ugs.items():
        reach = int(cat.entity(e.name).get("max_distance") or 5)
        for t in sides(e, h):
            for k in range(1, reach + 1):
                o = ugs.get((x + _DX[t] * k, y + _DY[t] * k))
                if o is None or o[0].name != e.name or o[1] % 2 != h % 2:
                    continue                              # passed through
                if (t + 2) % 4 in sides(*o):
                    spans[h % 2] |= {(x + _DX[t] * j, y + _DY[t] * j) for j in range(k + 1)}
                break
    return spans


def _ent_ground(cat, e):
    """(tiles, front tiles, hand tiles, hand owner is the net) of one entity: what it stands on,
    what its belt points into (``_belt_fronts``), what its hand picks from or drops onto
    (``_hand_tiles``; a drill's drop has no net). Remembered on the catalog per entity value."""
    memo = cat.__dict__.setdefault("_route_ground_memo", {})
    key = (e.name, e.x, e.y, e.dir, e.attrs.get("ug"))
    got = memo.get(key)
    if got is None:
        got = memo[key] = (tuple(fkpmod.tiles_of(cat, e)), tuple(_belt_fronts(cat, [e])),
                           tuple(_hand_tiles(cat, [e])), cat.has_entity(e.name)
                           and cat.kind(e.name) == "inserter")
    return got


def _ground(cat, ents, frames, js, net, terrain=(), box=None):
    """``box`` (2.1.33): only the other nets' ends inside it count (a search never leaves it),
    from an index of every net's ends built once for ``js``."""
    blocked = set(frames) | set(terrain)
    fronts, hands = {}, {}
    for e in ents:         # as _belt_fronts and _hand_tiles: the first entity on a tile owns it
        ts, fs, hs, ins = _ent_ground(cat, e)
        blocked.update(ts)
        for t in fs:
            fronts.setdefault(t, e.net)
        for t in hs:
            hands.setdefault(t, e.net if ins else None)
    for tile, owner in fronts.items():
        if owner != net:
            blocked.add(tile)
    for tile, owner in hands.items():
        if owner != net:
            blocked.add(tile)
    if box is None:
        for other, job in js.items():
            if other != net:
                blocked |= set(job.ends())
    else:
        index, over, gone = _ends_index(js)
        x0, y0, x1, y1 = box
        if (x1 - x0) * (y1 - y0) < len(index):
            got = ((x, y) for x in range(x0, x1) for y in range(y0, y1) if (x, y) in index)
        else:
            got = (t for t in index if x0 <= t[0] < x1 and y0 <= t[1] < y1)
        skip = {net} | set(over) | set(gone)  # an overridden net's ends are its new job's, below
        for t in got:
            if index[t] - skip:
                blocked.add(t)
        for other, job in over.items():
            if other != net:
                for t in job.ends():
                    t = tuple(t)
                    if x0 <= t[0] < x1 and y0 <= t[1] < y1:
                        blocked.add(t)
    return blocked - set(js[net].ends())


_ENDS = [None, None]


def _ends_index(js):
    """({tile: the nets that end there}, {net: job}) for ``js``: the index of the jobs dict first
    seen, built once (2.1.33), and the jobs of ``js`` that differ from it. 46-pairbox: the pair
    router routes a trunk and each part with a copy of the dict and one or two jobs swapped in
    (``pairs._laid_lanes``, ``_side_part``), and every copy rebuilt the index over every net of
    the layout: a part route in a 6500-net flower cost ten times what it cost alone, and the group
    pass that lays a tight column's pairs in another order ran out of its budget. A copy with the
    same nets and a few other jobs reads the one index with those jobs laid over it."""
    base, index = _ENDS
    if base is js:
        return index, {}, ()
    if base is not None and abs(len(js) - len(base)) <= 6:
        over = {k: v for k, v in js.items() if base.get(k) is not v}    # changed or added
        if len(over) <= 6:
            gone = [k for k in base if k not in js]                      # dropped
            if len(over) + len(gone) <= 6:
                return index, over, gone
    index = {}
    for name, job in js.items():
        for t in job.ends():
            index.setdefault(tuple(t), set()).add(name)
    _ENDS[0], _ENDS[1] = js, index
    return index, {}, ()


#: 2.1.33 (lab FRICTION 35): how far past a net's search box an entity can still matter (its
#: tiles, a belt's front, a long hand's reach, an underground's far end: turbo reaches 11)
_CLIP = 16


def _inst_of(owner):
    """The instance an owner ("<inst>.<role>", "!" for a port seen from outside) or a machine key
    ("<inst>/c0") names."""
    owner = owner.rstrip("!")
    return owner.rsplit(".", 1)[0] if "." in owner else owner.rsplit("/", 1)[0]


def _feed_order(js, keys):
    """53-lanetrace: ``keys`` with every pair laid after the nets that feed what it draws from
    (a machine, or a sealed unit whose out-port it starts at), so the pair router's lane trace
    sees what really rides on its feeds; every other net keeps its place. A feed loop keeps the
    order it has."""
    def ins(job):
        return {_inst_of(o) for o, a in job.anchors.items() if any(x[0] == "in" for x in a)} \
            | {_inst_of(k) for k, _r in job.taps}

    def outs(job):
        return {_inst_of(o) for o, a in job.anchors.items() if any(x[0] == "out" for x in a)} \
            | {_inst_of(k) for k, _r in job.sources}
    jobs = {k: js[k] for k in keys if k in js}
    if not any(j.parts for j in jobs.values()):
        return list(keys)
    into = {}
    for k, j in jobs.items():
        for inst in ins(j):
            into.setdefault(inst, set()).add(k)

    def feeders(k):
        seen, todo = set(), [k]
        while todo:
            j = jobs.get(todo.pop())
            if j is None:
                continue
            for inst in outs(j):
                for f in into.get(inst, ()):
                    if f not in seen and f != k:
                        seen.add(f)
                        todo.append(f)
        return seen
    here = set(keys)
    need = {k: feeders(k) & here for k, j in jobs.items() if j.parts}

    def ready(w, wait):
        """``w`` may be laid now: every feeder of it is laid, or is a waiting pair that waits on
        ``w`` too (a loop)."""
        left = need.get(w, set()) - done
        return not left or left <= {x for x in wait if w in need.get(x, ())}
    out, done, wait = [], set(), []
    for k in keys:
        wait.append(k)
        moved = True
        while moved:
            moved = False
            for w in list(wait):
                if ready(w, wait):
                    wait.remove(w)
                    out.append(w)
                    done.add(w)
                    moved = True
    return out + wait


def _clipped(ents, frames, box):
    """``ents`` and ``frames`` near ``box`` only: a search is blocked outside its box anyway.
    Every net built its ground from every entity and frame tile of the whole layout, so a
    megabase loop of 1300 nets routed 28+ minutes where each bay alone took 20-40 s."""
    x0, y0, x1, y1 = box
    a0, b0, a1, b1 = x0 - _CLIP, y0 - _CLIP, x1 + _CLIP, y1 + _CLIP
    near = [e for e in ents if a0 <= e.x < a1 and b0 <= e.y < b1]
    if len(near) == len(ents):
        near = ents
    if (a1 - a0) * (b1 - b0) < len(frames):
        fr = {(x, y) for x in range(a0, a1) for y in range(b0, b1) if (x, y) in frames}
    else:
        fr = {t for t in frames if a0 <= t[0] < a1 and b0 <= t[1] < b1}
    return near, fr


class _GroundParts:
    """``_ground`` for many nets of one layout: the parts every net shares, worked out once
    (2.1.32: ``_direct_claims`` worked them out again for every net, most of a megabase grid's
    route setup). ``of(net)`` == ``_ground(cat, ents, frames, js, net, terrain)``."""

    def __init__(self, cat, ents, frames, js, terrain=()):
        self.base = set(frames) | set(terrain)
        for e in ents:
            self.base |= fkpmod.tiles_of(cat, e)
        self.parts = []                         # (every tile, {owner: its tiles})
        for tiles in (_belt_fronts(cat, ents), _hand_tiles(cat, ents)):
            mine = {}
            for tile, owner in tiles.items():
                mine.setdefault(owner, set()).add(tile)
            self.parts.append((set(tiles), mine))
        self.ends = set()                       # every net's ends: its own are taken off after
        for job in js.values():
            self.ends |= set(job.ends())
        self.js = js

    def grid(self, net, box):
        """A ground for one net's direct inserters: ``blocked(t)`` as ``_Bounded(of(net), box)``
        has it, tile by tile, with no set of the whole frame built for the net."""
        parts, own = self, set(self.js[net].ends())
        x0, y0, x1, y1 = box

        class _View:
            def blocked(self, t):
                if not (x0 <= t[0] < x1 and y0 <= t[1] < y1):
                    return True
                if t in own:
                    return False
                if t in parts.base or t in parts.ends:
                    return True
                return any(t in every and t not in mine.get(net, ()) for every, mine in parts.parts)
        return _View()

    def of(self, net):
        blocked = self.base | self.ends
        for every, mine in self.parts:
            blocked |= every - mine.get(net, set())
        return blocked - set(self.js[net].ends())


# -- promotion: another net's belt becomes an underground pair (2.0.78) ----------------------------
#: Rory, 2026-10-31: "a mutation option for a belt that is blocking a path to be modified into an
#: underground. Even if its pinned ... as long as that does not affect inserter connectivity".
#: A net that finds no route is tried once more with every promotable tile of another net's
#: route as ground it may cross; each tile its route takes turns that net's three belts there
#: (behind, on, ahead) into an underground entrance and exit, the same items on the same lanes.
_PROMOTE_NEAR = 6        # no underground end of the run's axis this close along its line


def _promotable(cat, ents, js, net, frames, terrain):
    """{tile: (axis, (behind, on, ahead) entities, underground name)} for every tile of another
    net's route belt that may become the hidden middle of an underground pair: a straight run of
    five plain belts of one name, one owner and one heading (two behind, two ahead), the three in
    the middle touched by no inserter or drill and fed by nothing but the belt behind them, no
    underground end of the same axis within ``_PROMOTE_NEAR`` tiles along the line, and the tile
    in no frame, terrain or net end."""
    belts, into = {}, {}
    for e in ents:
        if not _is_belt(cat, e):
            continue
        h = _heading(e)
        if cat.kind(e.name) == "transport-belt":
            (t,) = fkpmod.tiles_of(cat, e)
            belts[t] = (e, h)
        if h is None or e.attrs.get("ug") == "in":
            continue
        for tx, ty in fkpmod.tiles_of(cat, e):
            f = (tx + _DX[h], ty + _DY[h])
            into[f] = into.get(f, 0) + 1
    hands = set(_hand_tiles(cat, ents))
    ugs = {}
    for e in ents:
        if cat.has_entity(e.name) and cat.kind(e.name) == "underground-belt" \
                and _heading(e) is not None:
            ugs.setdefault(_heading(e) % 2, set()).add((math.floor(e.x), math.floor(e.y)))
    ends = set()
    for other, job in js.items():
        ends |= set(job.ends())
    out = {}
    for t, (e, h) in belts.items():
        if h is None or not e.owner.startswith("~") or e.owner[1:] == net \
                or t in frames or t in terrain or t in ends:
            continue
        ug = e.name.replace("transport-belt", "underground-belt")
        if not cat.has_entity(ug):
            continue
        line = [(t[0] + _DX[h] * k, t[1] + _DY[h] * k) for k in (-2, -1, 0, 1, 2)]
        run = [belts.get(q) for q in line]
        if any(r is None or r[1] != h or r[0].name != e.name or r[0].owner != e.owner
               for r in run):
            continue
        if any(q in hands or into.get(q, 0) != 1 for q in line[1:4]):
            continue
        near = {(t[0] + _DX[h] * k, t[1] + _DY[h] * k)
                for k in range(-_PROMOTE_NEAR, _PROMOTE_NEAR + 1)}
        if near & ugs.get(h % 2, set()):
            continue
        out[t] = (h % 2, tuple(r[0] for r in run[1:4]), ug)
    return out


def _promote(cat, ents, got, promote):
    """The swaps ``got`` (a route laid with ``promote``'s tiles as ground) takes: [(removed
    keys, new entities, text)], one per tile its carriers stand on; None when two of them meet on
    one run (their pairs would overlap)."""
    mine = set()
    for e in got:
        mine |= fkpmod.tiles_of(cat, e)
    used = sorted(t for t in promote if t in mine)
    taken, swaps = set(), []
    keys = {e.key for e in ents}
    for t in used:
        _axis, (a, m, b), ug = promote[t]
        tiles = {(math.floor(x.x), math.floor(x.y)) for x in (a, m, b)}
        if tiles & taken:
            return None
        taken |= tiles
        pre = re.fullmatch(r"([lr]?)([a-z])(\d+)", a.key.rsplit("/", 1)[1])
        prefix = pre[1] if pre else ""
        new = [fkpmod.Entity(f"{a.owner}/{prefix}u", ug, a.x, a.y, a.dir, dict(a.attrs, ug="in")),
               fkpmod.Entity(f"{a.owner}/{prefix}u", ug, b.x, b.y, b.dir, dict(b.attrs, ug="out"))]
        new = _fresh_keys(new, a.owner[1:], {k for k in keys if k.startswith(a.owner + "/")},
                          prefix)
        keys |= {e.key for e in new}
        swaps.append(((a.key, m.key, b.key), new,
                      f"{a.owner[1:]} crossed at {t[0]},{t[1]} ({a.key}..{b.key}: an underground "
                      f"pair now)"))
    return swaps


def _route_promoted(cat, job, ents, frames, js, box, limit, terrain, avoid, allow, *, ctx):
    """``_route_one`` again with other nets' promotable belt tiles as ground. -> (carriers,
    report text, swaps) or None."""
    if job.parts or job.fluid:
        return None
    promote = _promotable(cat, ents, js, job.net, frames, terrain)
    promote = {t: p for t, p in promote.items() if t not in avoid}
    if not promote:
        return None
    spans = _ug_spans(cat, ents)
    spans = {0: set(spans[0]), 1: set(spans[1])}
    for t, (axis, run, _ug) in promote.items():
        spans[axis] |= {(math.floor(x.x), math.floor(x.y)) for x in run}
    free = set(promote)
    shown = [fkpmod.Entity(e.key, e.name, e.x, e.y, e.dir, e.attrs) for e in ents
             if not (fkpmod.tiles_of(cat, e) & free and _is_belt(cat, e))]
    got, how = _route_one(cat, job, shown, frames, js, box, limit, terrain, avoid, spans, allow,
                          promoted=free, ctx=ctx)
    if got is None:
        return None
    swaps = _promote(cat, ents, got, promote)
    if swaps is None:
        return None
    return got, "; ".join([how] + [s[2] for s in swaps]), swaps


def _swap_added(added, swaps):
    """The carriers of nets routed this pass with the promoted belts swapped for their pairs."""
    gone = {k for s in swaps for k in s[0]}
    for other in added:
        if any(e.key in gone for e in added[other]):
            added[other] = [e for e in added[other] if e.key not in gone] + \
                [e for s in swaps for e in s[1] if e.owner == f"~{other}"]


def _belt_tiles(cat, ents):
    """Every tile a belt, an underground or a splitter stands on (a merge must not feed one)."""
    out = set()
    for e in ents:
        if _is_belt(cat, e):
            out |= fkpmod.tiles_of(cat, e)
    return out


# -- trees ----------------------------------------------------------------------------------------
def _carriers(job, tree_ents, net):
    """The tree's plan entities as keyed .fkp entities, in the tree's own order."""
    count = {"b": 0, "u": 0, "s": 0, "i": 0, "c": 0}
    out = []
    for p in tree_ents:
        letter = {"transport-belt": "b", "underground-belt": "u", "splitter": "s"}.get(p["name"], "i")
        if p["name"].endswith("chest"):          # 4.1: a hold tile laid as a chest
            letter = "c"
        key = f"~{net}/{letter}{count[letter]}"
        count[letter] += 1
        attrs = {"net": net}
        if p.get("belt_to_ground_type"):
            attrs["ug"] = "in" if p["belt_to_ground_type"] == "input" else "out"
        if p.get("config"):                        # 2.1.24: an m2m split's output priority
            attrs["config"] = p["config"]
        for k in ("pick", "drop"):                 # 3.0: an inserter's own vectors
            if p.get(k):
                attrs[k] = p[k]
        x, y = p["x"], p["y"]
        out.append(fkpmod.Entity(key, p["name"], _clean(x), _clean(y), int(p["direction"]), attrs))
    return out


def _clean(v):
    return int(v) if float(v).is_integer() else v


#: 3.0 (Rory, 11-01: "a net needs two or 3 inserters on the same machine, a common case in seablock
#: earlygame"): {(net, machine): k} for a machine one hand can't keep up with, the best hand the
#: force can build at what the design asks of it (``_tap_counts``); ``_grow`` asks the tree for k
#: inserters there, and one where k don't fit (``RouteCtx.taps``)
#: 3.9.6 (Rory 11-14, bulk and more than 3 a link): a 9.6/s link is four fast hands; where the
#: ground has fewer free tiles, ``_grow_attempts`` and ``_hand_link`` lay as many as fit
TAPS_MAX = 6
#: 3.9.6: the force's hand sizes, (hand, bulk hand): 1 + its inserter capacity bonuses
#: (``flow._hands``: the game link, or the last ``diff``'s out/force.json, else 1):
#: ``RouteCtx.hand_size``
#: the rungs a link may be counted in: the family's, then the bulk inserter (only where it
#: carries more than a fast one: a bulk hand above 1, which capacity research gives)
SIZING_RUNGS = ("inserter", "fast-inserter", "bulk-inserter")
#: 3.0 (Rory, 11-02: "ideally our throughput fix is more general"): what flows through each
#: machine's side of a net, {(net, machine, "in"|"out"): items/s}, and what one hand of the best
#: the force can build carries: every inserter link the router lays (a tap off a belt, a drop onto
#: one, a machine straight into a machine) is sized by them (``_link_k``): ``RouteCtx.need``
#: and ``RouteCtx.hand_rate``
#: 3.0 (Bob's adjustable inserters, ``fkcore.arms``): the vectors the force may set an inserter to,
#: or None (the base game). ``_route_layout`` sets it from the build's stock read; nothing read:
#: the pack's base set (range 1, 4 ways). Taps and direct inserters then turn corners, and reach
#: further with a short hand, before a long-handed one is laid. ``RouteCtx.arms``
INF_RATE = float("inf")


def _link_k(net, src=None, dst=None, need=None, *, ctx):
    """How many inserters one link of ``net`` needs: what flows through it (the lesser of what
    machine ``src`` puts on the net and what ``dst`` takes from it; ``need`` when given) over what
    one hand of the best the force can build carries, 1 to TAPS_MAX. 1 when nothing is known."""
    r = need if need is not None else min(ctx.need.get((net, src, "out"), INF_RATE),
                                          ctx.need.get((net, dst, "in"), INF_RATE))
    if not ctx.hand_rate or not 0 < r < INF_RATE:
        return 1
    # 5.0 step 2.3: the cheapest hand option of that flow in the short hand (``handopts``); a
    # link's hands stand between two machines, where only short ones are laid first
    # (``lanesearch.hand_link``), and as many as fit: no cap
    opts = handoptsmod.options(r, {"short": ctx.hand_rate}, settings=_count_settings(net, ctx=ctx))
    return max(1, opts[0].count) if opts else 1


#: 5.0 step 2.3 (PLAN-ROUTER "inserter options, searched"): the choices the options stage reads
#: (``handopts.Settings``: each inserter type, the far row, the count; a mode, a weight and
#: ``accept`` each). Only the defaults exist; step 5's ladder and the build script set them
#: The far row's mode is "last": a leg is searched with the short hands first and takes a long
#: one only where no short one routes (Rory's rule, "fast ones"; ``LaneJob.far_last``). "auto"
#: prices both in one search (``long_tap`` against ``tap``), "off" lays no long hand.
#: 5.0 step 7: they are the ``hands`` of the net's ladder (``RouteCtx.ladder_of(net).hands``)
#: how many of a machine end's options are tried one at a time where the short-hands-first
#: search and the joint one both leave it short (``_lane_job``)
FAR_TRIES = 3


def _count_settings(net=None, *, ctx):
    """``net``'s hand settings (the build's with no net) with only their count (a link between
    two machines has one hand type)."""
    return handoptsmod.Settings(count=ctx.ladder_of(net).hands.count)


def _short_rungs(cat, *, ctx):
    """The short inserters a hand may be: the one the design pinned (``route --hand inserter``:
    nothing raises those later); else every rung of ``SIZING_RUNGS`` robots can build now when
    the stock was read; else every one the catalog has."""
    from . import avail as availmod
    if ctx.pinned:
        return (ctx.pinned,)
    if availmod.snapshot().sup is None:
        rungs = [h for h in SIZING_RUNGS if cat.has_entity(h)]
    else:
        rungs = [h for h in SIZING_RUNGS if availmod.buildable(h)]
    return tuple(rungs) or (availmod.HANDS[0],)


def _hand_rates(cat, onto_belt=False, *, ctx):
    """{inserter name: items/s} what one hand of every type the force has carries, at its hand
    sizes: the input of the options stage (``handopts.options``). Every short rung is its own
    type (``_short_rungs``: plain, fast and bulk, or the pinned one), and the long-handed one;
    which of them a machine end gets is the options stage's and the search's, by rate and
    price (5.0 step 2.3: no one sizing type is chosen beforehand)."""
    from . import lanes as lanesmod
    hsize, bsize = ctx.hand_size
    out = {}
    for name in _short_rungs(cat, ctx=ctx) + tuple(n for n in ctx.hands[-1] if _REACH.get(n, 1) == 2):
        r = lanesmod.inserter_rate(name, hsize, bsize, onto_belt=onto_belt, cat=cat)
        if r:
            out[name] = r
    return out


def _hand_prices(names, drop=False, *, ctx):
    """{hand name: price} of one hand of each of ``names`` in the search: ``tap`` (a driver's:
    ``hand``) for the short ones and ``long_tap`` (the settings' weights come on top)."""
    short = ctx.lane_costs["hand"] if drop else ctx.costs["tap"]
    return {n: (ctx.costs["long_tap"] if _REACH.get(n, 1) == 2 else short) for n in names}


def _own_names(net=None, *, ctx):
    """Are the short hands laid under the names the options chose? Where the design pinned the
    hand, or ``net``'s settings price the types apart (``Settings.types``), yes. Else the types cost
    the same, the options keep the one fastest short rung, and its hands are laid as the
    route's hand (``ctx.hands``: the fast inserter, or the lowest rung of ``--hand any``), which
    the ``hands`` step then sets by what flows through each."""
    return bool(ctx.pinned or ctx.ladder_of(net).hands.types)


def _end_options(cat, net, key, side, rect=None, *, ctx):
    """The hand options of machine ``key``'s end of ``net`` (``side`` "in": it takes from the
    net, "out": it puts onto it): ``handopts.options`` of the flow the design asks there
    (``ctx.need``; a mall machine has none and gets one hand of any kind), the rates and prices of
    every inserter type the force has (``_hand_rates``), and the room of the machine's two
    rings (``rect``). -> ([Option] cheapest first, rates, prices, flow), the rates and prices of
    the types no other type beats (``handopts``: of two of one reach, the one that moves as
    much for no more). No set meets the flow on the perimeter: [] (the search lays what fits);
    with the count fixed by the settings, that count."""
    flow = ctx.need.get((net, key, side))
    if flow is not None and not 0 < flow < INF_RATE:
        flow = None
    hset = ctx.ladder_of(net).hands
    rates = {n: r for n, r in _hand_rates(cat, onto_belt=side == "out", ctx=ctx).items()
             if hset.allowed(n)}
    prices = _hand_prices(rates, drop=side == "out", ctx=ctx)
    kept = {n for o in handoptsmod.options(None, rates, prices, None, hset)
            for n, _c in o.hands}
    rates = {n: r for n, r in rates.items() if n in kept}
    prices = {n: p for n, p in prices.items() if n in kept}
    room = handoptsmod.room_of(rect[2] - rect[0], rect[3] - rect[1]) if rect else None
    opts = handoptsmod.options(flow, rates, prices, room, hset)
    if any(o.count == 0 for o in opts):
        # a flow too small to count (a machine nothing takes from yet): one hand of any kind
        flow = None
        opts = handoptsmod.options(None, rates, prices, room, hset)
    if not opts and hset.count.mode not in ("auto", "off"):
        opts = handoptsmod.options(None, rates, prices, room, hset)
    weighted = {n: p * hset.weight(n) for n, p in prices.items()}
    if not _own_names(net, ctx=ctx):
        lay = {n: (ctx.hands[0][0] if _REACH.get(n, 1) == 1 else n) for n in rates}
        opts = [handoptsmod.Option(tuple(sorted((lay[n], c) for n, c in o.hands)), o.rate,
                                   o.price) for o in opts]
        rates = {lay[n]: r for n, r in rates.items()}
        weighted = {lay[n]: p for n, p in weighted.items()}
    return opts, rates, weighted, flow


def _options_part(cat, net, key, side, rect, *, ctx):
    """What the compile-store key says of one machine end's hands (``unit_parts``): its option
    list, or None where the end takes one hand whatever it is (no flow known, or every option
    one hand of the same types as with none: such a unit keys as before). The flow itself is
    named only where the search reads it past the options: no set meets it (every hand that
    fits is laid, and the report gives the flow), or a machine puts out more than a lane
    carries (its drops are spread by their share of it, ``Put.share``). Two units whose flows
    differ and whose options are the same are laid the same, and stay twins."""
    opts, rates, _prices, flow = _end_options(cat, net, key, side, rect, ctx=ctx)
    if flow is None or (opts and all(o.count == 1 for o in opts)
                        and {n for o in opts for n, _c in o.hands} == set(rates)):
        return None
    read = not opts or (side == "out" and flow > _lane_cap(cat) + 1e-9)
    return (side, [o.hands for o in opts], round(flow, 6) if read else None)


def _sizing(flat, cat, *, ctx):
    """``_tap_counts`` and the flows behind it: (taps, need, hand) for ``ctx.taps``, ``ctx.need`` and
    ``ctx.hand_rate``."""
    need, hand = {}, [0.0]
    taps = _tap_counts(flat, cat, need, hand, ctx=ctx)
    return taps, need, hand[0]


#: 3.9.5: the hand the design pinned for this route (``route_layout(pinned_hand=)``), or None:
#: ``RouteCtx.pinned``


def _sizing_hand(cat, *, ctx):
    """The short hand a link's inserters are counted in (3.9.5, Rory 11-14: the count was off in
    every build with no stock read, so every link got one hand whatever it carried): the hand the
    design pinned (``route --hand inserter``: nothing raises those later); else the best rung
    robots can build now when the stock was read; else the best rung the catalog has (the fast
    inserter the router lays by default)."""
    from . import lanes as lanesmod
    rungs = list(_short_rungs(cat, ctx=ctx))
    if len(rungs) == 1:
        return rungs[0]
    # 3.9.6: the fastest, at the force's hand sizes; on a tie the lower rung (a bulk inserter at
    # a bulk hand of 1 moves what a fast one does, and needs research the force may not have)
    hand, bulk = ctx.hand_size
    rate = {h: lanesmod.inserter_rate(h, hand, bulk, cat=cat) or 0.0 for h in rungs}
    return max(rungs, key=lambda h: (rate[h], -rungs.index(h)))


def _tap_counts(flat, cat, need=None, hand=None, *, ctx):
    """{(net, machine): k} for every machine on a belt net whose take (a consumer) or put (a
    driver) is more than one inserter of the sizing hand carries (``_sizing_hand``): k of them,
    at most TAPS_MAX; ``hands`` and ``too-thin`` say what that still leaves short. ``need`` (a
    dict) gets every machine's flow, ``hand`` (a one-item list) the one hand's rate."""
    from . import lanes as lanesmod
    from . import routed as routedmod
    best = _sizing_hand(cat, ctx=ctx)
    hsize, bsize = ctx.hand_size
    take = lanesmod.inserter_rate(best, hsize, bsize, cat=cat)
    put = lanesmod.inserter_rate(best, hsize, bsize, onto_belt=True, cat=cat)
    if not take or not put:
        return {}
    if hand is not None:
        hand[0] = take
    model = routedmod.sizing_model(flat)
    mall = _mall_makers(flat, cat)
    out = {}
    for name, net in flat.nets.items():
        want = {}
        for key, item in net.consumers:
            m = flat.machines.get(key)
            if m is None or cat.is_fluid(item) or key in mall:
                continue
            r = m.needs.get(item, 0.0) * model.util.get(key, 1.0)
            if not r and m.sink:         # a chest at a net's end: its share of what reaches sinks
                st = model.nets.get((name, item))
                n = sum(1 for k, i in net.consumers if i == item and flat.machines[k].sink)
                r = st.to_sinks / max(1, n) if st is not None and st.to_sinks < INF_RATE else 0.0
                if m.drain is not None:
                    r = min(r, m.drain)      # 3.9.5: never more than a rate= chest asks for
            if 0 < r < INF_RATE:
                want[(key, "in")] = want.get((key, "in"), 0.0) + r
        for key, item in net.drivers:
            m = flat.machines.get(key)
            if m is None or cat.is_fluid(item) or key in mall:
                continue
            r = m.makes.get(item, 0.0)
            if r >= INF_RATE:
                st = model.nets.get((name, item))
                n = sum(1 for _k, i in net.drivers if i == item)
                r = st.delivered / max(1, n) if st is not None and st.delivered < INF_RATE else 0.0
            else:
                r *= model.util.get(key, 1.0)
            if r > 0:
                want[(key, "out")] = want.get((key, "out"), 0.0) + r
        for (key, side), r in want.items():
            if need is not None:
                need[(name, key, side)] = r
            # 5.0 step 2.3: the count is the cheapest hand option's (``handopts``, in the short
            # hand: what the old engines lay and what a stored unit is keyed by); the lane
            # search takes the whole option list (``_end_options``) and has no cap
            opts = handoptsmod.options(r, {"short": take if side == "in" else put},
                                       settings=_count_settings(ctx=ctx))
            k = min(TAPS_MAX, opts[0].count) if opts else 1
            if k > 1:
                out[(name, key)] = k
    return out


def _mall_makers(flat, cat=None):
    """A mall's chests and machines (3.9.5): a mall chest (no rate=, holding several products, or
    3.9.6 only things you build with: items the catalog places as an entity, a belt, an inserter,
    a machine, a pipe), and the machines whose every product goes only to one or to other such
    machines. A mall runs as fast as its chests empty, one hand's worth (``_flow``), not at its
    makers' nominal rates, and Rory's malls have one inserter on every link between makers
    (compact 2026-10-21, early 2026-10-20): their links keep one hand. Sized at full speed, the
    compact mall's assembler-maker asked for 9 iron/s and the layout grew a third. A line into a
    chest of one intermediate (cable, plates) is no mall, and is sized."""
    takes = {}
    for net in flat.nets.values():
        for c, item in net.consumers:
            takes.setdefault(c, set()).add(item)
    drives = {}
    for name, net in flat.nets.items():
        for k, _i in net.drivers:
            drives.setdefault(k, set()).add(name)

    def stored(c, mall):
        cm = flat.machines.get(c)
        if cm is None or cm.extra.get("port"):
            return False                  # a port or a bus: a whole belt end
        if c in mall:
            return True
        got = takes.get(c, ())
        if not cm.sink or cm.drain is not None or cm.needs or not got:
            return False
        return len(got) > 1 or (cat is not None and all(cat.has_entity(i) for i in got))

    # the mall chests themselves: one hand's worth goes in (``_flow``)
    mall = {c for c in takes if stored(c, set())}
    changed = True
    while changed:
        changed = False
        for k, names in drives.items():
            if k in mall or k not in flat.machines:
                continue
            if all(flat.nets[n].consumers and all(stored(c, mall)
                                                  for c, _i in flat.nets[n].consumers)
                   for n in names):
                mall.add(k)
                changed = True
    return mall


def _grow_attempts(fixed, machines, sources=False, tap=TapSink, drops=None, net=None, cap=TAPS_MAX, *, ctx):
    """The sink lists ``_grow`` tries, in order: ``fixed`` plus the ``machines`` [(key, rect)] by
    direct insertion, fast inserters first, then long-handed ones where only those reach; then
    (3.0) one tap fewer per machine, down to one each; then without the drills' hand-emptied drop
    tiles. ``sources``: the machines are drivers (every inserter filters, so a driver that holds
    items besides its net's takes any hand: Rory 11-14). ``tap``: the machines' sink
    kind (2.1 m2m: ``m2m.LeftTap``). ``drops``: {key: tile} of the driver machines that drop on a
    tile (drills: ``DropSink``). The native hub (PLAN-4.0 K3) tries the same lists."""
    drops = drops or {}
    passes = list(ctx.hands)
    if net is not None and steinermod.carry_on(ctx.costs):
        # 4.1: what each end takes (or brings), for the width of the carry groups on its way
        flow = _net_flow(net, ctx=ctx)
        for s in fixed:
            s.need = flow

        def tap(key, rect, k, hands, arms=None, _tap=tap, _side="out" if sources else "in"):
            s = _tap(key, rect, k, hands, arms=arms)
            s.need = min(ctx.need.get((net, key, _side), flow or 0.0), flow or INF_RATE)
            return s
    # two drills facing one belt tile (a pair) drop on the same tile: one sink for both
    first = {}
    for key, _r in machines:
        if key in drops:
            first.setdefault(drops[key], key)
    machines = [(k, r) for k, r in machines if k not in drops or first[drops[k]] == k]
    out = []
    for hands in passes:
        out.append(fixed + [DropSink(key, drops[key]) if key in drops else
                            tap(key, rect, min(ctx.taps.get((net, key), 1), cap),
                                hands or ctx.hands[-1], arms=ctx.arms) for key, rect in machines])
        if not machines:
            break
    if cap > 1 and any(ctx.taps.get((net, k), 1) > 1 for k, _r in machines):
        # 3.0: k inserters on a machine don't fit here: one fewer, down to one each as before
        # (too-thin says what that costs)
        return out + _grow_attempts(fixed, machines, sources, tap, drops, net,
                                    min(cap, max(ctx.taps.get((net, k), 1) for k, _r in machines)) - 1, ctx=ctx)
    if any(getattr(t, "hand", False) for t in drops.values()):
        # 3.0: a recycler whose drop tile no belt reaches is emptied by an inserter instead
        return out + _grow_attempts(fixed, machines, sources, tap,
                                    {k: t for k, t in drops.items() if not getattr(t, "hand", False)},
                                    net, cap, ctx=ctx)
    return out


def _net_flow(net, *, ctx):
    """What flows through ``net`` as the design asks (``ctx.need``): the lesser of what its drivers
    put on it and what its consumers take, items/s; None where nothing is known."""
    put = [r for (n, _k, side), r in ctx.need.items() if n == net and side == "out"]
    take = [r for (n, _k, side), r in ctx.need.items() if n == net and side == "in"]
    known = [sum(v) for v in (put, take) if v]
    return min(known) if known else None


def _carry_how(c):
    """', 3 carry inserters, 1 chest' for a tree's counts (4.1), or ''."""
    n, ch = c.get("carries", 0), c.get("chests", 0)
    return (f", {n} carry inserter{'s' if n != 1 else ''}" if n else "") + \
        (f", {ch} chest{'s' if ch != 1 else ''}" if ch else "")


def _grow(grid, root, fixed, machines, limit, sources=False, tap=TapSink, drops=None, net=None,
          cap=TAPS_MAX, *, ctx):
    """grow() towards ``fixed`` sinks and ``machines`` over ``_grow_attempts``' sink lists: the
    first whose tree has no problems, else the last. -> (result, sinks); the result's
    ``entities`` / ``reversed`` are the plan entities for ``net``."""
    res = sinks = None
    for sinks in _grow_attempts(fixed, machines, sources, tap, drops, net, cap, ctx=ctx):
        res = grow(grid, root, sinks, costs=ctx.costs, limit=limit,
                   net=net if net is not None else "net")
        if not res["problems"]:
            break
    return res, sinks


def _tree_job(cat, job, blocked, spans, clear, box, limit, *, ctx):
    """forward or reverse: one tree. -> (plan entities, report text) or (None, reason)."""
    reverse = job.mode == "reverse"
    grid = _Bounded(blocked, box, spans, clear if reverse else None, ctx=ctx)
    if job.lanes and not reverse:
        from . import lanephys
        grid.lane_ok = {t: lanephys.tile_mask(need, [(h * 4, held) for h, held in feeds])
                        for t, (need, feeds) in job.lanes.items()}
    if reverse:
        (gtile, gh), = job.goals
        root = (gtile[0], gtile[1], (gh + 2) % 4, 0)
        fixed = [FixedSink(f"driver{i}", t, (h + 2) % 4) for i, (t, h) in enumerate(job.starts)]
        machines = job.sources
    else:
        (stile, sh), = job.starts
        root = (stile[0], stile[1], sh, 0)
        fixed = [FixedSink(f"consumer{i}", t, h) for i, (t, h) in enumerate(job.goals)]
        machines = job.taps
    if grid.blocked((root[0], root[1])):
        return None, f"its {'end' if reverse else 'start'} tile {root[0]},{root[1]} is taken"
    res, sinks = _grow(grid, root, fixed, machines, limit, sources=reverse,
                       drops=job.drops if reverse else None, net=job.net, ctx=ctx)
    if res["problems"]:
        return None, "; ".join(res["problems"][:3])
    c = res["counts"]
    how = (f"{c['belts']} belts, {c['undergrounds']} underground ends, {c['splitters']} "
           f"{'merges' if reverse else 'splitters'}" + (f", {c['taps']} inserters" if c["taps"]
                                                         else "") + _carry_how(c))
    return res["reversed" if reverse else "entities"], how


# -- the hub --------------------------------------------------------------------------------------
def _native_box_grid(grid):
    """The grid's fkroute.NativeGrid when the native kernel may walk it (a _Bounded), else None."""
    if not steinermod.native_on():
        return None
    try:
        ng = steinermod._native_grid(grid)
    except (TypeError, OverflowError):
        return None
    return ng if ng is not None and getattr(grid, "box", None) is not None and \
        type(grid).blocked is _Bounded.blocked else None


def _int_tiles(ts):
    out = []
    for t in ts:
        if type(t[0]) is not int or type(t[1]) is not int:
            return None
        out.append((t[0], t[1]))
    return out


def _walk(grid, seeds, reach=5):
    """Belt distance over free ground from ``seeds``: a step to a free tile, or a tunnel under
    whatever blocks it to the first free tile within ``reach`` (as the search may jump).
    Runs in fkroute when it can (the same dict, in the same order)."""
    seeds = list(seeds)
    ng = _native_box_grid(grid)
    ints = _int_tiles(seeds) if ng is not None else None
    if ints is not None:
        got = dict(steinermod._native.walk(ng, ints, reach))
        if os.environ.get("FK_NATIVE") == "check":
            py = _walk_py(grid, seeds, reach)
            if list(py.items()) != list(got.items()):
                raise AssertionError("fkroute.walk differs from _walk_py")
        return got
    return _walk_py(grid, seeds, reach)


def _walk_py(grid, seeds, reach=5):
    dist = {s: 0 for s in seeds}
    todo = [(0, s) for s in sorted(dist)]
    while todo:
        d, t = heapq.heappop(todo)
        if d > dist[t]:
            continue
        for h in range(4):
            for j in range(1, reach + 1):
                u = (t[0] + _DX[h] * j, t[1] + _DY[h] * j)
                if not grid.blocked(u):
                    if d + j < dist.get(u, d + j + 1):
                        dist[u] = d + j
                        heapq.heappush(todo, (d + j, u))
                    break
                if not grid.box[0] <= u[0] < grid.box[2] or not grid.box[1] <= u[1] < grid.box[3]:
                    break
    return dist


def _beside(grid, rect):
    """The free tiles beside a machine's rectangle (where its inserter could stand)."""
    x0, y0, x1, y1 = rect
    ring = [(x, y0 - 1) for x in range(x0, x1)] + [(x, y1) for x in range(x0, x1)] + \
           [(x0 - 1, y) for y in range(y0, y1)] + [(x1, y) for y in range(y0, y1)]
    return [t for t in ring if not grid.blocked(t)]


def _hub_near(grid, job):
    """(ends, near_d, near_c) of a hub job: the tiles no hub may take, and per driver / consumer
    the tiles its walk starts from (a belt end, a drill's drop tile, or the free tiles beside a
    machine)."""
    ends = set(job.ends())
    near_d = [[t] for t, _h in job.starts] + [[job.drops[k]] if k in job.drops else
                                              _beside(grid, r) for k, r in job.sources]
    near_c = [[t] for t, _h in job.goals] + [_beside(grid, r) for _k, r in job.taps]
    return ends, near_d, near_c


def _hubs(grid, job, most=_HUBS):
    """[(H, f)] hub candidates, best first: H and F = H + f free, reached from every end; ranked
    by the summed walking distance from every driver to H and from F to every consumer; a hub
    within 2 tiles of an end on a side with several ends ranks last; picked 3 tiles apart."""
    ends, near_d, near_c = _hub_near(grid, job)
    ng = _native_box_grid(grid)
    if ng is not None:
        nd = [_int_tiles(s) for s in near_d]
        nc = [_int_tiles(s) for s in near_c]
        ne = _int_tiles(ends)
        if ne is not None and all(s is not None for s in nd + nc):
            got = [(tuple(t), f) for t, f in steinermod._native.hubs(ng, nd, nc, ne, most)]
            if os.environ.get("FK_NATIVE") == "check":
                py = _hubs_py(grid, ends, near_d, near_c, most)
                if py != got:
                    raise AssertionError(f"fkroute.hubs differs from _hubs_py: {got} != {py}")
            return got
    return _hubs_py(grid, ends, near_d, near_c, most)


def _hubs_py(grid, ends, near_d, near_c, most):
    dd = [_walk_py(grid, s) for s in near_d]
    dc = [_walk_py(grid, s) for s in near_c]
    if not dd or not dc:
        return []
    common = set.intersection(*(set(d) for d in dd + dc)) - ends
    rows = []
    for t in common:
        a = [d[t] for d in dd]
        for f in range(4):
            u = (t[0] + _DX[f], t[1] + _DY[f])
            if u not in common:
                continue
            b = [d[u] for d in dc]
            short = (len(a) > 1 and min(a) < 3) or (len(b) > 1 and min(b) < 3)
            rows.append((short, sum(a) + sum(b), t[1], t[0], f))
    rows.sort()
    out = []
    for _short, _score, y, x, f in rows:
        if any(abs(x - o[0]) + abs(y - o[1]) < 3 for o, _f in out):
            continue
        out.append(((x, y), f))
        if len(out) >= most:
            break
    return out


def _hub_trees(cat, job, blocked, spans, clear, box, limit, hub, f, tap=TapSink, *, ctx):
    """The reversed tree from H to every driver, then the forward tree from F = H + f to every
    consumer on what is left. ``tap``: the driver machines' sink kind. -> (cost, plan, counts,
    counts) or a reason."""
    net = job.net
    fx, fy = hub[0] + _DX[f], hub[1] + _DY[f]
    rgrid = _Bounded(set(blocked) | {(fx, fy)}, box, spans, clear, ctx=ctx)
    rres, rsinks = _grow(rgrid, (hub[0], hub[1], (f + 2) % 4, 0), _driver_sinks(job), job.sources,
                         limit, sources=True, tap=tap, drops=job.drops, net=job.net, ctx=ctx)
    if rres["problems"]:
        return "drivers: " + "; ".join(rres["problems"][:2])
    fgrid = _forward_ground(cat, job, blocked, spans, box, rres, (fx, fy), ctx=ctx)
    fres, _fsinks = _grow(fgrid, (fx, fy, f, 0), _consumer_sinks(job), job.taps, limit, net=job.net, ctx=ctx)
    if fres["problems"]:
        return "consumers: " + "; ".join(fres["problems"][:2])
    plan = rres["reversed"] + fres["entities"]
    return rres["cost"] + fres["cost"], plan, rres["counts"], fres["counts"]


def _driver_sinks(job):
    return [FixedSink(f"driver{i}", t, (h + 2) % 4) for i, (t, h) in enumerate(job.starts)]


def _consumer_sinks(job):
    return [FixedSink(f"consumer{i}", t, h) for i, (t, h) in enumerate(job.goals)]


def _forward_ground(cat, job, blocked, spans, box, rres, front, *, ctx):
    """The forward tree's ground once the reversed tree stands (``rres``: its grow result): what
    stood, the reversed tree's tiles and the tiles its carriers point into (all but the hub's
    front tile, where the forward tree starts), its tunnels among the spans. The Python hub's
    step; the native hub (``fkroute.hub_search``) lays the same ground in the kernel."""
    laid = _carriers(job, rres["reversed"], job.net)
    rtree = rres["tree"]
    fb = set(blocked) | set(rtree.tiles())
    for e in laid:
        fb |= fkpmod.tiles_of(cat, e)
    fb |= set(_belt_fronts(cat, laid)) - {front}
    rs = rtree.spans()
    return _Bounded(fb, box, {a: set(spans[a]) | rs[a] for a in (0, 1)}, ctx=ctx)


def _arm_plan(name, q, arm, role="ins"):
    """A plan inserter on tile ``q`` with its own (pick, drop) vectors (3.0, ``fkcore.arms``): it
    faces its pickup, and keeps the vectors that are not that direction's own."""
    direction = armsmod.heading(arm[0])
    return dict({"name": name, "x": q[0] + 0.5, "y": q[1] + 0.5, "direction": direction,
                 "role": role}, **armsmod.canon(name, direction, arm[0], arm[1]))


def _passes(*, ctx):
    """The hand passes of a direct inserter: ``ctx.hands``, with the force's vectors (``ctx.arms``)
    after the first: (names, None) for a straight swing, (names, pairs) for vectors."""
    out = [(ctx.hands[0], None)]
    if ctx.arms is not None:
        short = [n for n in ctx.hands[0] if _REACH.get(n) == 1]
        if short:
            out.append(((short[0],), armsmod.pairs(ctx.arms, straight=False)))
    return out + [(hands, None) for hands in ctx.hands[1:]]


def _link_ks(job, *, ctx):
    """{(driver key, consumer key): inserters} every machine pair's link count (``_link_k``)."""
    return {(sk, tk): _link_k(job.net, sk, tk, ctx=ctx) for sk, _r in job.sources for tk, _t in job.taps}


def _hand_link(src, dst, grid, taken=(), k=1, *, ctx):
    """Up to ``k`` inserters from machine rect ``src`` into ``dst`` as plan entities, on free
    tiles not in ``taken`` (``lanesearch.hand_link``: the one inserter move of the search; the
    force's hands, ``ctx.hands``, and vectors, ``ctx.arms``)."""
    from . import lanesearch as ls
    return [ls.hand_plan(mv) for mv in ls.hand_link(
        src, dst, lambda q: q not in taken and not grid.blocked(q), k, ctx.hands[-1], ctx.arms)]


def _tiles_of(plans):
    return {(math.floor(p["x"]), math.floor(p["y"])) for p in plans}


def _direct_claims(cat, js, todo, ents, frames, box, terrain=(), *, ctx):
    """{net: tiles} for the direct inserters of every net with one machine driver, picked before
    any route is laid, so no other net's tree is laid over them: trees are routed first (by their
    belt ends), and a mall's machine-to-machine nets have none. Greedy, net by net, one inserter
    per tile.

    Rory 11-11 ("the router being smart enough to use one inserter when a source and dest are a
    tile apart"): a (driver machine, consumer machine) pair an earlier net claimed a hand for is
    claimed by the later net too, on the same tiles, not on a tile of its own. A requester hub's
    nets (one per item, iron-plate into two of its four assemblers) each wanted a hand from the
    chest into the same assembler, and the chest has one free side per assembler: the later net
    found no tile and failed. Whichever of them is laid first lays the hand, the others ride on
    it (``_ridden``)."""
    taken, out = set(), {}
    shared = None
    held = {}                        # (driver, consumer) -> the tiles of the hand claimed for it
    for net in sorted(todo):
        pairs = _direct_pairs_of(js[net])
        if not pairs:
            continue
        if shared is None:
            shared = _GroundParts(cat, ents, frames, js, terrain)
        grid = shared.grid(net, box)
        mine, ends, per, own = set(), set(js[net].ends()), {}, set()
        for (sk, src), (tk, dst) in pairs:
            if held.get((sk, tk)):
                per[(sk, tk)] = held[(sk, tk)]
                mine |= held[(sk, tk)]
                continue
            got = _tiles_of(_hand_link(src, dst, grid, taken | mine | ends,
                                         _link_k(net, sk, tk, ctx=ctx), ctx=ctx))
            held[(sk, tk)] = per[(sk, tk)] = got
            own.add((sk, tk))
            mine |= got
        srcs, tps = {p[0][0] for p in pairs}, {p[1][0] for p in pairs}
        if len(srcs) > 1 and len(tps) > 1:
            # several of each: a pair between two ends the belt joins lays no hand
            # (``_direct_plan``), so it claims no tile
            apart = {p for p, t in per.items() if not t}
            rest_s = {s for s, _t in apart}
            rest_t = {t for _s, t in apart}
            for p in [p for p in per if p[0] in rest_s and p[1] in rest_t and per[p]]:
                if p in own:
                    held.pop(p)
                per[p] = set()
            mine = set().union(*per.values())
        if mine:
            out[net] = mine
            taken |= mine
    return out


def _direct_pairs_of(job):
    """[((driver, rect), (consumer, rect))] a direct inserter may join: one machine driver and each
    consumer machine, or (1.4) each of several machine drivers and one consumer machine (two
    cable assemblers beside one circuit assembler), or (Rory 11-11) every driver machine and every
    consumer machine of a net with several of each. [] for any other net. A machine that drives
    both nets of a lane pair (a requester's ``split:`` net) is one driver: one hand carries both."""
    if job.starts or job.goals:
        return []
    sources = list({k: (k, r) for k, r in job.sources}.values())
    if len(sources) == 1 and job.taps:
        return [(sources[0], tap) for tap in job.taps]
    if len(job.taps) == 1 and len(sources) > 1:
        return [(src, job.taps[0]) for src in sources]
    if len(job.taps) > 1 and len(sources) > 1 and not job.drops:
        return [(src, tap) for tap in job.taps for src in sources]
    return []


def _link_job(job, *, ctx):
    """(a LaneJob of ``job``'s ends for ``lanesearch._direct_links``, its drivers)."""
    from . import lanesearch as ls
    me = 1
    goals = [ls.Fixed(f"g{i}", t, h, (ls.ANY, ls.ANY), nets={me})
             for i, (t, h) in enumerate(job.goals)]
    goals += [ls.Tap(key, rect, {me}) for key, rect in job.taps]
    lj = ls.LaneJob([job.net], {me: [(t, h, (me, me)) for t, h in job.starts]},
                    {me: list(job.sources)}, goals, hands=ctx.hands[-1], arms=ctx.arms,
                    link_k=_link_ks(job, ctx=ctx), shared=set(job.shared), direct=True)
    # a drill drops its output onto a belt and no inserter takes from it (``_Drop.hand``): a
    # driver of the belt only, never a link's
    drivers = [("start", t, h, (me, me)) for t, h in job.starts] + \
        [("source", key, rect) if _hand_from(job, key) else ("drop", key, rect)
         for key, rect in job.sources]
    return lj, drivers


def _hand_from(job, key):
    """Whether an inserter may take from driver machine ``key`` of ``job``: not a drill that
    drops onto a belt (``_Drop.hand`` False); a recycler's drop may be emptied by a hand."""
    return key not in job.drops or getattr(job.drops[key], "hand", False)


def _direct_rest(job, grid, ends=(), *, ctx):
    """The machine-to-machine links of ``job`` by the lane search's inserter move
    (``lanesearch._direct_links``), for a net the lane search does not route itself (drills
    until step 2.4) or where it found no route and the old engine lays the belt: -> (plan,
    ridden, rest) or None where no link is laid. ``plan``: the inserters, ``ridden``: the
    (driver, consumer) pairs a hand another net laid carries (``job.shared``), ``rest``: the
    NetJob of the ends the belt still serves, or None."""
    from . import lanesearch as ls
    lj, drivers = _link_job(job, ctx=ctx)
    got = ls._direct_links(grid, lj, 1, drivers, ends)
    if got is None:
        return None
    links, ridden, linked, left = got
    plan = [ls.hand_plan(mv[:4]) for mv in links]
    names = {i: g.name for i, g in enumerate(lj.goals)}
    gone = {names[i] for i in linked}
    rest_t = [t for t in job.taps if t[0] not in gone]
    keys = {d[1] for d in left if d[0] in ("source", "drop")}
    rest = None
    if rest_t or job.goals:
        rest = NetJob(job.net, starts=list(job.starts), goals=list(job.goals), taps=rest_t,
                      sources=[s for s in job.sources if s[0] in keys], drops=dict(job.drops),
                      owners=list(job.owners))
    return plan, ridden, rest


def _direct_how(plan, ridden, shared):
    """The report words for a net's direct hands: its own and the ones it shares."""
    words = []
    if plan:
        words.append(f"{len(plan)} inserter{'s' if len(plan) > 1 else ''} (direct insertion)")
    if ridden:
        whose = " and ".join(f"{o}'s" for o in dict.fromkeys(shared[p] for p in ridden))
        if plan:
            words.append(f"{len(ridden)} hand{'s' if len(ridden) > 1 else ''} shared with {whose}")
        else:
            words.append(f"its hand{'s are' if len(ridden) > 1 else ' is'} shared with {whose} "
                         "(direct insertion)")
    return ", ".join(words)


def _ridden(cat, job, laid_by, items=None):
    """{(driver, consumer): (net, key)} for the hands other nets laid (``laid_by``: {net: its
    carriers}) that pick from one of ``job``'s driver machines and drop into one of its consumer
    machines (Rory 11-11: one inserter when a source and a dest are a tile apart, whatever nets
    want it). A hand into a machine takes what that machine takes, so it carries this net's items
    too. One with a filter (a committed route's, ``_filter_loads``; a gated net's) is ridden only
    when the filter holds every one of ``items`` (the net's): a filter is never widened."""
    out = {}
    srcs, dsts = dict(job.sources), dict(job.taps)
    if not srcs or not dsts:
        return out

    def inside(t, r):
        return r[0] <= t[0] < r[2] and r[1] <= t[1] < r[3]
    for other in sorted(laid_by):
        for e in laid_by[other]:
            if not cat.has_entity(e.name) or cat.kind(e.name) != "inserter":
                continue
            if "filter" in e.attrs and (not items or not set(items) <= set(
                    str(e.attrs["filter"]).split("|"))):
                continue
            pd = armsmod.tiles(e.name, e.dir, e.attrs, (math.floor(e.x), math.floor(e.y)))
            if pd is None:
                continue
            for sk, sr in srcs.items():
                if not inside(pd[0], sr):
                    continue
                for tk, tr in dsts.items():
                    if inside(pd[1], tr):
                        out.setdefault((sk, tk), (other, e.key))
    return out


def _with_rider(e, net):
    """Hand ``e`` carrying ``net`` too: a copy, its ``net=`` the nets joined as a pair's hands
    are (``fkpmod.hand_net``)."""
    names = fkpmod.net_names(e.attrs.get("net")) + [net]
    return fkpmod.Entity(e.key, e.name, e.x, e.y, e.dir,
                         dict(e.attrs, net=fkpmod.hand_net("+".join(names))))


def _hub_job(cat, job, blocked, spans, clear, box, limit, *, ctx):
    """hub: a net of several drivers or consumers. -> (plan, how). A plain belt net is the lane
    search's (``_lanes_first``), machine-to-machine links included (5.0 step 2: the inserter
    move, the cheapest leg wherever it fits). A net the lane search does not take yet (drills,
    ``_lane_na``) gets its links by the same move (``_direct_rest``), and the old engines lay the
    belt for the rest.

    One machine driver (1.3, Rory 2026-10-20: a mall placed with care): every consumer machine
    standing next to it takes from it by an inserter of its own (a yellow belt assembler hands its
    belts to the underground, splitter and red belt assemblers beside it), and only the rest is
    laid as a belt tree from the driver; several drivers beside one consumer (1.4), several of
    each (Rory 11-11), a pair another net's hand already joins (``job.shared``) rides it."""
    job.rode = []
    if LANE_HUB and not _lane_na(job, ctx=ctx):
        return _hub_lanes(cat, job, blocked, spans, clear, box, limit, ctx=ctx)
    return _old_with_links(cat, job, blocked, spans, clear, box, limit, _hub_search, ctx=ctx)


def _old_with_links(cat, job, blocked, spans, clear, box, limit, old, *, ctx):
    """The old engine ``old`` for ``job`` after its machine-to-machine links (``_direct_rest``):
    the links, then the belt for the ends they leave apart. -> (plan, how)."""
    grid = _Bounded(blocked, box, spans, ctx=ctx)
    got = _direct_rest(job, grid, set(job.ends()), ctx=ctx)
    if got is None:
        return old(cat, job, blocked, spans, clear, box, limit, ctx=ctx)
    direct, ridden, sub = got
    n = _direct_how(direct, ridden, job.shared)
    if sub is None:
        job.rode = ridden
        return direct, n
    taken = _tiles_of(direct)
    eng = _hub_search if sub.mode == "hub" else _tree_job
    plan, how = eng(cat, sub, set(blocked) | taken, spans, clear, box, limit, ctx=ctx)
    if plan is not None:
        job.rode = ridden
        return direct + plan, f"{n}, then {how}"
    return old(cat, job, blocked, spans, clear, box, limit, ctx=ctx)


#: 4.0 (PLAN-4.0 N, Rory 11-14: growth from the router itself): a plain net of several drivers
#: is one lane-state job; 5.0 (PLAN-ROUTER step 1): every plain belt net is (``_lanes_first``).
#: FK_LANE_HUB=0 routes them by the tile-state tree and hub alone (a measurement switch)
LANE_HUB = os.environ.get("FK_LANE_HUB", "1") != "0"


def _hub_lanes(cat, job, blocked, spans, clear, box, limit, *, ctx):
    """A net of several drivers and consumers: the lane search first, the hub search where it
    finds no route (``_lanes_first``). -> (plan, how)."""
    return _lanes_first(cat, job, blocked, spans, clear, box, limit, _hub_search, ctx=ctx)


def _tree_lanes(cat, job, blocked, spans, clear, box, limit, *, ctx):
    """A net of one driver belt or one consumer belt: the lane search first, the tile-state tree
    where it finds no route (``_lanes_first``). -> (plan, how)."""
    return _lanes_first(cat, job, blocked, spans, clear, box, limit, _tree_job, ctx=ctx)


def _no_tails(tree, net, used=()):
    """A lane tree less the belts past the last tile anything uses: a leaf no inserter picks
    from or drops on and no belt end goal ends at (a tap met at a leg's end whose hand picks a
    tile before it). The rule ``_serving_only`` keeps a committed route by, so a rebuild keeps
    this one as it stands. ``used``: more tiles in use (5.0 step 3: where the hands of a tree
    that stands pick and drop, by their own vectors)."""
    used = set(used)
    for e in tree.entities(net):
        if "inserter" in e["name"]:
            pd = armsmod.tiles(e["name"], int(e["direction"]), e,
                               (math.floor(e["x"]), math.floor(e["y"])))
            if pd is not None:
                used |= {tuple(pd[0]), tuple(pd[1])}
    t = tree.copy()
    while True:
        preds = t.preds()
        cut = [s for s in t.own() if s not in t.succ and s not in t.roots
               and not t.terminal.get(s, False) and (s[0], s[1]) not in used
               and preds.get(s) and all(t.succ.get(p, ("",))[0] in ("step", "side", "jump")
                                        for _h, p in preds[s])]
        if not cut:
            return t
        for s in cut:
            for _h, p in preds[s]:
                t.succ.pop(p, None)
            t.sink_at.pop(s, None)
            t.also = {i: a for i, a in t.also.items() if a != s}
            t.lanes.pop(s, None)
        t.touch()


def _lane_na(job, *, ctx):
    """Why a plain net is not a lane-state job yet (step 2 of PLAN-ROUTER's 5.0), or ""."""
    if job.drops:
        return "drills (job.drops)"
    if job.lanes:
        return "lane needs at fed tiles (job.lanes)"
    if job.parts:
        return "a pair (job.parts)"
    if steinermod.carry_on(ctx.costs):
        return "carry prices on"
    if not job.drivers():
        return "no driver"
    if not job.consumers():
        return "no consumer"
    return ""


def _one_tile(rect):
    return rect[2] - rect[0] == 1 and rect[3] - rect[1] == 1


def _lane_later(job, cat=None, *, ctx):
    """Why the old engine is asked as well as the lane search for this net, or "": a 1x1 end
    (a chest) with k > 1 hands, whose four sides are one tile each. The lane search lays a
    machine's hands a leg at a time and wraps a belt round it (5.0 step 2.3,
    ``lanesearch._fill``); what it still lacks there (step 5's rung 3, flow per branch):

    - into a chest the belt cannot wrap, the other hands want branches of their own, each with
      its share of the flow, and the search has no flow per branch;
    - out of a chest, the tile-state hub lays a tunnel under the chest itself, so the hands on
      its two sides drop onto one line (bench green_cell's ``cu``); the lane search has no
      tunnel into the tree, and its second drop takes a belt round the chest.

    The two plans are compared (``_lanes_first``): the one with more hands, then the cheaper.
    A chest that puts on more than one lane carries is the lane search's alone: it spreads the
    drops over both lanes (``LaneJob.cap``), which the hub does not."""
    if os.environ.get("FK_LANE_LATER", "1") == "0":       # a measurement switch
        return ""
    cap = _lane_cap(cat) if cat is not None else INF_RATE
    ends = [(k, r, "out") for k, r in job.sources] + [(k, r, "in") for k, r in job.taps]
    if any(side == "out" and _one_tile(rect) and ctx.taps.get((job.net, key), 1) > 1
           and ctx.need.get((job.net, key, "out"), 0.0) > cap + 1e-9 for key, rect, side in ends):
        return ""
    if any(_one_tile(rect) and ctx.taps.get((job.net, key), 1) > 1 for key, rect, _side in ends):
        return "k hands on a 1x1 chest (flow per branch, a tunnel under it: step 5)"
    return ""


def _plan_price(plan, *, ctx):
    """A plan's entities at the search's prices (turns apart): what two engines' plans of one
    net are compared by."""
    total = 0.0
    for e in plan or ():
        name = e["name"]
        if "inserter" in name:
            total += ctx.costs["long_tap"] if _REACH.get(name, 1) == 2 else ctx.costs["tap"]
        elif "underground" in name:
            total += ctx.costs["ug"] / 2
        elif "splitter" in name:
            total += ctx.costs["split"]
        else:
            total += ctx.costs["belt"]
    return total


def _hands_in(plan):
    return sum(1 for e in plan or () if "inserter" in e["name"])


def _lanes_first(cat, job, blocked, spans, clear, box, limit, old, *, ctx):
    """5.0 (PLAN-ROUTER step 1): a plain belt net is one lane-state job (``_lane_job``), every
    machine end with its hand options (step 2.3); where an end's options do not fit it lays
    what fits and says so. Where it finds no route the old engine ``old`` (the tile-state tree
    or hub) is tried. For a net with k > 1 hands on a 1x1 chest the old engine is asked too,
    and the plan with more hands, then the cheaper, is laid (``_lane_later``). A straight net
    (``NetJob.straight``, a stack cell's through belt) is searched straight first (5.0, D4:
    straight is a property of the net the search honours; the separate ``_straight`` layer is
    gone), then as any other net. -> (plan, how)."""
    if not LANE_HUB or _lane_na(job, ctx=ctx):
        return old(cat, job, blocked, spans, clear, box, limit, ctx=ctx)
    plain = old

    def old(cat, job, blocked, spans, clear, box, limit):
        # the old engine lays the belt after the search's machine-to-machine links
        return _old_with_links(cat, job, blocked, spans, clear, box, limit, plain, ctx=ctx)
    if job.straight:
        plan, why = _lane_job(cat, job, blocked, spans, box, limit, straight=True, ctx=ctx)
        if plan is not None:
            return plan, why
        if job.straight == STRAIGHT_NET:
            # 5.0 (D4): the source says straight, so no other shape is tried
            return None, (f"no straight route (net {job.net} straight)"
                          + (f": {why}" if why else ""))
    plan, why = _lane_job(cat, job, blocked, spans, box, limit, ctx=ctx)
    if plan is not None and not _lane_later(job, cat, ctx=ctx):
        return plan, why
    rode, short = list(getattr(job, "rode", ())), list(getattr(job, "short", ()))
    plan2, how = old(cat, job, blocked, spans, clear, box, limit)
    if plan is None:
        if plan2 is not None:
            return plan2, f"{how} (the lane search: {why})" if why else how
        return None, how
    if plan2 is not None and (-_hands_in(plan2), _plan_price(plan2, ctx=ctx)) < \
            (-_hands_in(plan), _plan_price(plan, ctx=ctx)):
        return plan2, how
    job.rode, job.short = rode, short
    return plan, why


def _later_on(job, laid, nets_on):
    """{machine key: [(net, side)]} the other belt nets on each of ``job``'s machines that
    have nothing laid yet (``laid``: the nets laid this run or standing; ``nets_on`` {machine:
    [(net, side)]}): the nets whose hands this one leaves tiles for (``_leave``)."""
    out = {}
    for key, _r in list(job.taps) + list(job.sources):
        rest = [(n, side) for n, side in nets_on.get(key, ()) if n != job.net and n not in laid]
        if rest:
            out[key] = rest
    return out


def _leave(cat, job, key, rect, *, ctx):
    """{1: near tiles, 2: far tiles} of machine ``key``'s rings that ``job``'s hands leave free
    (5.0 step 2.3c): what the cheapest hand option of every net on the machine not laid yet
    stands on (``job.later``). Arithmetic only, and only between nets on one machine: it stands
    in until negotiation (step 4) prices those tiles like any other."""
    near = far = 0
    for other, side in job.later.get(key, ()):
        opts = _end_options(cat, other, key, side, rect, ctx=ctx)[0]
        if ctx.ladder_of(other).hands.far.mode == "last":
            # that net's search lays short hands first: its cheapest set of short hands, where
            # it has one (the cheapest of all may be one long hand, which it would not lay)
            opts = [o for o in opts if not o.far()] or opts
        if opts:
            near += opts[0].near()
            far += opts[0].far()
        else:
            near += 1                     # no set meets its flow: one hand's tile at least
    return {1: near, 2: far} if near or far else {}


def _hands_text(hands):
    return " + ".join(f"{c} {n}" for n, c in sorted(dict(hands).items())) or "no hand"


def _short_lines(job, lj, tree, box, me=1):
    """The report words for the machine ends of ``tree`` no hand option was laid whole at
    (``LaneTree.short``, 5.0 step 2.3d): what the hands laid carry of the flow, the cheapest
    option that would have met it, and what stood on the machine's rings."""
    out = []
    for at, info in sorted(tree.short.items(), key=lambda kv: str(kv[0])):
        if isinstance(at, int):
            end, name, word = lj.goals[at], lj.goals[at].name, "gets"
        else:
            end, name, word = lj.puts[at], at, "puts on"
        if end.options is None:
            continue
        best = min(end.options, key=lambda o: o.price) if end.options else None
        flow = f" of {end.flow:.2f}/s" if end.flow else ""
        text = (f"{name} {word} {info['carried']:.2f}/s{flow} by {_hands_text(info['have'])}; "
                + (f"{_hands_text(best.hands)} would meet it" if best is not None else
                   "no set of the force's hands meets it on the machine's perimeter"))
        rings = info.get("rings")
        if rings:
            why = []
            for r, word2 in ((1, "near"), (2, "far")):
                free, own, taken = rings[r]
                out_box = [q for q in taken if not (box[0] <= q[0] < box[2]
                                                    and box[1] <= q[1] < box[3])] if box else []
                parts = []
                if own:
                    parts.append(f"{own} by this net's own belt and hands")
                if len(taken) - len(out_box):
                    parts.append(f"{len(taken) - len(out_box)} by the ground or other nets")
                if out_box:
                    parts.append(f"{len(out_box)} outside the unit's frame")
                if parts:
                    why.append(f"of its {free + own + len(taken)} {word2} tiles "
                               + ", ".join(parts))
            text += "; blocked: " + ("; ".join(why) if why else
                                     "no belt of the net reaches a free hand tile")
        elif info.get("why"):
            text += f"; blocked: the next hand {info['why']}"
        out.append(text)
    return out


def _lane_job(cat, job, blocked, spans, box, limit, fit=False, straight=False, both=False,
              direct=True, standing=None, *, ctx):
    """A plain belt net as one lane-state job (``fkcore.lanesearch``): the first driver's tree
    to every consumer, then every other driver attached to it where the search finds it
    cheapest, by the moves of the lane table (a side-load onto the tree, straight into an unfed
    root's back, a drop onto a tree belt), no splitter merging the drivers. A driver reaches a
    consumer the way its items really flow, so a later stage that adds a driver grows the same
    tree. One driver or many, one consumer or many (5.0: the tile-state tree's forward and
    reverse modes are this job too).

    5.0 step 2.3: every machine end goes in with its hand options (``_end_options``,
    ``fkcore.handopts``): an end is met when any one option's hands are laid, and which option,
    which tiles, the near or the far row, which side and which hand are the search's, priced.
    Nothing counts a machine's hands or names their type beforehand. Where no option fits, what
    fits is laid and the report says what it carries, the cheapest option that would have met
    the flow, and what stood in its way. The hands of the nets on the same machine that are
    not laid yet keep their tiles (``_leave``: taps and drops); where this net cannot route or
    meet an end otherwise it takes them and says so. A machine's drops spread over both lanes
    where one lane cannot take its flow (``LaneJob.cap``).

    The search runs once in the common case. A machine left short by short hands first
    (the hand settings' far row "last") whose options hold long hands is searched again with both
    rows priced in one search, and then with its ``FAR_TRIES`` cheapest options one at a time
    (the fill lays a set a leg at a time, and short hands laid early can stand where the set
    that fits wants long ones); each is kept where the ends lack less.

    ``fit``: not used any more (the hands that fit are laid in one pass). ``straight``: no turn
    (``LaneJob.straight``). ``both``: the belt carries the net on both lanes and every belt end
    wants both (a pair that comes in paired: the start holds both, so a side-load, which would
    squeeze them onto one lane, never meets an end). -> (plan entities, report text) or (None,
    why); "" when the net is not such a job (``_lane_na``). ``direct`` False: no machine-to-machine
    link is laid (a pair's member nets, ``_paired``: the links took the two nets as one).
    ``standing`` (5.0 step 3, ``lanesearch.Standing``): what stands of the net; the job's tree is
    seeded with it and the search lays only what the ends that do not stand in it need
    (``_grow_net``); the tree is left in ``job.grown``."""
    from . import lanesearch as ls
    if _lane_na(job, ctx=ctx):
        return None, ""
    job.short = []
    job.notes = []
    if fit:
        return None, ""
    net, me = job.net, 1
    hset = ctx.ladder_of(net).hands
    grid = _Bounded(blocked, box, spans, ctx=ctx)
    sources = list({key: (key, rect) for key, rect in job.sources}.values())
    need = (me, me) if both else (ls.ANY, ls.ANY)
    puts = {}
    kept = {key: _leave(cat, job, key, rect, ctx=ctx) for key, rect in list(job.taps) + sources}
    for key, rect in sources:
        opts, rates, prices, flow = _end_options(cat, net, key, "out", rect, ctx=ctx)
        puts[key] = ls.Put(opts, prices, rates, flow)
    took, all_opts = [], {}
    # the hands the settings allow (a type or the far row turned off is not laid at all)
    hands = tuple(h for h in ctx.hands[-1] if hset.allowed(h)) or ctx.hands[-1]

    def run(reserve, far_last=hset.far.mode == "last", only=None):
        goals = [ls.Fixed(f"g{i}", t, h, need, nets={me}) for i, (t, h) in enumerate(job.goals)]
        for key, rect in job.taps:
            opts, rates, prices, flow = _end_options(cat, net, key, "in", rect, ctx=ctx)
            if only and key in only:
                opts = [only[key]]
            names = tuple(sorted(rates, key=lambda n: _REACH.get(n, 1))) or hands
            goals.append(ls.Tap(key, rect, {me}, inserters=names, options=opts,
                                prices=prices, rates=rates, flow=flow,
                                leave=kept[key] if reserve else None))
            goals[-1].options_all = all_opts.setdefault(key, list(opts)) if not only else \
                all_opts[key]
        for key, put in puts.items():
            put.leave = dict(kept[key]) if reserve else {}
        lj = ls.LaneJob([net], {me: [(t, h, (me, me)) for t, h in job.starts]},
                        {me: sources}, goals, hands=hands, no_stub=True,
                        straight=straight, rounds=steinermod.IMPROVE, arms=ctx.arms,
                        link_k=_link_ks(job, ctx=ctx), shared=set(job.shared), direct=direct,
                        standing={me: standing} if standing else None,
                        puts=puts, cap=_lane_cap(cat), far_last=far_last)
        res = ls.route(grid, lj, costs=ctx.lane_costs, limit=limit)
        ok = not res.problems and len(res.trees[me].met()) == len(goals)
        return lj, res, ok

    def lacks(lj, res):
        """(ends left short, the items/s they lack) of a run that routed."""
        n, gap = 0, 0.0
        for k, info in res.trees[me].short.items():
            end = lj.goals[k] if isinstance(k, int) else lj.puts.get(k)
            n += 1
            gap += max(0.0, (getattr(end, "flow", None) or 0.0) - info.get("carried", 0.0))
        return n, round(gap, 6)

    reserve = any(kept.values())
    lj, res, ok = run(reserve)
    if reserve and (not ok or res.trees[me].short):
        # the tiles kept for the nets laid after it may be what it lacked: once more, taking
        # them, kept where that routes it or meets an end (an end that stays short either way
        # leaves the tiles: a few more hands there are not worth the other net's)
        lj2, res2, ok2 = run(False)
        if ok2 and (not ok or lacks(lj2, res2)[0] < lacks(lj, res)[0]):
            lj, res, ok = lj2, res2, ok2
            reserve = False
            took = sorted({f"{n} on {key}" for key in kept
                           for n, _side in job.later.get(key, ())})
    if ok and hset.far.mode == "last" and any(
            isinstance(k, int) and lj.goals[k].far_types() for k in res.trees[me].short):
        # short hands first left a machine short where a set with long hands is among its
        # options: once more with both rows priced in one search ("auto"), kept where the
        # ends lack less
        lj2, res2, ok2 = run(reserve, far_last=False)
        if ok2 and lacks(lj2, res2) < lacks(lj, res):
            lj, res, ok = lj2, res2, ok2
        # still short: the search fills a set a leg at a time and may have laid short hands
        # where the set that fits wants long ones. Each of the machine's cheapest options on
        # its own, until one is laid whole (``FAR_TRIES`` of them)
        for n in range(FAR_TRIES):
            left = [lj.goals[k] for k in res.trees[me].short if isinstance(k, int)]
            only = {g.name: g.options_all[n] for g in left if len(g.options_all) > n}
            if not only:
                break
            lj2, res2, ok2 = run(reserve, far_last=False, only=only)
            if ok2 and lacks(lj2, res2) < lacks(lj, res):
                for g in lj2.goals:
                    if getattr(g, "name", None) in only:      # the report names every option
                        g.options = list(all_opts[g.name])
                lj, res, ok = lj2, res2, ok2
    if not ok:
        met = res.trees[me].met()
        return None, "; ".join(res.problems[:3]) or \
            f"{len(lj.goals) - len(met)} consumers not reached"
    tree = _no_tails(res.trees[me], net, standing.used() if standing else ())
    job.grown = tree
    c = tree.counts()
    links = [ls.hand_plan(mv[:4]) for mv in tree.links]
    job.rode = list(tree.ridden)
    # the machines left short of hands (``_sink_short``)
    job.short = [lj.goals[k].name if isinstance(k, int) else k for k in tree.short]
    direct = _direct_how(links, tree.ridden, job.shared) if links or tree.ridden else ""
    if not tree.own() and not tree.taps and not tree.drops:
        return tree.entities(net), direct
    joins = {}
    for s, mv in tree.succ.items():
        if mv[0] == "side" and tree.roots.get(s, ((), ("",)))[1][0] != "stub":
            joins["side-loads"] = joins.get("side-loads", 0) + 1
    attached = sum(1 for _q, *_r in tree.drops) - len(
        [r for r in tree.roots.values() if r[1][0] == "drop"])
    if attached:
        joins["drops onto the tree"] = attached
    said = ", ".join(f"{n} {w}" for w, n in joins.items())
    ins = len(tree.taps) + len(tree.drops)
    text = (f"{c['belts']} belts, {c['undergrounds']} underground ends, {c['splitters']} splitters"
            + (f", {ins} inserters" if ins else "")
            + f", lane search ({job.drivers()} drivers on one tree" + (f": {said}" if said else "")
            + (", straight" if straight else "") + ")")
    # what the report says past the counts; a growth's report says the same (``_grow_net``)
    job.notes = [f"short: {line}" for line in _short_lines(job, lj, tree, box)]
    if took:
        job.notes.append(f"took the tiles kept for {', '.join(took)}")
    text += "".join(f"; {n}" for n in job.notes)
    return tree.entities(net), (f"{direct}, then {text}" if direct else text)


def _hub_search(cat, job, blocked, spans, clear, box, limit, tap=TapSink, *, ctx):
    """The hub search proper: a trunk from every driver, split to every consumer. ``tap``: the
    driver machines' sink kind (2.1 m2m: on the left lane). Runs in fkroute when it can (sinks it
    knows, m2m's LeftTap included since PLAN-4.0 K4, int tiles; K3), else in Python
    (``_hub_search_py``); FK_NATIVE=check runs both and raises if the plans differ."""
    grid = _Bounded(blocked, box, spans, ctx=ctx)
    got = _hub_search_native(cat, job, grid, blocked, spans, clear, box, limit, tap, ctx=ctx)
    if got is not _UNSUPPORTED:
        if os.environ.get("FK_NATIVE") == "check":
            py = _hub_search_py(cat, job, grid, blocked, spans, clear, box, limit, tap, ctx=ctx)
            if py != got:
                raise AssertionError(f"fkroute.hub_search differs from _hub_search_py: {got!r} "
                                     f"!= {py!r}")
        return got
    return _hub_search_py(cat, job, grid, blocked, spans, clear, box, limit, tap, ctx=ctx)


def _hub_how(cr, cf, hub, f):
    taps = cr["taps"] + cf["taps"]
    return (f"{cr['belts'] + cf['belts']} belts, {cr['undergrounds'] + cf['undergrounds']} "
            f"underground ends, {cr['splitters']} merges, {cf['splitters']} splitters"
            + (f", {taps} inserters" if taps else "") + _carry_how(cr) + _carry_how(cf)
            + f", hub {hub[0]},{hub[1]} {'NESW'[f]}")


def _hub_search_py(cat, job, grid, blocked, spans, clear, box, limit, tap=TapSink, *, ctx):
    """The Python hub search: _hub_search's original, and its fallback."""
    cands = _hubs(grid, job)
    if not cands:
        return None, "no free tile is reached from every driver and consumer (no hub)"
    best, why, wins = None, None, 0
    for hub, f in cands:
        got = _hub_trees(cat, job, blocked, spans, clear, box, limit, hub, f, tap, ctx=ctx)
        if isinstance(got, str):
            why = why or f"hub {hub[0]},{hub[1]}: {got}"
            continue
        if best is None or got[0] < best[0][0] - 1e-9:
            best = (got, hub, f)
        wins += 1
        if wins >= _HUB_WINS:
            break
    if best is None:
        return None, f"none of {len(cands)} hubs routes; first: {why}"
    (_cost, plan, cr, cf), hub, f = best
    return plan, _hub_how(cr, cf, hub, f)


def _hub_search_native(cat, job, grid, blocked, spans, clear, box, limit, tap=TapSink, *, ctx):
    """_hub_search in the kernel: the candidates and, per candidate, the reversed and the forward
    tree over ``_grow_attempts``' sink lists, in one call (``fkroute.hub_search``); the winner's
    plan entities and counts come back (PLAN-4.0 K5: no Tree is rebuilt here), or the first
    failure's problems. ``tap``: the driver machines' sink kind. _UNSUPPORTED where the kernel
    can't: no kernel, a sink it does not know, a tile that is no int."""
    if not steinermod.native_on() or steinermod.carry_on(ctx.costs):
        return _UNSUPPORTED
    ng = _native_box_grid(grid)
    if ng is None:
        return _UNSUPPORTED
    ends, near_d, near_c = _hub_near(grid, job)
    nd = [_int_tiles(s) for s in near_d]
    nc = [_int_tiles(s) for s in near_c]
    ne, nclear = _int_tiles(ends), _int_tiles(clear)
    if ne is None or nclear is None or any(s is None for s in nd + nc):
        return _UNSUPPORTED
    ratt = _grow_attempts(_driver_sinks(job), job.sources, sources=True, tap=tap, drops=job.drops,
                          net=job.net, ctx=ctx)
    fatt = _grow_attempts(_consumer_sinks(job), job.taps, net=job.net, ctx=ctx)
    ins = steinermod._Inserters(ctx.costs)
    try:
        rspec = [steinermod._grow_specs(sinks, ins) for sinks in ratt]
        fspec = [steinermod._grow_specs(sinks, ins) for sinks in fatt]
        if any(sp is None for sp in rspec + fspec):
            return _UNSUPPORTED
        best, fail, n = steinermod._native.hub_search(
            ng, nd, nc, ne, _HUBS, nclear, [s for s, _n in rspec], [nm for _s, nm in rspec],
            [s for s, _n in fspec], [nm for _s, nm in fspec], ins.rows,
            steinermod._native_costs(ctx.costs), steinermod.IMPROVE, int(limit), _HUB_WINS, net=str(job.net))
    except (TypeError, OverflowError):
        return _UNSUPPORTED
    if n == 0:
        return None, "no free tile is reached from every driver and consumer (no hub)"
    if best is None:
        hub, f, side, problems = fail
        why = ("drivers: " if side == 0 else "consumers: ") + "; ".join(problems[:2])
        return None, f"none of {n} hubs routes; first: hub {hub[0]},{hub[1]}: {why}"
    hub, f, _ri, rplan, rc, _fi, fplan, fc = best
    counts = [dict(zip(steinermod._COUNTS, c)) for c in (rc, fc)]
    return rplan + fplan, _hub_how(counts[0], counts[1], tuple(hub), f)


# -- one net --------------------------------------------------------------------------------------
def _settle_leaves(cat, laid, ents, also=frozenset(), allow=frozenset()):
    """A tapped belt's last tile points on into whatever stands ahead: turn it (never back at its
    feed) where that is another net's belt, or one of the keys ``also`` (a patch's tapped branch:
    the standing route it branched from). ``allow``: keys it may point into on purpose (a joint: a bus
    port or a sealed module's port carrier, 2.0.36). -> the carriers, or None when no turn is clear."""
    occ = {}
    for e in ents:
        if _is_belt(cat, e):
            for t in fkpmod.tiles_of(cat, e):
                occ[t] = e
    mine = {}
    for e in laid:
        for t in fkpmod.tiles_of(cat, e):
            mine[t] = e
    out = []
    for e in laid:
        h = _heading(e)
        if e.name != "transport-belt" or h is None:
            out.append(e)
            continue
        (tx, ty), = fkpmod.tiles_of(cat, e)

        def bad(d):
            ahead = (tx + _DX[d], ty + _DY[d])
            o = occ.get(ahead)
            if ((tx, ty), ahead) in allow:        # across a sealed module's port (2.0.48)
                return False
            return o is not None and o.key not in allow and (o.net != e.net or o.key in also)

        if not bad(h):
            out.append(e)
            continue
        behind = (tx - _DX[h], ty - _DY[h])
        turns = [d for d in ((h + 1) % 4, (h + 3) % 4) if not bad(d)
                 and (tx + _DX[d], ty + _DY[d]) not in mine]
        if behind not in mine or not turns:
            return None
        out.append(fkpmod.Entity(e.key, e.name, e.x, e.y, turns[0] * 4, dict(e.attrs)))
    return out


# -- one net on both lanes (2.0.54) ----------------------------------------------------------------
def _lane_cap(cat):
    from .lanes import lane_rate
    return lane_rate(cat, "transport-belt")


def _flow(flat, fn):
    """What a net carries at full speed: what its drivers make of its items, or what its consumers
    take where that is less. A sink without a rate (a chest) takes what one fast inserter hands
    it: a mall's products into one chest are one inserter's worth, whatever the makers make."""
    from .lanes import inserter_rate
    made = sum(flat.machines[k].makes.get(i, 0.0) for k, i in fn.drivers)
    taken, sinks = 0.0, set()
    for k, i in fn.consumers:
        m = flat.machines[k]
        if i in m.needs:
            taken += m.needs[i]
        elif m.drain is not None:
            taken += m.drain
        elif m.extra.get("port"):
            taken = float("inf")              # a bus's load or mouth: a whole belt end
        else:
            sinks.add(k)
    taken += len(sinks) * inserter_rate("fast-inserter")
    return min(made, taken)


def _driver_rate(flat, fn, entry, path):
    """What one driver end of a net puts on it: a machine's own product, or every machine of the
    instance whose belt starts there."""
    items = set(fn.items)
    if isinstance(entry[0], str):                         # a machine driver: (key, rect)
        m = flat.machines.get(entry[0])
        return sum(r for i, r in (m.makes.items() if m else ()) if i in items)
    keys = flat.insts[path].machines if path in flat.insts else ()
    total = sum(r for k in keys if k in flat.machines
                for i, r in flat.machines[k].makes.items() if i in items)
    piece = getattr(flat, "_balancers", {}).get(path)
    # 4.0.35: one output belt of a Balancer puts on its share, not the piece's whole
    return total / piece[0] if piece else total


def _mark_m2m(flat, cat, js, *, ctx):
    """2.1 ``route --m2m``: a net with two or more drivers and two or more consumers whose flow
    is above one lane, or whose ``width`` above 2 asks for that many lanes, is laid by
    ``fkcore.m2m`` (its job's ``m2m``: what each end puts on and takes). Not a lane pair, a
    pinned lane or a fluid."""
    from . import m2m as m2mmod
    cap = _lane_cap(cat)
    for net, job in js.items():
        fn = flat.nets.get(net)
        if fn is None or job.parts or job.fluid or job.skip or net in getattr(flat, "lane_of", {}) \
                or fn.lane is not None or job.drivers() < 2 or job.consumers() < 2:
            continue
        if fn.width > 2 or _flow(flat, fn) > cap + 1e-9:
            job.m2m = m2mmod.spec_of(flat, cat, fn, job, cap)
            job.m2m["both"] = ctx.m2m != "left"


def _widen(flat, cat, js):
    """A net on both lanes of its belt (``width 2``, or a flow above one lane) with two or more
    drivers: its job is a pair of itself (``fkcore.pairs``, one lane-state job since PLAN-4.0 N3):
    every driver attached to one tree wherever the search finds it cheapest, the goal the net on
    both lanes at every consumer (Rory, 2026-10-28: the router picks the grouping; nothing
    prescribes it). 2.0.54 split the drivers in two groups by rate (``_halves``); the search
    needs no groups."""
    cap = _lane_cap(cat)
    for net, job in list(js.items()):
        fn = flat.nets.get(net)
        if fn is None or job.parts or job.fluid or job.skip or not job.drivers() or \
                not job.consumers() or net in getattr(flat, "lane_of", {}) or fn.width > 2 \
                or job.m2m is not None:
            continue          # 2.1: a wide net (width above 2) is a ribbon (fkcore.ribbons)
        pin = fn.lane if fn.width < 2 else None
        if pin is None and (job.drivers() < 2 or
                            fn.width < 2 and _flow(flat, fn) <= cap + 1e-9):
            continue
        # every driver in one part: `lane L` (2.0.54) ends on that lane, a wide net on both;
        # each driver's flow goes with it, so the search fills one lane, then the other
        every = [entry for entry, _path in job.drv]
        halves = ([], every) if pin == "R" else (every, [])
        # a wide net balances its drivers' flow over both lanes; a pin puts it all on one, by a
        # stub (the search lays no stub on a net that balances its flow)
        rates = {(entry[0] if isinstance(entry[0], str) else tuple(entry[0])):
                 _driver_rate(flat, fn, entry, path) for entry, path in job.drv} \
            if pin is None else {}
        parts = []
        its = job.items or (tuple(flat.nets[net].items) if net in flat.nets else ())
        for side, group in zip("lr", halves):
            part = NetJob(f"{net}.{side}", items=its)    # 53-lanetrace: the pair judge's items
            for entry in group:
                (part.sources if isinstance(entry[0], str) else part.starts).append(entry)
                if isinstance(entry[0], str) and entry[0] in job.drops:
                    part.drops[entry[0]] = job.drops[entry[0]]
            parts.append(part)
        both = NetJob(net, goals=list(job.goals), taps=list(job.taps), owners=list(job.owners),
                      items=its)
        wide = NetJob(net, starts=list(job.starts), goals=list(job.goals), taps=list(job.taps),
                      sources=list(job.sources), drops=dict(job.drops), owners=list(job.owners),
                      anchors=dict(job.anchors), parts=(parts[0], parts[1], both),
                      wide=pin is None, pin=pin, drv=list(job.drv), items=its, rates=rates)
        js[net] = wide


def _near_box(job, box, margin=None):
    """The box a net is searched in first (2.0.45): its own ends and machines plus ``_NEAR``
    tiles and a quarter of their extent, inside ``box``. None when that is ``box`` already.

    Rory, 2026-10-26: "we should be routing a lot of independent small connections so done one at
    a time ideally it would be just as fast as what we typically have." The hub search ranks every
    free tile of its box by belt distance from each end, so a short net in a map-sized frame paid
    for the whole frame: 33 nets took 0.9 s packed and 6.9 s spread over 265x178."""
    xs, ys = [], []
    for j in (job,) + tuple(job.parts or ()):
        for t in j.ends():
            xs.append(t[0])
            ys.append(t[1])
        for _k, r in list(j.sources) + list(j.taps):
            xs += [r[0], r[2] - 1]
            ys += [r[1], r[3] - 1]
    if not xs:
        return None
    m = (_NEAR if margin is None else margin) + max(max(xs) - min(xs), max(ys) - min(ys)) // 4
    near = (max(box[0], min(xs) - m), max(box[1], min(ys) - m),
            min(box[2], max(xs) + 1 + m), min(box[3], max(ys) + 1 + m))
    return None if near == tuple(box) else near


#: 2.1.26: what a search box may cost, in tile visits: its area times the walks the search floods
#: (``_seeds_of``). The 20261030-2352 world's coal (a pair net, dozens of drills and furnaces)
#: failed near its ends in ~1 s, then flooded the whole 1554x1246 frame once per end (28 ends,
#: 54M visits) for ~250 s, in every pass, and failed there too. ~0.2M visits/s: 3M is ~15 s.
WALK_BUDGET = 3_000_000


def _seeds_of(job):
    """How many walks a search of ``job`` floods: one per end, source and tap, its parts' too."""
    n = 0
    for j in (job,) + tuple(job.parts or ()):
        n += len(j.ends()) + len(j.sources) + len(j.taps)
    return max(n, 1)


def _area(b):
    return max(b[2] - b[0], 0) * max(b[3] - b[1], 0)


def _ladder(near, box):
    """The boxes after ``near``: each twice as wide and tall about the same middle, inside
    ``box``, the last ``box`` itself."""
    out, b = [], near
    while tuple(b) != tuple(box):
        w, h = b[2] - b[0], b[3] - b[1]
        b = (max(box[0], b[0] - (w + 1) // 2), max(box[1], b[1] - (h + 1) // 2),
             min(box[2], b[2] + (w + 1) // 2), min(box[3], b[3] + (h + 1) // 2))
        out.append(b)
    return out


def _search_box(job, box):
    """The widest box ``_route_one`` searches ``job`` in, inside ``box``."""
    near = _near_box(job, box)
    seeds = _seeds_of(job)
    if near is None or seeds * _area(box) <= WALK_BUDGET:
        return tuple(box)
    last = near
    for b in _ladder(near, box):
        if seeds * _area(b) > WALK_BUDGET:
            break
        last = b
    return tuple(last)


def _ground_key(cat, job, ents, box, terrain, avoid, extra, whole=False, *, ctx):
    """What a search of ``job`` in ``box`` sees, as one hash: its ends, and every entity, terrain
    tile and claimed tile in the widest box it searches (``_search_box``; ``whole``: all of
    ``box``, as the fluid router searches). The same key, the same answer (3.0: a net that failed
    is not searched again)."""
    x0, y0, x1, y1 = tuple(box) if whole else _search_box(job, box)

    def inside(t):
        return x0 <= t[0] < x1 and y0 <= t[1] < y1
    items = []
    for e in ents:
        if x0 - 6 <= e.x < x1 + 6 and y0 - 6 <= e.y < y1 + 6 \
                and any(inside(t) for t in fkpmod.tiles_of(cat, e)):
            items.append((e.name, e.x, e.y, e.dir, str(e.attrs.get("net", "")), e.owner))
    prices = price_part(ctx=ctx)                # route --cost: () at the default prices
    text = repr((MEMO_VERSION, (x0, y0, x1, y1), job.signature(), sorted(job.ends()),
                 sorted(map(repr, job.taps)), sorted(map(repr, job.sources)), extra,
                 sorted(t for t in terrain if inside(t)), sorted(t for t in avoid if inside(t)),
                 sorted(items)) + ((prices,) if prices else ()))
    return hashlib.sha1(text.encode()).hexdigest()


def _route_one(cat, job, ents, frames, js, box, limit, terrain=(), avoid=(), spans=None,
               allow=frozenset(), promoted=frozenset(), soft=None, *, ctx):
    """One net's route in ``box``: first in its own neighbourhood (``_near_box``), then, if that
    fails, in the whole box, so bounding the search never loses a route the box allowed. 2.1.26:
    when the whole box would cost more than ``WALK_BUDGET``, in boxes twice as big in turn, as far
    as the budget allows; then it fails, saying how far it looked. ``promoted``: tiles freed for it
    (``_route_promoted``). ``soft``: {tile: extra cost} of the tiles only other nets' routes hold
    (``_negotiate``): its tree or hub may lay belts there, paying."""
    near = _near_box(job, box)
    seeds = _seeds_of(job)
    if near is None:
        boxes = [box]
    elif seeds * _area(box) <= WALK_BUDGET:
        boxes = [near, box]                       # as before 2.1.26: the same routes
    else:
        boxes = [near] + _ladder(near, box)
    got = how = None
    for k, b in enumerate(boxes):
        if k and seeds * _area(b) > WALK_BUDGET:
            last = boxes[k - 1]
            how = (f"{how}; not searched past {last[2] - last[0]}x{last[3] - last[1]} tiles: the next "
                   f"box ({b[2] - b[0]}x{b[3] - b[1]}, {seeds} ends to walk from) costs more than "
                   f"the route's walk budget")
            break
        got, how = _route_in(cat, job, ents, frames, js, b, limit, terrain, avoid, spans, allow,
                             promoted, soft, ctx=ctx)
        if got is not None:
            break
    if got is not None or not (job.wide or job.pin):
        return got, how
    # 2.0.54: no join routes, so the net goes on as one lane, the way it went before
    plain = NetJob(job.net, starts=list(job.starts), goals=list(job.goals), taps=list(job.taps),
                   sources=list(job.sources), drops=dict(job.drops), owners=list(job.owners), anchors=dict(job.anchors))
    got, text = _route_one(cat, plain, ents, frames, js, box, limit, terrain, avoid, spans, allow,
                           promoted, soft, ctx=ctx)
    if got is None:
        return None, how
    what = "both lanes" if job.wide else f"lane {job.pin}"
    return got, f"{text}; one lane: no join for {what} routes ({how})"


def _seed_ends(cat, seed):
    """A seed's ways in and out: ([(tile, heading)] a piece ends on, [(tile, heading)] a piece
    starts on). A way in is the tile behind a seed carrier that no seed carrier fills (the
    piece's last belt stands there, facing in); a way out is the tile one points into."""
    tiles = set()
    for e in seed:
        tiles |= set(fkpmod.tiles_of(cat, e))
    ins, outs = [], []
    for e in seed:
        h = _heading(e)
        ug = e.attrs.get("ug")
        for tx, ty in fkpmod.tiles_of(cat, e):
            back, front = (tx - _DX[h], ty - _DY[h]), (tx + _DX[h], ty + _DY[h])
            if ug != "out" and back not in tiles:
                ins.append((back, h))
            if ug != "in" and front not in tiles:
                outs.append((front, h))
    return ins, outs


def _route_seeded(cat, job, ents, frames, js, box, limit, terrain, avoid, seed,
                  allow=frozenset(), *, ctx):
    """3.0 ``fk seed NET``: one net laid through carriers the player pinned (a splitter, a belt,
    a short run), the rest of it the router's (Rory, 2026-11-01: "a manual way to just pin the
    splitter in"). Each driver goes to the seed's nearest way in, each consumer comes from its
    nearest way out, a piece of the router's own search each, laid on the seed and the pieces
    before it. -> (carriers, report text) or (None, reason).

    3.0 (the walker's blueprints): a seed may hold inserters too. One that picks from a machine
    and drops on a seed belt feeds it from that driver, one that picks from a seed belt and drops
    into a machine feeds that consumer, so the router lays no hand of its own for them."""
    if job.parts or job.m2m is not None or job.fluid:
        return None, "a seed takes a net on one belt (not a lane pair, an m2m net or a pipe)"
    hands = [e for e in seed if cat.has_entity(e.name) and cat.kind(e.name) == "inserter"
             and _heading(e) is not None]
    for e in seed:
        if e not in hands and (not _is_belt(cat, e) or _heading(e) is None):
            return None, f"seed {e.key} ({e.name}) is no belt, underground, splitter or inserter"
    belts = [fkpmod.Entity(e.key, e.name, e.x, e.y, e.dir, dict(e.attrs, net=job.net))
             for e in seed if e not in hands]
    if not belts:
        return None, "a seed of inserters alone has no belt for them to stand on"
    hands = [fkpmod.Entity(e.key, e.name, e.x, e.y, e.dir, dict(e.attrs, net=job.net))
             for e in hands]
    seed = belts + hands
    on = {t for e in belts for t in fkpmod.tiles_of(cat, e)}
    reach = []                                          # (pickup tile, drop tile) per hand
    for e in hands:
        (tile,) = fkpmod.tiles_of(cat, e)
        reach.append(armsmod.tiles(e.name, e.dir, e.attrs, tile))

    def inside(t, rect):
        return rect[0] <= t[0] < rect[2] and rect[1] <= t[1] < rect[3]
    sources = [m for m in job.sources
               if not any(inside(p, m[1]) and d in on for p, d in reach)]
    taps = [m for m in job.taps if not any(p in on and inside(d, m[1]) for p, d in reach)]
    ins, outs = _seed_ends(cat, belts)
    if not ins or not outs:
        return None, f"the seed has no way {'in' if not ins else 'out'}: every end of it is " \
                     "another of its carriers"

    def mid(rect):
        return ((rect[0] + rect[2]) // 2, (rect[1] + rect[3]) // 2)

    def share(ends, belts, machines):
        """Each end (a belt's tile, a machine's middle) to the seed's nearest way; then, while a
        way has none and another has two or more, the one of those nearest the empty way moves
        to it: a splitter's two outputs both get consumers. -> [(belts, machines)] per way."""
        items = [(t, ("b", b)) for b in belts for t in [b[0]]] + \
                [(mid(m[1]), ("m", m)) for m in machines]

        def d(t, k):
            return abs(ends[k][0][0] - t[0]) + abs(ends[k][0][1] - t[1])
        to = [min(range(len(ends)), key=lambda k, t=t: d(t, k)) for t, _x in items]
        while True:
            empty = [k for k in range(len(ends)) if k not in to]
            crowded = {k for k in to if to.count(k) > 1}
            if not empty or not crowded:
                break
            i = min((i for i, k in enumerate(to) if k in crowded),
                    key=lambda i: d(items[i][0], empty[0]))
            to[i] = empty[0]
        got = [([], []) for _ in ends]
        for (_t, (kind, x)), k in zip(items, to):
            got[k][0 if kind == "b" else 1].append(x)
        return got

    into = share(ins, job.starts, sources)              # per way in: (starts, sources)
    out_of = share(outs, job.goals, taps)               # per way out: (goals, taps)
    laid, words = list(seed), [f"your seed, {len(seed)} carriers"]
    for k, (starts, sources) in enumerate(into):
        if not starts and not sources:
            continue
        piece = NetJob(job.net, starts=starts, sources=sources, drops=dict(job.drops), goals=[ins[k]],
                       owners=list(job.owners), anchors=dict(job.anchors))
        got, why = _route_one(cat, piece, list(ents) + laid, frames, js, box, limit, terrain,
                              avoid, allow=allow, ctx=ctx)
        t = ins[k][0]
        if got is None:
            return None, f"no way from its drivers into the seed at {t[0]},{t[1]}: {why}"
        laid += got
        words.append(f"{len(got)} carriers into it at {t[0]},{t[1]}")
    for k, (goals, taps) in enumerate(out_of):
        if not goals and not taps:
            continue
        piece = NetJob(job.net, starts=[outs[k]], goals=goals, taps=taps,
                       owners=list(job.owners), anchors=dict(job.anchors))
        got, why = _route_one(cat, piece, list(ents) + laid, frames, js, box, limit, terrain,
                              avoid, allow=allow, ctx=ctx)
        t = outs[k][0]
        if got is None:
            return None, f"no way out of the seed at {t[0]},{t[1]} to its consumers: {why}"
        laid += got
        words.append(f"{len(got)} carriers out of it at {t[0]},{t[1]}")
    used = {e.key for e in seed}
    count, out = {}, list(seed)
    for e in laid[len(seed):]:                # the pieces' keys: b0, b1, ... past the seed's
        letter = e.key.rsplit("/", 1)[1][0]
        while True:
            key = f"~{job.net}/{letter}{count.get(letter, 0)}"
            count[letter] = count.get(letter, 0) + 1
            if key not in used:
                break
        used.add(key)
        out.append(fkpmod.Entity(key, e.name, e.x, e.y, e.dir, dict(e.attrs)))
    return out, "through " + "; ".join(words)


def try_route(flat, lay, cat, a, b, bounds=None, margin=4, blocked=(), limit=60000, *, ctx=None):
    """3.0 ``route --try A:B``, the question mode: how a belt would run from tile ``a`` to tile
    ``b`` on ``lay`` as it stands, every heading tried at both ends; commits nothing.
    -> (carriers, report text) of the shortest, or (None, reasons). ``ctx``: the route's
    settings (``route_ctx``); none: the defaults."""
    ctx = ctx if ctx is not None else RouteCtx()
    js = jobs(flat, lay, cat, ctx=ctx)
    frames = set()
    for path, rec in lay.insts.items():
        if rec.kind in ("Literal", "Bus") or path not in flat.insts or path not in flat.sealed:
            continue                    # 5.0: only a sealed frame blocks (as _route_layout)
        frames |= frame_shape_of(flat, lay, path, cat).tiles()      # 41-hull: the frame's tiles
    w, h = lay.size or (0, 0)
    box = bounds or (0, 0, w + margin, h + margin)
    ents = list(lay.entities.values())
    terrain = frozenset(tuple(t) for t in blocked)
    best, whys = None, []
    for sh in range(4):
        for gh in range(4):
            job = NetJob("?try", starts=[(tuple(a), sh)], goals=[(tuple(b), gh)])
            got, how = _route_one(cat, job, ents, frames, dict(js, **{"?try": job}), box, limit,
                                  terrain, ctx=ctx)
            if got is None:
                if how not in whys:
                    whys.append(how)
            elif best is None or len(got) < len(best[0]):
                best = (got, how)
    if best is None:
        return None, "; ".join(whys[:3])
    return best


def _route_in(cat, job, ents, frames, js, box, limit, terrain=(), avoid=(), spans=None,
              allow=frozenset(), promoted=frozenset(), soft=None, *, ctx):
    net = job.net
    ents, frames = _clipped(ents, frames, box)
    if terrain:
        terrain = _clipped((), terrain, box)[1]
    if job.parts:
        left, right, pair = job.parts
        if not (list(pair.starts) or [s for s in left.starts if s in right.starts]):
            from . import pairs
            return pairs.route(cat, job, ents, frames, js, box, limit, terrain, avoid, spans,
                               allow, ctx=ctx)
        return _paired(cat, job, ents, frames, js, box, limit, terrain, avoid, spans, allow,
                       promoted, soft, ctx=ctx)
    blocked = (_ground(cat, ents, frames, js, net, terrain, box)
               | (set(avoid) - set(job.ends()))) - set(promoted)
    spans = _ug_spans(cat, ents) if spans is None else spans
    clear = _belt_tiles(cat, ents)
    # 5.0 (D4): a straight net (a stack cell's through belt: Rory, 2026-10-26, "every belt
    # routing as 3 belts in a row, no bends") is the lane search's to honour (``_lanes_first``);
    # one the lane search does not take (``_lane_na``, FK_LANE_HUB=0) gets 4.3.0's straight belt
    # first, as it did then
    if job.straight and (not LANE_HUB or _lane_na(job, ctx=ctx)):
        straight = _straight_belt(job, _Bounded(blocked, box, ctx=ctx), ctx=ctx)
        if straight is not None:
            laid = _settle_leaves(cat, _carriers(job, straight, net), ents, allow=allow)
            if laid is not None:
                return laid, f"a straight belt, {len(straight)} carriers"
    # negotiated: the tree or hub may lay belts on what only other nets' routes hold, paying (a
    # tile its own ground blocks stays blocked)
    if soft:
        soft = {t: c for t, c in soft.items() if t not in blocked}
    soft_blocked = blocked

    def search(ctx):
        if job.m2m is not None:
            from . import m2m as m2mmod
            return m2mmod.route(cat, job, blocked, spans, clear, box, limit, ents, ctx=ctx)
        sctx = ctx.softened(soft)
        if job.mode == "hub":
            return _hub_job(cat, job, soft_blocked, spans, clear, box, limit, ctx=sctx)
        return _tree_lanes(cat, job, soft_blocked, spans, clear, box, limit, ctx=sctx)
    plan, how = search(ctx)
    if plan is None and ctx.costs.get("ug_open"):
        # route --cost: a trunk of tunnels over open ground has no belt tile to split from, so a
        # consumer further along its line is not reached (redgreen's iron at belt=2); searched
        # again at the same prices with tunnels only under what stands
        plan, how2 = search(ctx.priced(ug_open=False))
        how = f"{how2}; tunnels under what stands only (with open-ground ones: {how})" \
            if plan is not None else how
    if plan is None:
        # 2.0.48: a belt that runs straight through, every machine handing on or off it by one
        # inserter (a stack cell's through belt: no room for a tree's turns or hub); 4.3.0's
        # last resort, kept until every such net is a lane job
        straight = _straight_belt(job, _Bounded(blocked, box, ctx=ctx), ctx=ctx)
        if straight is not None:
            plan, how = straight, f"a straight belt, {len(straight)} carriers"
    if plan is None:
        return None, how
    laid = _settle_leaves(cat, _carriers(job, plan, net), ents, allow=allow)
    if laid is None:
        return None, "a tapped belt's last tile points into another net's belt"
    return laid, how


_BELT_NAMES = ("transport-belt", "underground-belt", "splitter")
_UG_REACH = 5        # a yellow underground's exit at most 5 tiles from its entrance


def _straight_belt(job, grid, *, ctx):
    """A net laid as one straight belt from its one start to its one goal, and one inserter for
    each machine on it (k where the sizing asks and they fit), taking from the belt into a
    consumer or dropping from a driver onto it (2.0.48, Rory 2026-10-26: "it should be possible
    to do it with every belt routing as 3 belts in a row, no bends or undergrounds"). Kept from
    4.3.0 for the nets the lane search does not take yet (``_lane_na``: carry prices, drills, a
    pair of those) and as the last resort of a one-start one-goal net, until PLAN-ROUTER step
    2.4 makes those lane jobs. -> plan entities, or None when the two ends do not line up, a
    tile is taken or a machine finds no inserter tile."""
    from . import lanesearch as ls
    if len(job.starts) != 1 or len(job.goals) != 1:
        return None
    (s, h), (g, gh) = job.starts[0], job.goals[0]
    if h != gh:
        return None
    tiles = [tuple(s)]
    while tiles[-1] != tuple(g):
        if len(tiles) > 64:
            return None
        tiles.append((tiles[-1][0] + _DX[h], tiles[-1][1] + _DY[h]))
    # a taken tile in the middle (a pinned pole, 2.0.49) is tunnelled under: an entrance on the
    # tile before it, an exit on the tile after, within an underground's reach
    ends = {tuple(s), tuple(g)}
    kind = {t: "belt" for t in tiles}
    i = 1
    while i < len(tiles) - 1:
        if not grid.blocked(tiles[i]) or tiles[i] in ends:
            i += 1
            continue
        j = i
        while j < len(tiles) - 1 and grid.blocked(tiles[j]) and tiles[j] not in ends:
            j += 1
        if j - (i - 1) > _UG_REACH or kind[tiles[i - 1]] != "belt":
            return None
        kind[tiles[i - 1]] = "in"
        kind[tiles[j]] = "out"
        for t in tiles[i:j]:
            kind[t] = None
        i = j + 1
    plan = []
    for x, y in tiles:
        k = kind[(x, y)]
        if k == "belt":
            plan.append({"name": "transport-belt", "x": x + 0.5, "y": y + 0.5, "direction": h * 4})
        elif k is not None:
            plan.append({"name": "underground-belt", "x": x + 0.5, "y": y + 0.5,
                         "direction": h * 4,
                         "belt_to_ground_type": "input" if k == "in" else "output"})
    laid = [t for t in tiles if kind[t] is not None]
    taken = set(tiles)

    def free(q):
        return q not in taken and not grid.blocked(q)
    for want, gives in ((job.taps, False), (job.sources, True)):
        for key, rect in want:
            k, n = ctx.taps.get((job.net, key), 1), 0
            for x, y in laid:
                belt = (x, y, x + 1, y + 1)
                got = None
                for hands in ctx.hands:     # the short hands first, a long one where only it fits
                    got = ls.hand_link(rect, belt, free, 1, hands, ctx.arms) if gives else \
                        ls.hand_link(belt, rect, free, 1, hands, ctx.arms)
                    if got:
                        break
                if got:
                    taken.add(got[0][0])
                    plan.append(ls.hand_plan(got[0]))
                    n += 1
                    if n >= k:
                        break
            if not n:
                return None
    return plan


def _paired(cat, job, ents, frames, js, box, limit, terrain, avoid, spans, allow,
            promoted=frozenset(), soft=None, *, ctx):
    """A pair whose two nets come in on one belt already (both start where a paired port's belt
    crosses into a stack cell, 2.0.48; a river's tap from its mouth port, 45-pairports): one
    lane job from that start, which holds both lanes (5.0, PLAN-ROUTER step 1: "a paired port
    is a start holding (A, B)"; ``_prejoined`` and its straight belt are gone). Straight first
    (a stack cell's through belt), then any way; every belt end wants both lanes, so no
    side-load squeezes them together. -> (carriers, report text) or (None, why)."""
    left, right, pair = job.parts
    net = job.net
    start = (list(pair.starts) or [s for s in left.starts if s in right.starts])[:1]

    def once(rows, key):
        seen, out = set(), []
        for r in rows:
            k = key(r)
            if k not in seen:
                seen.add(k)
                out.append(r)
        return out
    one = NetJob(net, starts=start,
                 goals=once(list(pair.goals) + list(left.goals) + list(right.goals),
                            lambda g: (tuple(g[0]), g[1])),
                 taps=once(list(pair.taps) + list(left.taps) + list(right.taps), lambda t: t[0]),
                 sources=once(list(left.sources) + list(right.sources), lambda s: s[0]),
                 drops={**left.drops, **right.drops}, owners=list(job.owners),
                 anchors=dict(job.anchors))
    blocked = (_ground(cat, ents, frames, js, net, terrain, box)
               | (set(avoid) - set(job.ends()))) - set(promoted)
    na = _lane_na(one, ctx=ctx)
    if na:
        return _paired_old(cat, job, one, ents, frames, js, box, limit, terrain, avoid, spans,
                           allow, promoted, soft, blocked, na, ctx=ctx)
    spans = _ug_spans(cat, ents) if spans is None else spans
    if soft:
        soft = {t: c for t, c in soft.items() if t not in blocked}
    plan, why = None, ""
    # no machine-to-machine links: the job holds both nets' ends as one, and a link from a
    # left driver into a right-only consumer would carry the wrong item
    sctx = ctx.softened(soft)
    for straight in (True, False):
        for fit in (False, True):
            plan, how = _lane_job(cat, one, blocked, spans, box, limit, fit=fit,
                                  straight=straight, both=True, direct=False, ctx=sctx)
            if plan is not None:
                break
            why = why or how
        if plan is not None:
            break
    if plan is None:
        return None, f"its two lanes come in paired, and no belt runs on from there: {why}"
    laid = _settle_leaves(cat, _carriers(job, plan, net), ents, allow=allow)
    if laid is None:
        return None, "a tapped belt's last tile points into another net's belt"
    for e in laid:
        if e.name not in _BELT_NAMES:
            e.attrs["net"] = fkpmod.hand_net(net)
    return laid, (f"{how}, both lanes (paired at its port)" if straight else
                  f"{how}; both lanes on one belt from its paired port")


def _paired_old(cat, job, one, ents, frames, js, box, limit, terrain, avoid, spans, allow,
                promoted, soft, blocked, na, *, ctx):
    """A paired pair the lane job does not take yet (``_lane_na``: carry prices, drills), laid
    as 4.3.0 laid it until PLAN-ROUTER step 2.4: one straight belt of both lanes past every
    machine (``_straight_belt``), else, with no machine on the way (45-pairports), one plain
    net from where it comes in (any belt keeps both lanes). -> (carriers, report text)."""
    net = job.net
    plan = _straight_belt(one, _Bounded(blocked, box, ctx=ctx), ctx=ctx)
    if plan is None and not (one.sources or one.taps or one.drops):
        plain = NetJob(net, starts=list(one.starts), goals=list(one.goals),
                       owners=list(job.owners), anchors=dict(job.anchors))
        got, how = _route_in(cat, plain, ents, frames, dict(js, **{net: plain}), box, limit,
                             terrain, avoid, spans, allow, promoted, soft, ctx=ctx)
        if got is not None:
            return got, (f"{how}; both lanes on one belt from its paired port, no machine on "
                         "the way")
    if plan is None:
        return None, (f"its two lanes come in paired, not a lane job yet ({na}), and no "
                      "straight belt runs on from there past every machine to its end")
    laid = _carriers(job, plan, net)
    for e in laid:
        if e.name not in _BELT_NAMES:
            e.attrs["net"] = fkpmod.hand_net(net)
    return laid, f"a straight belt of both lanes, {len(laid)} carriers (paired at its port)"


def _guarded(cat, job, ents, frames, js, box, limit, terrain, *, ctx):
    """Why a net failed, when the underground guard is the cause: without it the search routes,
    and its tunnels cover these tiles of other undergrounds on the same axis. None otherwise."""
    got, _how = _route_one(cat, job, ents, frames, js, box, limit, terrain,
                           spans={0: set(), 1: set()}, ctx=ctx)
    if got is None:
        return None
    mine, theirs = _ug_spans(cat, got), _ug_spans(cat, ents)
    hit = sorted((mine[0] & theirs[0]) | (mine[1] & theirs[1]))
    if not hit:
        return None
    return ("the only ways in tunnel past another underground on the same axis, which the game "
            "would pair wrong: " + " ".join(f"{x},{y}" for x, y in hit[:4]))


# -- the judge ------------------------------------------------------------------------------------
_ORDER_WHY = "its underground "      # _judge's ug-order reason: the one fault a route may keep
_LINE = ("transport-belt", "underground-belt", "splitter")    # what a straight net's line is of


def _turns(ents):
    """The headings of the belts, tunnels and splitters among ``ents``, when they are more than
    one: the route has a turn. A net the source declares straight (5.0, D4) has none, whoever
    laid its carriers (the search, a seed, a held or manual net file, an earlier build)."""
    dirs = sorted({e.dir for e in ents if e.dir is not None and e.name.endswith(_LINE)})
    return dirs if len(dirs) > 1 else []


def _bent_why(net, dirs):
    return (f"its route has a turn (net {net} straight): its belts run "
            f"{len(dirs)} ways ({', '.join(fkpmod.DIRS[d] for d in dirs)})")


def _overlaps(lay, cat, mine):
    """{net: (reason, tiles)} for the nets of ``mine`` (routed this run, in routing order) one
    of whose carriers stands on a tile another of this run's carriers holds: the later net's
    fault, or the net's own where it lays over itself."""
    order = {n: i for i, n in enumerate(mine)}
    taken, out = {}, {}
    for key, e in lay.entities.items():
        owner = key.rsplit("/", 1)[0]
        if not owner.startswith("~") or owner[1:] not in order:
            continue
        try:
            tiles = fkpmod.tiles_of(cat, e)
        except ValueError:
            continue
        for t in tiles:
            other = taken.get(t)
            if other is None:
                taken[t] = key
                continue
            if fkpmod.rails_share(e.name, lay.entities[other].name):
                continue
            a, b = owner[1:], other.rsplit("/", 1)[0][1:]
            blame = a if order[a] >= order[b] else b
            reason, at = out.setdefault(blame, (
                f"its route lays two carriers on one tile: {key} and {other} at {t[0]},{t[1]}",
                set()))
            at.add(t)
    return out


def _judge(flat, lay, cat, mine, js):
    """{net: (reason, tiles at fault)} for the nets in ``mine`` (routed this run, in routing
    order) whose route leaks, or leaves a pair of its placed ends apart, by ``fkcore.connect``. A
    SPILL between two routes is the later one's fault. A net the source declares straight
    (``STRAIGHT_NET``) whose route has a turn is at fault too, with no tile to go round."""
    rep = connectmod.connect(lay, cat, connectmod.endpoints(flat), _ports(flat), modes=False)
    g = rep.graph
    out = {}

    def route_net(key):
        owner = key.rsplit("/", 1)[0] if key in g.nodes else ""
        return owner[1:] if owner.startswith("~") and owner[1:] in mine else None

    for lk in rep.leaks:
        a, b = route_net(lk.src), route_net(lk.dst)
        blame = b if b is not None and (a is None or mine.index(b) > mine.index(a)) else a
        if blame is None:
            continue
        key = lk.dst if blame == b else lk.src
        _reason, tiles = out.setdefault(blame, (f"its route would SPILL: {lk.text}", set()))
        tiles |= set(g.nodes[key].tiles)
    # 4.0.34: two entrances (or exits) of one name facing each other within reach, ends between:
    # the game links them when it builds them first, and turns one round for good (ug-order).
    # The later route moves its end
    for a, b in g.order:
        na, nb = route_net(a), route_net(b)
        blame = nb if nb is not None and (na is None or mine.index(nb) > mine.index(na)) else na
        if blame is None:
            continue
        key = b if blame == nb else a
        other = a if key == b else b
        _reason, tiles = out.setdefault(blame, (
            f"{_ORDER_WHY}{key} faces {other} within reach, the same kind of end: built "
            f"before the ends between them, the two link and the game turns one round", set()))
        tiles |= set(g.nodes[key].tiles)
    # 5.0: two of this run's carriers on one tile (``fkp.invariants``' "already" line): connect
    # sees a gap there, or nothing, never the overlap, so it is judged here. The later route is
    # at fault, a route over itself its own
    for name, (reason, tiles) in _overlaps(lay, cat, mine).items():
        if name not in out:
            out[name] = (reason, tiles)
    line = {name: [] for name in mine if js[name].straight == STRAIGHT_NET and name not in out}
    if line:
        for e in lay.entities.values():
            if e.owner[1:] in line and e.owner.startswith("~"):
                line[e.owner[1:]].append(e)
        for name, ents in line.items():
            dirs = _turns(ents)
            if dirs:
                out[name] = (_bent_why(name, dirs), set())
    for name in mine:
        rs = [rep.nets[n] for n in fkpmod.net_names(name) if n in rep.nets]   # a pair: both
        if not rs or name in out:
            continue
        placed = set()
        for owner in js[name].owners:
            placed |= set(flat.insts[owner.rsplit(".", 1)[0]].machines)
        apart = [(d, c) for r in rs for d, c in r.unreached if d in placed and c in placed]
        alone = sorted({k for r in rs for k in r.unpaired if k.startswith(f"~{name}/")},
                       key=fkpmod.natural_key)
        if not apart and not alone:
            continue
        reason = f"its route does not connect {len(apart)} driver->consumer pairs"
        if alone:
            reason += f"; the game pairs no exit with {', '.join(alone[:4])}"
        tiles = set()
        for key in alone:
            tiles |= set(g.nodes[key].tiles)
        out[name] = (reason, tiles)
    return out


# -- patching a committed route (2.0) -------------------------------------------------------------
_BELTY = frozenset({"transport-belt", "splitter"})    # what a drop or a pickup patch meets
_HELD = _BELTY | {"underground-belt"}     # a standing route with one of these is held, not re-laid


def _placed(flat, job):
    """The machines of the instances the net's job has an end in (``_judge``'s pairs), and every
    port: a port end is always the router's to reach. 2.0.62 (the opus run's mall1/fe): without
    the ports, a net driven by a port had no drivers here, so a consumer added to it read as
    joined and the route was kept as laid, the new machine never fed."""
    out = set(getattr(flat, "ports", None) or ())
    for owner in job.owners:
        out |= set(flat.insts[owner.rsplit(".", 1)[0]].machines)
    return out


def _ends_of(flat, table, job, g, routed=True, net=None):
    """(drivers, consumers): the net's endpoint keys that stand in graph ``g``; ``routed``: only
    those of the instances the router lays the net to (a Literal's are laid by hand); ``net``: one
    member of a lane pair's job (its ends are the member's, the pair's name has none)."""
    drivers, consumers = table.get(net or job.net, ((), ()))
    if routed:
        # 54-presearch: ``_placed``'s test, with no copy of every port of the layout for each call
        # (thousands on the T6 flower, twice a net per judgement)
        ports = getattr(flat, "ports", None) or ()
        mine = set()
        for owner in job.owners:
            mine |= set(flat.insts[owner.rsplit(".", 1)[0]].machines)
        placed = lambda k: k in ports or k in mine
    else:
        placed = None
    pick = lambda ends: sorted({k for k, _i in ends if k in g.nodes
                                and (placed is None or placed(k))}, key=fkpmod.natural_key)
    return pick(drivers), pick(consumers)


def _flows(g, net, drivers, consumers):
    """({driver: what it reaches}, {consumer: what reaches it}) through ``net``'s carriers."""
    cons, drvs = set(consumers), set(drivers)
    return ({d: g.reach({d}, net, ends=cons) for d in drivers},
            {c: g.reach({c}, net, forward=False, ends=drvs) for c in consumers})


def _serving(g, net, drivers, consumers, keys):
    """The keys of ``keys`` (route carriers) on some path from a driver to a consumer."""
    fwd, bwd = _flows(g, net, drivers, consumers)
    up = set().union(*fwd.values())
    down = set().union(*bwd.values())
    return {k for k in keys if k in up and k in down}


def _trunk(g, net, ends, keys, names):
    """The keys of ``keys`` (route carriers) the drivers still feed when no consumer of the net
    is reached any more (each moved or went, 2.0.74: a chest moved a tile): its belts, and the
    hands that still drop on something. The patch branches the consumers off it where they
    stand now, instead of the net being laid again whole."""
    fwd, _bwd = _flows(g, net, *ends)
    reach = set().union(*fwd.values()) & set(keys)
    return {k for k in reach if names.get(k) in _HELD or g.succ.get(k)}


def _is_stub(e):
    """A lane pin's stub (2.0.54, ``fkcore.pairs``): one empty belt into the side of its join,
    keyed ``~<net>/z<k>``. It carries nothing and serves no end, and it is what makes the join a
    side-load: without it the belt into the join would be a turn, which keeps its lanes."""
    return e.key.rsplit("/", 1)[-1][:1] == "z"


def _pair(net):
    """A lane pair ``A|B`` (two nets on one belt, 2.0): judged, patched and trimmed by its two
    member nets, whose ends are the pair's (its own name has none)."""
    return len(fkpmod.net_names(net) or [net]) > 1


def _serving_only(flat, cat, job, ents, laid):
    """``laid`` less what serves no end (a tail past its last pickup): the rule a rebuild keeps a
    committed route by (``_patch_net``), so the next build keeps this one as it stands. A lane
    pair is served by its two members' ends, as ``_standing`` judges it (43-hierarchy: ridge's
    ``rx/steelE|rx/bka`` lost 9 of 298 carriers to the judge on its first rebuild, once)."""
    # 46-pairbox: the graph of what stands near the laid carriers, not of the whole layout (the
    # judge walks from the net's own ends, machines the carriers touch): on the T6 flower's 48000
    # entities each call took 1.8 s, and a tight column's group retry, which trims every pair it
    # re-lays, ran out of its 3 s budget where the core alone took 0.8
    if laid:
        xs = [e.x for e in laid]
        ys = [e.y for e in laid]
        box = (int(min(xs)) - _CLIP, int(min(ys)) - _CLIP, int(max(xs)) + _CLIP + 1,
               int(max(ys)) + _CLIP + 1)
        ents = _clipped(list(ents), (), box)[0]
    g = connectmod.graph(list(ents) + list(laid), cat, _ports(flat))
    table = connectmod.endpoints(flat)
    keys = {e.key for e in laid}
    keep = set()
    for m in fkpmod.net_names(job.net) or [job.net]:
        keep |= _serving(g, m, *_ends_of(flat, table, job, g, routed=False, net=m), keys)
    out = [e for e in laid if e.key in keep or _is_stub(e)]
    return out if out else laid


def tag_dnp(flat, lay, cat):
    """2.0.63, do not populate (Rory, 2026-10-29): mark ``dnp`` on what a build lays but never
    pastes. That is every entity of a DNP instance, and every route carrier that serves no live
    pair (a driver and a consumer, neither DNP), such as a branch to a DNP machine, its inserter,
    or a net whose ends are all DNP. The trunk a live pair shares with it stays. Each build tags
    afresh, so un-DNP'ing a piece builds it where it was laid. -> how many entities are DNP."""
    for e in lay.entities.values():
        e.attrs.pop("dnp", None)
    # 4.2.0: a Void's own chest is laid out and never built; its hand and route stay live
    voids = 0
    for e in lay.entities.values():
        if e.attrs.get("role") == "void":
            e.attrs["dnp"] = 1
            voids += 1
    if not getattr(flat, "dnp", None):
        return voids
    by_net, n = {}, voids
    for e in lay.entities.values():
        if e.owner.startswith("~"):
            by_net.setdefault(e.owner[1:], []).append(e)
        elif e.owner and flat.is_dnp(e.owner):
            e.attrs["dnp"] = 1
            n += 1
    table = connectmod.endpoints(flat)
    g = None
    for net, ents in sorted(by_net.items()):
        names = fkpmod.net_names(net) or [net]
        if all(flat.is_dnp(m) for m in names):
            dead = ents
        else:
            ends = {m: table.get(m, ((), ())) for m in names}
            if not any(flat.is_dnp(k) for d, c in ends.values() for k, _i in list(d) + list(c)):
                continue                             # no DNP end: all of it is live
            if g is None:
                g = connectmod.graph(list(lay.entities.values()), cat, _ports(flat))
            keys, serve = {e.key for e in ents}, set()
            fluid = any(cat.kind(e.name) in ("pipe", "pipe-to-ground", "pump") for e in ents)
            for m, (drivers, consumers) in ends.items():
                live_d = [k for k, _i in drivers if k in g.nodes and not flat.is_dnp(k)]
                live_c = [k for k, _i in consumers if k in g.nodes and not flat.is_dnp(k)]
                if not live_d or not live_c:
                    continue
                serve |= keys if fluid else _serving(g, m, live_d, live_c, keys)
            dead = [e for e in ents if e.key not in serve and not _is_stub(e)]
        for e in dead:
            e.attrs["dnp"] = 1
        n += len(dead)
    return n


def _common(sets):
    sets = list(sets)
    return set.intersection(*sets) if sets else set()


def _fresh_keys(laid, owner, used, prefix=""):
    """``laid`` keyed ``~<owner>/<prefix><letter><k>`` after every key in ``used``: a committed
    route's keys, taken-up ones too, never go to another carrier (the diff would read a moved
    belt). ``prefix``: a lane pair's part (``l``: its left net's own, ``r``: its right's)."""
    top = {}
    for k in used:
        m = re.fullmatch(r"([lr]?)([a-z])(\d+)", k.rsplit("/", 1)[1])
        if m:
            top[m[1], m[2]] = max(top.get((m[1], m[2]), -1), int(m[3]))
    out = []
    for e in laid:
        letter = e.key.rsplit("/", 1)[1][0]
        top[prefix, letter] = top.get((prefix, letter), -1) + 1
        out.append(fkpmod.Entity(f"~{owner}/{prefix}{letter}{top[prefix, letter]}", e.name,
                                 e.x, e.y, e.dir, dict(e.attrs)))
    return out


def _new_branch(grid, starts, sink, net, reverse, limit, *, ctx):
    """One branch from the standing route: one A* from every start state at once to ``sink``
    (grow()'s own step). -> (plan entities, the start it left from, path) or None."""
    probe = Tree(grid, (grid.box[0] - 9, grid.box[1] - 9, 0, 0), ctx.costs)   # empty: the search's ground
    probe.sink_terminal = {}
    got = _search(probe, starts, [sink], [0], limit)
    if got is None:
        return None
    path, how, _i, _cost = got
    t = Tree(grid, path[0], ctx.costs)
    t.sink_terminal = {}
    for a, b in zip(path, path[1:]):
        t.succ[a] = ("jump", b) if b[3] else ("step", b)
    t.sink_at[path[-1]] = 0
    if isinstance(sink, TapSink):
        taken = next((s[3] for s in starts if s[0] == path[0] and len(s) > 3), ())
        t.taps = sink.pick(path, probe, taken)   # the choice the search's goal test made
    t.touch()
    return t.entities([sink], net=net, reverse=reverse), how, path


def _branch_words(laid):
    """'12 belts, 2 underground ends, 1 inserter' for a new branch's carriers."""
    belts = sum(e.name == "transport-belt" for e in laid)
    ugs = sum(e.name == "underground-belt" for e in laid)
    ins = sum(e.name not in ("transport-belt", "underground-belt", "splitter") for e in laid)
    words = [f"{belts} belt{'s' if belts != 1 else ''}"]
    if ugs:
        words.append(f"{ugs} underground ends")
    if ins:
        words.append(f"{ins} inserter{'s' if ins != 1 else ''}")
    return ", ".join(words)


class _Cells:
    """54-presearch: entities (and port keys) by ``S``-tile cell, for ``_Near``."""
    S = 8

    def __init__(self):
        self.ents, self.ports = {}, {}

    @classmethod
    def of(cls, x, y):
        return (math.floor(x) // cls.S, math.floor(y) // cls.S)

    def add(self, ents):
        for e in ents:
            self.ents.setdefault(self.of(e.x, e.y), []).append(e)

    def add_port(self, key, pe):
        for t in {tuple(pe.src), tuple(pe.dst)}:
            self.ports.setdefault(self.of(*t), []).append(key)

    def __iter__(self):
        for ents in self.ents.values():
            yield from ents


class _Near:
    """54-presearch: the ground around one net, for the graphs its patch judges on. ``cells``: a
    ``_Cells`` of every entity that is or was on the ground, and of the port edges; ``live(e)``:
    e is on it now; ``fixed``: the points the net's graph must hold whatever its route is (its
    ends, the ground's carriers of its member nets, its ends' port edges); ``margin``: past the
    farthest any edge reaches (an underground's or a pipe-to-ground's max_distance, a big
    machine, a hand). The graph holds every entity within ``margin`` of one of those points or of
    the route's carriers (and some more: whole cells), so every edge at the net's own carriers and
    ends, and the via of each, is as the whole layout's graph has it. That graph is all
    ``_patch_net`` reads: each patched net built the graph of the whole layout (43,755 entities on
    the T6 flower) and judged every edge of it, 1.5 s a net, and a rebuild after a placement
    change patched 2,819 nets (4,200 s of a 4,603 s route step)."""

    def __init__(self, cat, flat, cells, live, fixed, margin):
        self.cat, self.flat, self.cells, self.live = cat, flat, cells, live
        self.k = margin // _Cells.S + 1       # cells within reach of a point's cell
        self.fixed = self._around({_Cells.of(x, y) for x, y in fixed})

    def _around(self, at):
        k = self.k
        return {(cx + i, cy + j) for cx, cy in at for i in range(-k, k + 1)
                for j in range(-k, k + 1)}

    def window(self, route):
        """The cells around ``route`` (carriers) and the fixed points, or None when there is
        nothing to centre them on."""
        got = self.fixed | self._around({_Cells.of(e.x, e.y) for e in route})
        return got or None

    def ports(self, cells):
        """The port edges with a tile in ``cells`` (all of them with no cells)."""
        every = _ports(self.flat)
        if cells is None:
            return every
        by = self.cells.ports
        return {k: every[k] for c in cells for k in by.get(c, ())}

    def graph(self, route, ground=None):
        """The carrier graph of the ground around ``route`` and ``route`` itself, with the ports
        whose edge is there (``ground``: the whole ground, a callable, for when no window can be
        had)."""
        cells = self.window(route)
        if cells is None:
            near = list(ground() if callable(ground) else ground or ())
            return connectmod.graph(near + list(route), self.cat, _ports(self.flat))
        live, by = self.live, self.cells.ents
        near = [e for c in cells for e in by.get(c, ()) if live(e)]
        return connectmod.graph(near + list(route), self.cat, self.ports(cells))


def _reach_margin(cat, names):
    """How far past a net's carriers its graph must reach (``_Near``): the longest underground or
    pipe-to-ground among ``names`` (and the plain ones a patch lays), plus a machine's half and a
    hand, at least ``_CLIP``."""
    reach = 0
    for name in set(names) | {"underground-belt", "pipe-to-ground"}:
        try:
            if cat.has_entity(name) and cat.kind(name) in ("underground-belt", "pipe-to-ground"):
                reach = max(reach, int(cat.entity(name).get("max_distance") or 10))
        except (KeyError, ValueError, TypeError):
            continue
    return max(_CLIP, reach + 8)


def _end_sides(belt):
    """[(side tile, heading from it into the end's belt)] of a belt end ``belt`` (the tile
    behind it, its heading): the two tiles beside the end's own belt."""
    (bx, by), h = belt
    tx, ty = bx + _DX[h], by + _DY[h]
    return [((tx + _DX[(h + s) % 4], ty + _DY[(h + s) % 4]), (h + s + 2) % 4) for s in (1, 3)]


class _Patch:
    """One net's patch in the making: its standing carriers, what it adds, and the ground. A lane
    pair (``A|B``, 2.0) is patched by its two member nets: each has its own drivers, consumers and
    reach, and a new carrier's ``net=`` says which lanes it carries."""

    def __init__(self, cat, flat, table, job, ents, kept, frames, js, box, limit, terrain, avoid,
                 g=None, near=None, *, ctx):
        self.cat, self.flat, self.table, self.job, self.net = cat, flat, table, job, job.net
        self.ctx = ctx
        self.members = fkpmod.net_names(job.net) or [job.net]
        # 54-presearch: ``ents`` may be a callable that builds the ground (a list) when a search
        # first needs it, and ``near`` a ``_Near``: the graph is then of what stands around the
        # net only (``_Near.graph``), and the ground's tile sets are worked out on first use, so a
        # patch that ends before any search never walks the whole layout
        self._ents = ents if callable(ents) else list(ents)
        self.kept, self.added, self.replaced = list(kept), [], []
        self.frames, self.js, self.box, self.limit = frames, js, box, limit
        self.terrain, self.avoid = terrain, set(avoid)
        self.near = near
        self.used = {e.key for e in kept}
        self.refresh(g)

    @property
    def ents(self):
        if callable(self._ents):
            self._ents = list(self._ents())
        return self._ents

    def refresh(self, g=None):
        """The graph, each member's ends and flows, and the ground with what stands now. ``g``:
        the graph of exactly what stands now, when the caller has it (2.1.30)."""
        cat = self.cat
        if g is None:
            if self.near is not None:
                g = self.near.graph(self.kept + self.added, lambda: self.ents)
            else:
                g = connectmod.graph(self.ents + self.kept + self.added, cat, _ports(self.flat))
        self.g = g
        self.ends, self.fwd, self.bwd = {}, {}, {}
        for m in self.members:
            self.ends[m] = _ends_of(self.flat, self.table, self.job, self.g, net=m)
            self.fwd[m], self.bwd[m] = _flows(self.g, m, *self.ends[m])
        for name in self._GROUND:
            self.__dict__.pop(name, None)            # worked out again on first use

    _GROUND = ("base", "fronts", "blocked", "spans", "clear")

    def __getattr__(self, name):
        # the search ground, worked out on first use (only for an attribute not set yet)
        if name in _Patch._GROUND:
            self._make_ground()
            return self.__dict__[name]
        raise AttributeError(name)

    def _make_ground(self):
        cat, net = self.cat, self.net
        allents = self.ents + self.kept + self.added
        ends = set(self.job.ends())
        self.base = (_ground(cat, allents, self.frames, self.js, net, self.terrain)
                     | (self.avoid - ends))
        self.fronts = {}
        for e in allents:
            if not _is_belt(cat, e) or e.attrs.get("ug") == "in" or _heading(e) is None:
                continue
            h = _heading(e)
            for tx, ty in fkpmod.tiles_of(cat, e):
                self.fronts.setdefault((tx + _DX[h], ty + _DY[h]), []).append(e.key)
        # a new belt never stands where any belt points, the net's own included (it would be fed)
        self.blocked = self.base | (set(self.fronts) - ends)
        self.spans = _ug_spans(cat, allents)
        self.clear = _belt_tiles(cat, allents)

    def route_keys(self):
        return {e.key for e in self.kept + self.added}

    def joints(self):
        """What a new branch's last belt may point into on purpose (``_settle_leaves``): a port's
        edge, and (4.0.33) the net's own joint ends, as the router's whole search allows them
        (``_route_layout``'s ``joints``): a Literal's named belt, a bus's load or mouth. Wren's
        trunk (the swarm, 11-25): a new consumer that is a standing belt (``c1.first``) found its
        branch and lost it here, its last belt "pointing into another net's belt": the patch
        answered "no branch from the standing route reaches c1.first" for every such end."""
        out = set(_crossings(self.flat))
        for m in self.members:
            for k in (k for side in self.table.get(m, ((), ())) for k in side):
                k = k[0] if isinstance(k, tuple) else k          # (machine, item) ends
                mach = self.flat.machines.get(k)
                if mach is not None and (mach.extra.get("belt_end")
                                         or mach.extra.get("port") in ("load", "mouth")):
                    out.add(k)
        return frozenset(out)

    def standing(self, m):
        """(member ``m``'s drivers that reach one of its consumers, its consumers one reaches)."""
        drivers, consumers = self.ends[m]
        cons = set(consumers)
        sd = [d for d in drivers if self.fwd[m][d] & cons]
        sc = [c for c in consumers if any(c in self.fwd[m][d] for d in drivers)]
        if not sd:              # every consumer moved or went: the drivers of the trunk (_trunk)
            mine = self.route_keys()
            sd = [d for d in drivers if self.fwd[m][d] & mine]
        return sd, sc

    def grid(self, target, reverse=False):
        """The ground of one new branch, and the tiles it may not start on: the net's other
        free end tiles too, so one new end's branch never takes another's tile (the router lays
        every end of a net in one search; a patch lays them one at a time)."""
        others = set(self.job.ends()) - {target}
        g = _Bounded(self.blocked | others, self.box, self.spans,
                     self.clear if reverse else None, ctx=self.ctx)
        return g, others

    def lay(self, laid, nets, replaced=()):
        """Add ``laid`` (plan carriers) carrying ``nets``: belts ``A|B`` for both lanes of a pair,
        inserters ``A+B``; keyed under the job, a pair member's own with its part's prefix."""
        net = "|".join(nets)
        for e in laid:
            lanes = self.cat.has_entity(e.name) and self.cat.kind(e.name) in fkpmod.LANE_TYPES
            e.attrs["net"] = net if lanes else fkpmod.hand_net(net)
        prefix = ""
        if len(self.members) > 1 and len(nets) == 1:
            prefix = "l" if nets[0] == self.members[0] else "r"
        laid = _fresh_keys(laid, self.net, self.used, prefix)
        self.used |= {e.key for e in laid}
        self.kept = [e for e in self.kept if e.key not in replaced]
        self.added = [e for e in self.added if e.key not in replaced] + laid
        self.replaced += list(replaced)
        self.refresh()
        return laid

    # -- a consumer: a branch out of the standing route ------------------------------------------
    def out_starts(self, sources):
        """Start states of a new branch from route carriers ``sources`` (every standing driver
        reaches them): a dead-end belt extended, or a splitter cut into a straight belt. Both
        keep every item on its lane."""
        g, out = self.g, []
        for key in sorted(sources, key=fkpmod.natural_key):
            n = g.nodes[key]
            h = _H.get(n.dir)
            if h is None or n.kind not in ("transport-belt", "underground-belt"):
                continue
            (tx, ty), = n.tiles
            f = (tx + _DX[h], ty + _DY[h])
            if (n.kind == "transport-belt" or n.ug == "out") and f not in g.at \
                    and f not in self.base and self.fronts.get(f) == [key]:
                out.append(((f[0], f[1], h, 0), 0.0, ("leaf", key)))
            if n.kind != "transport-belt":
                continue
            feeds = [(k, via) for k, via in g.pred.get(key, ()) if g.nodes[k].kind in _BELT_KINDS]
            ahead = [(k, via) for k, via in g.succ.get(key, ()) if g.nodes[k].kind in _BELT_KINDS]
            if len(feeds) != 1 or feeds[0][1] != "belt" or len(ahead) != 1 \
                    or ahead[0][1] != "belt" or not set(g.nodes[ahead[0][0]].nets) & set(n.nets):
                continue
            for side in (1, 3):
                sh = (h + side) % 4
                m = (tx + _DX[sh], ty + _DY[sh])
                o2 = (m[0] + _DX[h], m[1] + _DY[h])
                if m in g.at or m in self.base or m in self.fronts or o2 in g.at \
                        or o2 in self.blocked:
                    continue
                out.append(((o2[0], o2[1], h, 0), self.ctx.costs["split"] - self.ctx.costs["belt"],
                            ("split", key, side), ((tx, ty), m)))
        return out

    def add_consumer(self, role, belt, machine, nets):
        """Join one new consumer end of ``nets`` (its members) to the standing route, off the
        carriers that every standing driver of each reaches and that carry none but them (a
        branch of both lanes for both nets of a pair). -> report words, or None."""
        g, mine = self.g, self.route_keys()
        common = mine
        for m in nets:
            common = common & _common(self.fwd[m][d] for d in self.standing(m)[0])
        common = {k for k in common if set(g.nodes[k].nets) <= set(nets)}
        if machine is not None:
            got = self._tap_from(common, machine, nets) or self._direct_from(machine, nets)
            if got:
                return f"{role}: {got}"
        grid, others = self.grid(belt[0] if belt is not None else None)
        starts = [s for s in self.out_starts(common) if (s[0][0], s[0][1]) not in others]
        sinks = ([FixedSink(role, belt[0], belt[1])] if belt is not None else
                 [TapSink(machine[0], machine[1], 1, hands, arms=self.ctx.arms) for hands in self.ctx.hands])
        got = None
        if belt is not None and belt[0] in g.at:
            # 4.0.33 (wren's trunk taps, the swarm, 11-25): the tile behind the end's belt holds
            # something (the trunk itself, where the end is the corner belt under a splitter's
            # other half): no belt can come in from behind, so the branch comes in from a side,
            # and the end's belt is a curve. A splitter cut in right beside it feeds it with no
            # belt at all
            sides = self._end_sides(belt)
            got = self._split_onto(common, sides)
            sinks = [FixedSink(role, t, eh) for t, eh in sides
                     if t not in g.at and not grid.blocked(t)]
        elif belt is not None:
            # the same where the end's own tile is beside the route (a port entered from a
            # side, ``port=NAME:SIDE``): the splitter's other half stands on it
            got = self._split_onto(common, [belt])
        if got is None and not starts:
            return None
        for sink in sinks if got is None else ():
            got = _new_branch(grid, starts, sink, self.net, False, self.limit, ctx=self.ctx)
            if got is not None:
                break
        if got is None:
            return None
        plan, how, _path = got
        laid = _carriers(self.job, plan, self.net)
        replaced, words = (), ""
        if how[0] == "split":
            _k, key, side = how
            n = g.nodes[key]
            (tx, ty), = n.tiles
            h = _H[n.dir]
            sh = (h + side) % 4
            laid.append(fkpmod.Entity(f"~{self.net}/s0", "splitter",
                                      _clean(tx + (_DX[sh] + 1) / 2), _clean(ty + (_DY[sh] + 1) / 2),
                                      h * 4, {"net": self.net}))
            replaced, words = (key,), f"a splitter in place of {key}"
        else:
            words = f"{how[1]} extended"
        also = frozenset(mine) if belt is None else frozenset()
        settled = _settle_leaves(self.cat, laid, self.ents + self.kept + self.added, also,
                                 self.joints())
        if settled is None:
            return None
        # FRICTION 11-11 (the bootstrap's s2c): a split start's side tile is no tile of the
        # branch's search, and a branch that turned back through it put the splitter on a belt of
        # its own (`~w_fe/s7: tile 175,116 is already ~w_fe/b244`): a malformed stage stopped the
        # build. A branch that lays two pieces on one tile, or one on a standing entity it does
        # not replace, is no branch: the patch fails and the net is held or laid again
        mine_keys, seen = {e.key for e in settled}, set()
        for e in settled:
            for t in fkpmod.tiles_of(self.cat, e):
                k = g.at.get(t)
                if t in seen or (k is not None and k not in replaced and k not in mine_keys):
                    return None
                seen.add(t)
        laid = self.lay(settled, nets, replaced)
        return f"{role}: {words}, {_branch_words([e for e in laid if e.name != 'splitter'])}"

    def _end_sides(self, belt):
        return _end_sides(belt)

    def _split_onto(self, common, ends):
        """A splitter cut into a straight belt of ``common`` whose other half stands on one of
        ``ends`` [(tile, heading)] flowing its way, so the branch is that half alone: (no
        carriers, the split, None) as ``_new_branch`` answers, or None (4.0.33)."""
        g = self.g
        for st, eh in ends:
            if st in g.at or st in self.base or st in self.fronts:
                continue
            for key in sorted(common, key=fkpmod.natural_key):
                n = g.nodes[key]
                if n.kind != "transport-belt" or _H.get(n.dir) != eh:
                    continue
                (kx, ky), = n.tiles
                side = next((sd for sd in (1, 3) if (kx + _DX[(eh + sd) % 4],
                                                     ky + _DY[(eh + sd) % 4]) == tuple(st)), None)
                if side is None:
                    continue
                feeds = [(k, via) for k, via in g.pred.get(key, ())
                         if g.nodes[k].kind in _BELT_KINDS]
                ahead = [(k, via) for k, via in g.succ.get(key, ())
                         if g.nodes[k].kind in _BELT_KINDS]
                if len(feeds) == 1 and feeds[0][1] == "belt" and len(ahead) == 1 \
                        and ahead[0][1] == "belt" \
                        and set(g.nodes[ahead[0][0]].nets) & set(n.nets):
                    return [], ("split", key, side), None
        return None

    def _tap_from(self, keys, machine, nets):
        """An inserter from a standing belt the drivers reach straight into a new machine."""
        mkey, rect = machine
        grid, _others = self.grid(None)
        free = lambda q: not grid.blocked(q) and q not in self.g.at
        for hands in self.ctx.hands:
            sink = TapSink(mkey, rect, 1, hands, arms=self.ctx.arms)
            for key in sorted(keys, key=fkpmod.natural_key):
                n = self.g.nodes[key]
                if n.kind not in _BELT_KINDS or (n.kind == "underground-belt" and not n.ug):
                    continue
                for tile in n.tiles:
                    for q, name, direction, arm in sink.taps_at(tile, free):
                        p = _arm_plan(name, q, arm) if arm else {"direction": direction}
                        e = fkpmod.Entity(f"~{self.net}/i0", name, q[0] + 0.5, q[1] + 0.5,
                                          p["direction"], {k: p[k] for k in ("pick", "drop")
                                                           if k in p})
                        laid = self.lay([e], nets)
                        return f"an inserter from {key} ({laid[0].key})"
        return None

    def _direct_from(self, machine, nets):
        """A machine-to-machine net: an inserter from every standing driver machine of each of
        ``nets`` straight into the new one, where each fits."""
        rects = dict(self.job.sources)
        drivers = [(d, m) for m in nets for d in self.standing(m)[0]]
        if not drivers or any(d not in rects for d, _m in drivers):
            return None
        grid, _others = self.grid(None)
        plan, taken = [], set()
        for d, m in drivers:
            got = _hand_link(rects[d], machine[1], grid, taken, _link_k(m, d, machine[0], ctx=self.ctx), ctx=self.ctx)
            if not got:
                return None
            plan += [(g, m) for g in got]
            taken |= _tiles_of(got)
        for got, m in plan:
            self.lay(_carriers(self.job, [got], self.net), [m])
        names = [d for d, _m in drivers]
        return f"{len(plan)} inserter{'s' if len(plan) != 1 else ''} from {', '.join(names)}"

    # -- a driver: a branch into the standing route ----------------------------------------------
    def in_roots(self, targets, m):
        """Root states of a new branch of member ``m``, laid reversed, into route belts
        ``targets`` (they reach every consumer of ``m``): beside a belt, side-loading onto it
        (never a curve, which a second input would straighten), or behind a belt no belt feeds
        yet. Onto a belt of a lane pair, only from the side of ``m``'s lane: a side-load lands on
        the near lane (CORE-V2 "Lane physics")."""
        g, out = self.g, []
        for key in sorted(targets, key=fkpmod.natural_key):
            n = g.nodes[key]
            e = _H.get(n.dir)
            if n.kind != "transport-belt" or e is None or m not in n.nets:
                continue
            (tx, ty), = n.tiles
            vias = [via for k, via in g.pred.get(key, ()) if g.nodes[k].kind in _BELT_KINDS]
            if "curve" in vias:
                continue
            if n.nets == (m,):
                ways = [(s, "side-loaded onto") for s in ((e + 1) % 4, (e + 3) % 4)]
                if not vias:
                    ways.append((e, "into the back of"))
            else:
                lanes = fkpmod.net_lanes(n.net) or {}
                if m in lanes.get("L", ()):
                    ways = [((e + 1) % 4, "side-loaded onto the left lane of")]
                elif m in lanes.get("R", ()):
                    ways = [((e + 3) % 4, "side-loaded onto the right lane of")]
                else:
                    ways = []
            for s, words in ways:
                u = (tx - _DX[s], ty - _DY[s])
                if u in g.at or u in self.blocked:
                    continue
                out.append(((u[0], u[1], (s + 2) % 4, 0), 0.0, (words, key)))
        return out

    def add_driver(self, role, belt, machine, m):
        """Join one new driver end of member ``m`` into the standing route, where it reaches
        every consumer of ``m``. -> report words, or None."""
        common = _common(self.bwd[m][c] for c in self.ends[m][1]) & self.route_keys()
        if machine is not None:
            got = self._drop_onto(common, machine, m) or self._direct_into(machine, m)
            if got:
                return f"{role}: {got}"
        grid, others = self.grid(belt[0] if belt is not None else None, reverse=True)
        roots = [s for s in self.in_roots(common, m) if (s[0][0], s[0][1]) not in others]
        if not roots:
            return None
        sinks = ([FixedSink(role, belt[0], (belt[1] + 2) % 4)] if belt is not None else
                 [TapSink(machine[0], machine[1], 1, hands, arms=self.ctx.arms) for hands in self.ctx.hands])
        for sink in sinks:
            got = _new_branch(grid, roots, sink, m, True, self.limit, ctx=self.ctx)
            if got is not None:
                break
        else:
            return None
        plan, how, _path = got
        settled = _settle_leaves(self.cat, _carriers(self.job, plan, m),
                                 self.ents + self.kept + self.added, allow=self.joints())
        if settled is None:
            return None
        laid = self.lay(settled, [m])
        return f"{role}: {_branch_words(laid)}, {how[0]} {how[1]}"

    def _drop_onto(self, keys, machine, m):
        """An inserter from a new driver machine of ``m`` straight onto a standing belt of ``m``
        alone that reaches every consumer (an inserter drops on a belt's far lane, so never onto
        a pair's belt)."""
        mkey, rect = machine
        grid, _others = self.grid(None)
        for hands, arms in _passes(ctx=self.ctx):
            for key in sorted(keys, key=fkpmod.natural_key):
                n = self.g.nodes[key]
                if n.nets != (m,) or (n.kind not in _BELTY and not (
                        n.kind == "underground-belt" and n.ug == "in")):
                    continue
                for (tx, ty) in n.tiles:
                    for pick, drop in arms or ():       # 3.0: the force's vectors
                        q = (tx - drop[0], ty - drop[1])
                        p = (q[0] + pick[0], q[1] + pick[1])
                        if grid.blocked(q) or q in self.g.at or not (
                                rect[0] <= p[0] < rect[2] and rect[1] <= p[1] < rect[3]):
                            continue
                        plan = _arm_plan(hands[0], q, (pick, drop))
                        e = fkpmod.Entity(f"~{self.net}/i0", hands[0], q[0] + 0.5, q[1] + 0.5,
                                          plan["direction"],
                                          {k: plan[k] for k in ("pick", "drop") if k in plan})
                        laid = self.lay([e], [m])
                        return f"an inserter onto {key} ({laid[0].key})"
                    for h in range(4) if arms is None else ():
                        for name in hands:
                            r = _REACH[name]
                            q = (tx + _DX[h] * r, ty + _DY[h] * r)
                            pick = (q[0] + _DX[h] * r, q[1] + _DY[h] * r)
                            if grid.blocked(q) or q in self.g.at or not (
                                    rect[0] <= pick[0] < rect[2] and rect[1] <= pick[1] < rect[3]):
                                continue
                            e = fkpmod.Entity(f"~{self.net}/i0", name, q[0] + 0.5, q[1] + 0.5,
                                              h * 4, {})
                            laid = self.lay([e], [m])
                            return f"an inserter onto {key} ({laid[0].key})"
        return None

    def _direct_into(self, machine, m):
        """A machine-to-machine net: an inserter from the new driver of ``m`` into every
        consumer machine of ``m``, where each fits."""
        rects = dict(self.job.taps)
        consumers = self.ends[m][1]
        if not consumers or any(c not in rects for c in consumers):
            return None
        grid, _others = self.grid(None)
        plan, taken = [], set()
        for c in consumers:
            got = _hand_link(machine[1], rects[c], grid, taken, _link_k(m, machine[0], c, ctx=self.ctx), ctx=self.ctx)
            if not got:
                return None
            plan += got
            taken |= _tiles_of(got)
        laid = self.lay(_carriers(self.job, plan, m), [m])
        return f"{len(laid)} inserter{'s' if len(laid) != 1 else ''} into {', '.join(consumers)}"


def _role_keys(flat, role):
    """The endpoint keys a role (``inst.name``) stands for: its instance's machines, and the
    port itself when the role is one (``mil.so_in!`` is port ``mil/so_in``). 2.0.74 (the 10-30
    run's MIL step): a new module's port ends were none of its machines, so the patch skipped
    them, its judge found them apart and four main nets were laid again whole."""
    inst, name = role.rsplit(".", 1)
    keys = set(flat.insts[inst].machines)
    port = f"{inst}/{name.rstrip('!')}"
    if port in (getattr(flat, "ports", None) or ()):
        keys.add(port)
    return keys


def _role_ends(flat, job, machines, side):
    """[(role, belt end or None, (machine key, rect) or None)]: the ends on ``side`` of the
    net's roles in the instances of ``machines`` (or the ports), one per belt end or machine."""
    machines, out = set(machines), []
    for role, entries in sorted(job.anchors.items()):
        if not machines & _role_keys(flat, role):
            continue
        for a in entries:
            if a[0] != side:
                continue
            if len(a) == 2:
                out.append((role, a[1], None))
            elif a[1] in machines:
                out.append((role, None, (a[1], a[2])))
    return out


def _patch_net(flat, cat, table, job, old, ents, frames, js, box, limit, terrain=(), avoid=(),
               near=None, *, ctx):
    """Patch one net's committed route ``old`` (carriers) on the layout ``ents``, whose ends all
    still stand where they stood: keep what still serves, take up what serves no end any more (a
    dropped end's branch), and route only each new end into it. -> (carriers, report text, None),
    or (None, why, held): ``held`` is what stands of the route when only a new end could not be
    joined (it stays as it is, the net fails), None when what stands is no route to keep.

    2.0 (Rory, 2026-10-21): "Pin what stands and make patch changes rather than regenerating the
    base ... routing a new section into the old one, even as a bit of spaghetti, beats ripping
    everything up." The first lead run's players re-laid iron, coal and plates at once for one
    consumer added, and iron stood for 20 minutes. A new consumer branches off where every
    standing driver reaches: a dead-end belt extended, a splitter cut into a straight belt, or an
    inserter straight off a belt (or a driver machine) into it; a new driver joins where it
    reaches every consumer: side-loaded onto a belt, into the back of a belt nothing feeds, or an
    inserter onto it. Each branch is the router's own search (``steiner``), on the router's
    ground, and ``fkcore.connect`` judges the result: every pair joined, no SPILL.

    A lane pair (``A|B``, 2.0.2; the lead's merge of V2 lanes, 2026-10-22, routed a changed pair
    again whole) is patched by its two nets: a new consumer of both branches off the belt of both
    lanes (a splitter or the belt's end, which keep each item on its lane), a new driver of A
    joins A's own belt or the left lane of the pair's, and each net's report is judged.

    2.0.74 (the 10-30 run's MIL step): a new end the patch can't join no longer gets the net
    routed again whole. That paste re-laid four main nets with 549 belts short, robots tore the
    old mains up first and the base stopped; now what stands is kept and only the new end fails."""
    members = fkpmod.net_names(job.net) or [job.net]
    sub = {m: table.get(m, ((), ())) for m in members}
    mine = {e.key for e in old}
    # 54-presearch: ``ents`` may be a callable giving the ground, and ``near`` a ``_Near``: every
    # graph here is then of the ground around the net, which each judgement below reads alike
    if near is not None:
        g = near.graph(old, ents)
    else:
        ents = list(ents() if callable(ents) else ents)
        g = connectmod.graph(ents + list(old), cat, _ports(flat))
    serve, trunked = set(), False
    for m in members:
        ends = _ends_of(flat, table, job, g, routed=False, net=m)
        s = _serving(g, m, *ends, mine)
        if not s:
            s = _trunk(g, m, ends, mine, {e.key: e.name for e in old})
            trunked = trunked or bool(s)
        serve |= s
    rep = connectmod.connect(g, cat, sub)
    leak = next((lk for lk in rep.leaks if lk.src in serve or lk.dst in serve), None)
    if leak is not None:
        return None, f"what stands of its route would SPILL: {leak.text}", None
    kept = [e for e in old if e.key in serve]
    kept += [e for e in old if _is_stub(e) and e.key not in serve and kept]   # a lane pin's join
    # 2.1.30: a patch that keeps every carrier stands on the graph just built (the same entities)
    same = {e.key for e in kept} == mine
    p = _Patch(cat, flat, table, job, ents, kept, frames, js, box, limit, terrain, avoid,
               g if same else None, near, ctx=ctx)
    p.used |= mine
    new_c, new_d = set(), set()
    for m in members:
        sd, sc = p.standing(m)
        if not sd:
            of = f" of {m}" if len(members) > 1 else ""
            return (None, f"nothing of its committed route joins a driver{of} to a consumer now",
                    None)
        apart = [(d, c) for d in sd for c in sc if c not in p.fwd[m][d]]
        if apart:
            return None, f"its committed route leaves {apart[0][0]} -> {apart[0][1]} apart", None
        drivers, consumers = p.ends[m]
        new_c |= {c for c in consumers if c not in sc}
        new_d |= {d for d in drivers if d not in sd}

    def nets_of(role, machine, side):
        """The members whose ends (``side``: 0 drivers, 1 consumers) the role's machine is."""
        keys = {machine[0]} if machine else _role_keys(flat, role)
        return [m for m in members if keys & set(p.ends[m][side])]

    words = []
    for role, belt, machine in _role_ends(flat, job, new_c, "in"):
        got = p.add_consumer(role, belt, machine, nets_of(role, machine, 1))
        if got is None:
            return None, f"no branch from the standing route reaches {role}", kept
        words.append(got)
    for role, belt, machine in _role_ends(flat, job, new_d, "out"):
        for m in nets_of(role, machine, 0):
            got = p.add_driver(role, belt, machine, m)
            if got is None:
                return None, f"no branch from {role} reaches the standing route", kept
            words.append(got)
    rep = connectmod.connect(p.g, cat, sub)
    keys = p.route_keys()
    leak = next((lk for lk in rep.leaks if lk.src in keys or lk.dst in keys), None)
    if leak is not None:
        return None, f"the patch would SPILL: {leak.text}", kept
    for m in members:
        r = rep.nets.get(m)
        drivers, consumers = p.ends[m]
        apart = [(d, c) for d, c in (r.unreached if r else ()) if d in drivers and c in consumers]
        if apart:
            return None, f"the patch leaves {apart[0][0]} -> {apart[0][1]} apart", kept
        alone = [k for k in (r.unpaired if r else ()) if k in keys]
        if alone:
            return None, f"the game would pair no exit with {', '.join(alone[:4])}", kept
    tail = []
    if trunked:         # the trunk's tail past the new branches went to where the ends stood
        serving = set().union(*(_serving(p.g, m, *p.ends[m], p.route_keys()) for m in members))
        tail = [e for e in p.kept if e.key not in serving and not _is_stub(e)]
    if tail:
        p.kept = [e for e in p.kept if e not in tail]
        p.refresh()
    gone = len(old) - len(kept) + len(tail)
    if gone:
        words.append(f"{gone} carrier{'s' if gone != 1 else ''} taken up (no end of the net "
                     f"needs {'them' if gone != 1 else 'it'} now)")
    text = (f"{job.drivers()} -> {job.consumers()}, " + ("; ".join(words) or "nothing new")
            + f"; {len(p.kept)} of {len(old)} carriers kept")
    return p.kept + p.added, text, None


#: 5.0 step 3: growth by the lane search (``_grow_net``); off, every changed net is the patcher's
GROW = os.environ.get("FK_GROW", "1") != "0"
#: what ``_grow_net`` answers for a net that is no lane job (``_lane_na``, a lane pair): the
#: patcher's still
_NO_GROW = "not a lane job"
#: counts of this process, for the notes: nets grown, nets the lane search could not grow (with
#: why), nets that were no lane job
GROWN = {"grown": 0, "failed": [], "na": []}


def _standing_of(cat, kept):
    """``kept`` (a net's standing carriers) as a ``lanesearch.Standing``, or None where one of
    them is no belt, underground end, splitter or inserter the search knows."""
    from . import lanesearch as ls
    belts, hands = [], []
    for e in kept:
        if not cat.has_entity(e.name):
            return None
        kind = cat.kind(e.name)
        tiles = sorted(fkpmod.tiles_of(cat, e))
        if kind == "inserter":
            got = armsmod.tiles(e.name, e.dir, e.attrs, tiles[0])
            if got is None:
                return None
            arm = None
            if e.attrs.get("pick") or e.attrs.get("drop"):
                arm = armsmod.vectors(e.name, e.dir, e.attrs)
            hands.append((tiles[0], e.name, e.dir, arm, got[0], got[1]))
            continue
        h = _heading(e)
        if h is None:
            return None
        if kind == "transport-belt":
            belts.append((tiles[0], h, "belt"))
        elif kind == "underground-belt" and e.attrs.get("ug") in ("in", "out"):
            belts.append((tiles[0], h, "ug_in" if e.attrs["ug"] == "in" else "ug_out"))
        elif kind == "splitter":
            belts += [(t, h, "splitter") for t in tiles]
        else:
            return None
    return ls.Standing(belts, hands)


def _net_joints(flat, table, members):
    """What a new branch's last belt may point into on purpose (``_settle_leaves``): a port's
    edge, and (4.0.33) the net's own joint ends, as the router's whole search allows them
    (``_route_layout``'s ``joints``): a Literal's named belt, a bus's load or mouth."""
    out = set(_crossings(flat))
    for m in members:
        for k in (k for side in table.get(m, ((), ())) for k in side):
            k = k[0] if isinstance(k, tuple) else k          # (machine, item) ends
            mach = flat.machines.get(k)
            if mach is not None and (mach.extra.get("belt_end")
                                     or mach.extra.get("port") in ("load", "mouth")):
                out.add(k)
    return frozenset(out)


def _grow_net(flat, cat, table, job, old, ents, frames, js, box, limit, terrain=(), avoid=(),
              near=None, *, ctx):
    """5.0 step 3 (PLAN-ROUTER, "what stands is a host"): one net's committed route ``old`` on
    the layout ``ents``, whose ends all still stand where they stood, grown by the router
    itself. What still serves is kept, what serves no end is taken up (the judge's test), and
    what is kept is the net's own tree in its lane job (``_lane_job`` with ``standing``): a new
    consumer branches off it and a new driver joins it by the search's own moves (a leaf
    extended, a splitter cut into a straight belt, a hand off a belt; a side-load, a belt's
    back, a hand onto a belt), on the router's ground, and ``fkcore.connect`` judges the
    result. -> as ``_patch_net``: (carriers, report text, None), or (None, why, held); why is
    ``_NO_GROW`` for a net that is no lane job (a lane pair, drills: the patcher's still)."""
    net = job.net
    members = fkpmod.net_names(net) or [net]
    if not GROW or not LANE_HUB or len(members) > 1 or _lane_na(job, ctx=ctx) or job.m2m is not None \
            or job.wide or job.pin:
        return None, _NO_GROW, None
    sub = {net: table.get(net, ((), ()))}
    mine = {e.key for e in old}
    ground = None

    def graph(route):
        nonlocal ground
        if near is not None:
            return near.graph(route, ents)
        if ground is None:
            ground = list(ents() if callable(ents) else ents)
        return connectmod.graph(ground + list(route), cat, _ports(flat))
    g = graph(old)
    ends = _ends_of(flat, table, job, g, routed=False)
    serve = _serving(g, net, *ends, mine)
    trunked = False
    if not serve:
        serve = _trunk(g, net, ends, mine, {e.key: e.name for e in old})
        trunked = bool(serve)
    rep = connectmod.connect(g, cat, sub)
    leak = next((lk for lk in rep.leaks if lk.src in serve or lk.dst in serve), None)
    if leak is not None:
        return None, f"what stands of its route would SPILL: {leak.text}", None
    kept = [e for e in old if e.key in serve]
    if len(kept) != len(old):
        g = graph(kept)
    drivers, consumers = _ends_of(flat, table, job, g)
    fwd, _bwd = _flows(g, net, drivers, consumers)
    cons, keys = set(consumers), {e.key for e in kept}
    sd = [d for d in drivers if fwd[d] & cons] or [d for d in drivers if fwd[d] & keys]
    sc = [c for c in consumers if any(c in fwd[d] for d in drivers)]
    if not sd:
        return None, "nothing of its committed route joins a driver to a consumer now", None
    apart = [(d, c) for d in sd for c in sc if c not in fwd[d]]
    if apart:
        return None, f"its committed route leaves {apart[0][0]} -> {apart[0][1]} apart", None
    st = _standing_of(cat, kept)
    if st is None:
        return None, _NO_GROW, None
    if ground is None:
        ground = list(ents() if callable(ents) else ents)
    # 4.0.33 (wren's trunk taps, the swarm, 11-25): a belt end whose own tile behind holds the
    # standing route (the end is the corner belt beside the trunk) is entered from a side: the
    # end is then the tile beside its belt, flowing into it; the one a splitter's half stands
    # on already where an earlier build cut one in
    occupied = {t: (h, kind) for t, h, kind in st.belts}
    options = []
    for t, h in job.goals:
        got = occupied.get(tuple(t))
        if got is None or got[0] == h:
            options.append([(t, h)])
            continue
        sides = _end_sides((t, h))
        there = [sd for sd in sides if occupied.get(sd[0]) == (sd[1], "splitter")]
        options.append(there[:1] or [sd for sd in sides if sd[0] not in occupied] or [(t, h)])
    plan = how = None
    nb = _near_box(job, box)
    for b in ([nb, box] if nb is not None and nb != box else [box]):
        gents, gframes = _clipped(ground, frames, b)
        gterrain = _clipped((), terrain, b)[1] if terrain else terrain
        blocked = (_ground(cat, gents, gframes, js, net, gterrain, b)
                   | (set(avoid) - set(job.ends())))
        spans = _ug_spans(cat, gents)
        tries = [(True, False), (True, True)] if job.straight else []
        for straight, fit in tries + [(False, False), (False, True)]:
            best = None                # of the ends' sides, the cheapest tree
            for goals in itertools.islice(itertools.product(*options), 8):
                j = job if list(goals) == list(job.goals) else _replace(job, goals=list(goals))
                got, why = _lane_job(cat, j, blocked - {tuple(t) for t, _h in goals}, spans, b,
                                     limit, fit=fit, straight=straight, standing=st, ctx=ctx)
                how = how or why
                if got is None and "no tree to go on from" in why:
                    return None, f"the lane search does not grow it ({why})", kept
                if got is not None and (best is None or j.grown.cost() < best[0]):
                    best = (j.grown.cost(), got, why, j, j.grown, list(j.notes))
            if best is not None:
                _cost, plan, how, _j, tree, notes = best
                break
        if plan is not None:
            break
    if plan is None:
        return None, f"the lane search does not join the new end to what stands ({how})", kept
    # the plan against what stood: a carrier in its place is kept under its key (a leaf the new
    # branch turns keeps its key and turns), the rest is new; a kept carrier the plan has not
    # is the belt a splitter was cut into
    stood = {(cat.kind(e.name), float(e.x), float(e.y)): e for e in kept}
    out, fresh, turned = [], [], 0
    for p in plan:
        e = stood.pop((cat.kind(p["name"]), float(p["x"]), float(p["y"])), None)
        if e is None:
            fresh.append(p)
        elif cat.kind(e.name) == "inserter" or e.dir == int(p["direction"]):
            out.append(e)
        else:
            out.append(fkpmod.Entity(e.key, e.name, e.x, e.y, int(p["direction"]), dict(e.attrs)))
            turned += 1
    laid = _carriers(job, fresh, net)
    for e in laid:
        lanes = cat.has_entity(e.name) and cat.kind(e.name) in fkpmod.LANE_TYPES
        e.attrs["net"] = net if lanes else fkpmod.hand_net(net)
    laid = _settle_leaves(cat, laid, ground + out, allow=_net_joints(flat, table, members))
    if laid is None:
        return None, "a new tapped belt's last tile points into another net's belt", kept
    laid = _fresh_keys(laid, net, mine)
    # a kept carrier the plan has not: the belt a splitter was cut into, or a tail past the
    # last tile anything uses now (a trunk whose ends moved: ``_no_tails``); the judge below
    # says whether every end is still joined without it
    under = {t for e in laid if e.name == "splitter" for t in fkpmod.tiles_of(cat, e)}
    tail = sum(not fkpmod.tiles_of(cat, e) <= under for e in stood.values())
    seen = {t for e in out for t in fkpmod.tiles_of(cat, e)}
    for e in laid:
        ts = fkpmod.tiles_of(cat, e)
        if ts & seen:
            return None, f"the growth lays two pieces on one tile ({e.name} at {e.x},{e.y})", kept
        seen |= ts
    route = out + laid
    g2 = graph(route)
    rep = connectmod.connect(g2, cat, sub)
    rkeys = {e.key for e in route}
    leak = next((lk for lk in rep.leaks if lk.src in rkeys or lk.dst in rkeys), None)
    if leak is not None:
        return None, f"the growth would SPILL: {leak.text}", kept
    r = rep.nets.get(net)
    drivers, consumers = _ends_of(flat, table, job, g2)
    apart = [(d, c) for d, c in (r.unreached if r else ()) if d in drivers and c in consumers]
    if apart:
        return None, f"the growth leaves {apart[0][0]} -> {apart[0][1]} apart", kept
    alone = [k for k in (r.unpaired if r else ()) if k in rkeys]
    if alone:
        return None, f"the game would pair no exit with {', '.join(alone[:4])}", kept
    if trunked:         # the trunk's tail past the new branches went to where the ends stood
        serving = _serving(g2, net, drivers, consumers, rkeys)
        tail += sum(e.key not in serving for e in out)
        out = [e for e in out if e.key in serving]
        route = out + laid
    words = _grow_words(flat, cat, job, tree, kept, route, laid)
    # what the lane job said of the ends it left short of hands, and of the tiles it took
    # (step 2.3, "lay what fits and say so": a growth says it as a net routed whole does)
    words += notes
    gone = len(old) - len(kept) + tail
    if gone:
        words.append(f"{gone} carrier{'s' if gone != 1 else ''} taken up (no end of the net "
                     f"needs {'them' if gone != 1 else 'it'} now)")
    text = (f"{job.drivers()} -> {job.consumers()}, " + ("; ".join(words) or "nothing new")
            + f"; {len(out) - turned} of {len(old)} carriers kept"
            + (f", {turned} turned" if turned else ""))
    return route, text, None


def _grow_words(flat, cat, job, tree, kept, route, laid):
    """The report words of a growth, one entry per new end, in the patch's own words: what each
    leg of the lane tree (``LaneTree.legs``) left from or joined, and what it laid."""
    from . import lanesearch as ls
    was, now, new_at = {}, {}, {}
    for e in kept:
        for t in fkpmod.tiles_of(cat, e):
            was[t] = e.key
    for e in route:
        for t in fkpmod.tiles_of(cat, e):
            now[t] = e.key
    for e in laid:
        for t in fkpmod.tiles_of(cat, e):
            new_at[t] = e.key
    role_of = {}
    for role, entries in job.anchors.items():
        for a in entries:
            role_of[(a[0],) + ((tuple(a[1][0]), a[1][1]) if len(a) == 2 else (a[1],))] = role
    lgoals = [("in", tuple(t), h) for t, h in job.goals] + [("in", key) for key, _r in job.taps]

    def goal_role(i):
        return role_of.get(lgoals[i], lgoals[i][1] if len(lgoals[i]) == 2 else "a belt end")

    def hands(key, side):
        """The new hands at machine end ``key``: every one the fill laid there, not only the
        leg's own first (the leg is counted before ``lanesearch._fill`` adds the rest)."""
        rows = tree.taps if side == "in" else tree.drops
        return sum(1 for t in rows if t[3] == key and tuple(t[0]) in new_at)

    def laid_words(d, more=0, taps=None, drops=None):
        """``taps`` / ``drops``: the new hands at the leg's own machine end (``hands``), where
        they are more than the leg laid itself."""
        belts = d.get("belts", 0) + more
        ins = max(d.get("taps", 0), taps or 0) + max(d.get("drops", 0), drops or 0)
        words = [f"{belts} belt{'s' if belts != 1 else ''}"]
        if d.get("undergrounds"):
            words.append(f"{d['undergrounds']} underground ends")
        if ins:
            words.append(f"{ins} inserter{'s' if ins != 1 else ''}")
        return ", ".join(words)
    words = []
    for leg in tree.legs:
        if leg[0] == "goal":
            _k, i, how, d = leg
            n = hands(lgoals[i][1], "in") if len(lgoals[i]) == 2 else None
            if how[0] in ("split", "split_end"):
                c = how[3]
                words.append(f"{goal_role(i)}: a splitter in place of {was.get((c[0], c[1]), '?')}"
                             f", {laid_words(d, 1, n)}")
            elif how[0] == "leaf":
                s = how[1]
                words.append(f"{goal_role(i)}: {was.get((s[0], s[1])) or now.get((s[0], s[1]), '?')} "
                             f"extended, {laid_words(d, 0, n)}")
            elif how[0] == "out":
                o = steinermod.Tree.split_tiles(how[1], tree.succ[how[1]][1])[how[2]]
                words.append(f"{goal_role(i)}: off {was.get(o, 'a splitter')}'s free output, "
                             f"{laid_words(d, 0, n)}")
            else:
                words.append(f"{goal_role(i)}: {laid_words(d, 0, n)}")
        elif leg[0] == "tap":
            _k, i, s, d = leg
            q = next((t[0] for t in tree.taps if t[3] == lgoals[i][1] and t[0] in new_at), None)
            n = hands(lgoals[i][1], "in") or d.get("taps", 1)
            words.append(f"{goal_role(i)}: {'an inserter' if n == 1 else f'{n} inserters'} from "
                         f"{now.get((s[0], s[1]), '?')}" + (f" ({new_at[q]})" if q in new_at else ""))
        elif leg[0] == "driver":
            _k, drv, how, d, last, i = leg
            role = role_of.get(("out", drv[1]) if drv[0] == "source"
                               else ("out", tuple(drv[1]), drv[2]), str(drv[1]))
            end = last[-1]
            onto = now.get((end[0], end[1]), "?")
            n = hands(drv[1], "out") if drv[0] == "source" else None
            if how[0] == "drop_attach":
                q = tuple(how[1])
                words.append(f"{role}: {'an inserter' if (n or 1) == 1 else f'{n} inserters'} "
                             f"onto {onto}"
                             + (f" ({new_at[q]})" if q in new_at else ""))
            elif i >= 0:
                words.append(f"{role}: {laid_words(d, drops=n)}, to {goal_role(i)}")
            else:
                mv = tree.succ.get(last[0]) if len(last) > 1 else None
                way = "into the back of" if mv is not None and mv[0] == "step" else "side-loaded onto"
                words.append(f"{role}: {laid_words(d, drops=n)}, {way} {onto}")
    fresh = [mv for mv in tree.links if tuple(mv[0]) in new_at]
    by = {}
    for mv in fresh:
        by.setdefault((mv[4], mv[5]), []).append(mv)
    for (sk, tk), rows in sorted(by.items()):
        n = len(rows)
        words.append(f"{role_of.get(('in', tk), tk)}: {n} inserter{'s' if n != 1 else ''} from {sk}")
    return words


def _standing(flat, new, cat, js, patch, frames, box, limit, terrain, avoid, net_frames=None,
              hold=True, keep_all=frozenset(), stale=None, planted=frozenset(), *, ctx):
    """The committed routes of ``patch`` ({net: carriers}: nets none of whose ends moved) on
    ``new``, judged against the netlist as it is now (``fkcore.connect``). A route that joins
    every driver of its net to every consumer, leaks nowhere and has no carrier that serves no
    end stands as it is; any other is patched (``_patch_net``), or routed again when it can't
    be. A belt route that only fails to reach a new end is held: it stands as it is and the net
    fails (2.0.74). What stands is added to ``new``. ``net_frames``: net -> (its blocked frames,
    its box), as the router routes it (a net inside a sealed module patches inside that module's
    frame, 2.0.74: with every frame blocked no branch of one could be laid). -> (nets kept as
    they were, {net: patch report}, {net: why it is routed again}, {net: why it is held}).

    2.0: the netlist decides, not the net's name. The first lead run changed a net's sink and
    kept its name (``net packs: X -> lab`` to ``X -> px``): the route stood as it was, the build
    said ok, and the old inserter still fed the lab.

    ``keep_all`` (67-router-keep R4, ``route --keep standing``): the nets whose committed route is
    never laid again whole. A fluid route that no longer serves, and a belt route the patch can't mend, stand as
    they are (what is left of them on free ground) and their nets fail, held; ``--again`` (``fk
    build --reroute``) is the way to lay one anew.

    ``planted`` (5.0 step 6): the nets whose carriers were on ``new`` before this (a held or
    manual net file's). A leak between one of them and a committed route is the planted one's
    fault, as the route step's judge of them says after (``_route_layout``): the committed route
    stands. Until this the committed route was the one found faulty, routed again and refused
    (its own tiles were not at fault), and the planted net was counted as standing whole.

    A committed route with a turn, of a net the source now declares straight (D4), is laid
    again whole (never patched: a patch keeps the turn)."""
    keep_held = hold
    table = connectmod.endpoints(flat)
    # FRICTION 11-11 (the bootstrap stages): a committed carrier on a tile the terrain now blocks
    # (r2's roboport, entered in w3g1.terrain.json after the route was laid) stood on, and the
    # next paste put an underground on the roboport. It is taken up, and its net patched
    on_ground = {}
    if terrain:
        blocked = terrain if isinstance(terrain, (set, frozenset)) else set(terrain)
        for net in sorted(patch):
            off = [e for e in patch[net] if fkpmod.tiles_of(cat, e) & blocked]
            if off:
                on_ground[net] = sorted((e.key for e in off), key=fkpmod.natural_key)
                gone = {id(e) for e in off}
                patch[net] = [e for e in patch[net] if id(e) not in gone]
    for net in sorted(patch):
        for e in patch[net]:
            new.add(fkpmod.Entity(e.key, e.name, e.x, e.y, e.dir, dict(e.attrs)))
    g = connectmod.graph(new, cat, _ports(flat))
    rep = connectmod.connect(g, cat, table)
    first_leak = {}                  # 54-presearch: carrier key -> its first leak (report order)
    def planted_end(key):
        owner = key.rsplit("/", 1)[0]
        return owner.startswith("~") and owner[1:] in planted

    for i, lk in enumerate(rep.leaks):
        if planted and (planted_end(lk.src) or planted_end(lk.dst)):
            continue                 # the planted net's fault, judged with the planted nets
        first_leak.setdefault(lk.src, i)
        first_leak.setdefault(lk.dst, i)
    faulty, bent = {}, set()
    for net in sorted(patch):
        by_key = {e.key: e for e in patch[net]}
        keys = set(by_key)
        at = [first_leak[k] for k in keys if k in first_leak]
        leak = rep.leaks[min(at)] if at else None
        # a lane pair (``A|B``, merged with route patching 2026-10-22) is judged by its two nets:
        # the ends and the connect report are theirs, its own name has none
        apart, served = [], set()
        for m in fkpmod.net_names(net):
            drivers, consumers = _ends_of(flat, table, js[net], g, net=m)
            r = rep.nets.get(m)
            apart += [(d, c) for d, c in (r.unreached if r else ())
                      if d in drivers and c in consumers]
            if not js[net].fluid:
                served |= _serving(g, m, *_ends_of(flat, table, js[net], g, routed=False, net=m),
                                   keys)
        # 3.1.5: a lane pin's stub (``_is_stub``) serves no end by design, and ``_patch_net``
        # keeps it; counting it idle judged every standing pair faulty, and every build patched
        # them with "nothing new" (core: 16 pairs a build, circuit 10)
        idle = [] if js[net].fluid else sorted((k for k in keys - served
                                                if not _is_stub(by_key[k])),
                                               key=fkpmod.natural_key)
        turns = _turns(patch[net]) if js[net].straight == STRAIGHT_NET else []
        if turns:
            bent.add(net)
            faulty[net] = "its committed route: " + _bent_why(net, turns)[len("its route "):]
        elif net in on_ground:
            off = on_ground[net]
            faulty[net] = (f"{len(off)} of its committed carriers stood on ground the terrain "
                           f"blocks ({off[0]}{' ...' if len(off) > 1 else ''}): taken up")
        elif leak is not None:
            faulty[net] = f"its committed route would SPILL: {leak.text}"
        elif apart:
            more = len(apart) - 1
            faulty[net] = (f"its committed route does not join {apart[0][0]} -> {apart[0][1]}"
                           + (f" and {more} more pair{'s' if more != 1 else ''}" if more else ""))
        elif idle:
            faulty[net] = (f"{len(idle)} of its committed carriers serve no end of it now "
                           f"({idle[0]} ...)")
        elif js[net].skip:
            faulty[net] = js[net].skip
        elif net in (stale or {}):
            faulty[net] = stale[net]
    for net in faulty:
        for e in patch[net]:
            del new.entities[e.key]
    standing = sorted(n for n in patch if n not in faulty)
    patched, again, held = {}, {}, {}
    pending = {n: patch[n] for n in faulty}
    # 54-presearch: each patch judges on the graph of the ground around its net (``_Near``), not
    # of the whole layout. The ground is the layout with what stands, plus the routes still
    # waiting for their patch: every entity that is or was on it goes into one index by place,
    # and ``live`` says which are on it now.
    idx = _Cells()
    idx.add(list(new.entities.values()) + [e for n in sorted(faulty) for e in patch[n]])
    waiting = {id(e) for n in faulty for e in patch[n]}
    carriers_of = {}                 # member net -> every carrier of it the ground had

    def index(ents):
        for e in ents:
            for m in fkpmod.net_names(e.attrs.get("net")) or ():
                carriers_of.setdefault(m, []).append((e.x, e.y))
    index(idx)

    def live(e):
        return id(e) in waiting or new.entities.get(e.key) is e
    margin = _reach_margin(cat, {e.name for e in idx})
    edges = _ports(flat)
    for k, pe in edges.items():
        idx.add_port(k, pe)

    def fixed_of(job):
        pts = []
        for m in fkpmod.net_names(job.net) or [job.net]:
            pts += carriers_of.get(m, ())
            for k, _i in [*table.get(m, ((), ()))[0], *table.get(m, ((), ()))[1]]:
                e = new.entities.get(k)
                if e is not None:
                    pts.append((e.x, e.y))
                pe = edges.get(k)
                if pe is not None:
                    pts += [tuple(pe.src), tuple(pe.dst)]
        return pts
    def keep_standing(net, ents, why):
        """R4: ``ents`` (what stands of ``net``) go back on the layout as they are; the net is held."""
        taken = {t for e in new.entities.values() for t in fkpmod.tiles_of(cat, e)}
        mine = [e for e in ents if e.key not in new.entities
                and not fkpmod.tiles_of(cat, e) & taken]
        for e in mine:
            new.add(e)
        idx.add(mine)
        index(mine)
        held[net] = (f"held (route --keep standing): its standing route stays as it is "
                     f"({len(mine)} of {len(patch[net])} carriers): {why}; to lay it again: fk "
                     f"build --reroute {net}")
    for net in sorted(faulty):
        old = pending.pop(net)
        waiting -= {id(e) for e in old}
        if net in keep_all and js[net].fluid and not js[net].skip:
            keep_standing(net, old, faulty[net])
            continue
        if net in bent and net in keep_all:
            keep_standing(net, old, faulty[net])
            continue
        if js[net].fluid or js[net].skip or net in bent:
            again[net] = faulty[net]
            continue
        # the routes still waiting for their patch stand in the way, as their carriers may stay
        ground = (lambda: list(new.entities.values())
                  + [e for ents in pending.values() for e in ents])
        near = _Near(cat, flat, idx, live, fixed_of(js[net]), margin)
        fnet, bnet = net_frames(net) if net_frames else (frames, box)
        try:
            # 5.0 step 3: the net grows by its own lane job over what stands; the patcher
            # only where it is no lane job (a lane pair, drills)
            got, how, hold = _grow_net(flat, cat, table, js[net], old, ground, fnet, js, bnet,
                                       limit, terrain, avoid, near, ctx=ctx)
            if got is not None:
                GROWN["grown"] += 1
            elif how != _NO_GROW:
                GROWN["failed"].append((net, how))
            else:
                GROWN["na"].append((net, how))
                got, how, hold = _patch_net(flat, cat, table, js[net], old, ground, fnet, js,
                                            bnet, limit, terrain, avoid, near, ctx=ctx)
        except Exception as exc:         # noqa: BLE001 - the net is routed again, as before 2.0
            got, how, hold = None, f"{type(exc).__name__}: {exc}", None
        # a route of inserters alone (direct insertion) is laid again whole: nothing to tear up
        # FRICTION 11-11: under `route --retry-failed always` (``hold`` False) a route whose new
        # end can't be patched in is laid again whole, not held: a port moved and w_cu stood
        # half routed, 1 of 4 pairs, through every retry
        if got is None and hold is not None and keep_held and any(e.name in _HELD for e in hold):
            for e in hold:
                new.add(e)
            idx.add(hold)
            index(hold)
            held[net] = (f"its standing route is kept as it is ({len(hold)} of {len(old)} "
                         f"carriers), the new end is not joined: {how}; to lay the net again "
                         f"whole: fk build --reroute {net}")
            continue
        if got is None and net in keep_all:
            keep_standing(net, hold if hold is not None else old,
                          f"{faulty[net]}; patching it failed: {how}")
            continue
        if got is None:
            again[net] = f"{faulty[net]}; patching it failed: {how}"
            continue
        for e in got:
            new.add(e)
        idx.add(got)
        index(got)
        patched[net] = how
    return standing, patched, again, held


def _filter_slots(cat, name):
    """How many item filters inserter ``name`` takes (``Catalog.filter_slots``: every inserter
    filters, Rory 11-14; the game's 5 where the catalog does not say)."""
    slots = getattr(cat, "filter_slots", None)
    return slots(name) if slots is not None else catalogmod.INSERTER_FILTERS


def _filter_loads(flat, lay, cat):
    """2.0.76 (Rory, 2026-10-31: shared belts kept jamming): every route inserter that picks from
    a machine making items its net doesn't carry (a requester of four items, two of them for this
    belt) is filtered to its net's items, ``filter=a|b``. Unfiltered, it put whatever the chest
    held on the belt: the 10-29 run's blue belt filled with plastic no sink on it took, and the two
    lanes of a ``lanes`` pair from one chest each got both items. One that already has a filter (a
    gated net's ``filter=circuit``) is left as it is. Every inserter filters (2.x, Rory 11-14:
    burner, plain and long-handed too); -> report lines for the ones whose net has more items
    than the hand has filter slots."""
    g = connectmod.graph(lay, cat)
    out = []
    # 4.0.28 (Rory 11-24, Gleba): what each machine spoils into that it drives on a net of its own
    # (a spoilage belt): every other hand out of it leaves that item behind, so its spoilage goes
    # only where the design sends it, never onto the loop it feeds
    own_spoil = {}
    for n in flat.nets.values():
        for d, _item in n.drivers:
            m = flat.machines.get(d)
            sp = set((m.extra or {}).get("spoils") or ()) if m is not None else set()
            if sp and n.items and set(n.items) <= sp:
                own_spoil.setdefault(d, set()).update(n.items)
    for key, e in lay.entities.items():
        if "inserter" not in e.name or not e.owner.startswith("~") or "filter" in e.attrs:
            continue
        net = flat.nets.get(e.attrs.get("net"))
        items = net.items if net is not None else ()
        names = fkpmod.net_names(e.attrs.get("net"))
        if net is None and len(names) > 1 and all(n in flat.nets for n in names) \
                and any(via == "drop" and d in flat.machines for d, via in g.succ.get(key, ())):
            # Rory 11-11: a hand several nets share, from a machine into a machine (a requester
            # hub's hand into an assembler that takes two of its items): filtered to every
            # item of its nets, so it moves what each would have moved by a hand of its own.
            # One net's items alone would starve the others. (A lane pair's hand onto its belt
            # is left as it was.)
            items = list(dict.fromkeys(i for n in names for i in flat.nets[n].items))
            net = flat.nets[names[0]]
        if net is None:
            continue
        for src, via in g.pred.get(key, ()):
            m = flat.machines.get(src)
            if via != "pickup" or m is None:
                continue
            mine = [i for i in items if i in m.makes]
            if src in own_spoil and not set(items) <= own_spoil[src]:
                mine = [i for i in mine if i not in own_spoil[src]]
            if not mine or set(m.makes) <= set(mine):
                continue
            slots = _filter_slots(cat, e.name)
            if len(mine) > slots:
                out.append(f"  unfiltered {e.attrs.get('net')}: {key} is a {e.name}, which "
                           f"takes {slots} filters, and the net has {len(mine)}, so it loads "
                           f"everything {m.inst} holds onto the belt and can clog it: split the "
                           "net's items over two hands")
                continue
            e.attrs["filter"] = "|".join(mine)
    out += _filter_chest_taps(flat, lay, cat, g)
    return out


def _filter_chest_taps(flat, lay, cat, g):
    """4.0.6 (Rory 11-14, the core's TapArm: a pair belt of circuits | advanced circuits into two
    provider chests, one item each): a route inserter that picks off a belt into a chest is
    filtered to the items the netlist sends that chest, where the belt carries others too. An
    assembler takes only its recipe's ingredients, so a hand into one needs none; a chest takes
    whatever reaches it, and unfiltered each TapArm chest pulled both lanes' items. -> report lines
    for the hands with fewer filter slots than the chest's items."""
    takes = {}
    for net in flat.nets.values():
        for c, item in net.consumers:
            takes.setdefault(c, []).append(item)
    out = []
    for key, e in lay.entities.items():
        if "inserter" not in e.name or not e.owner.startswith("~") or "filter" in e.attrs:
            continue
        chest = next((d for d, via in g.succ.get(key, ()) if via == "drop" and d in flat.machines
                      and flat.machines[d].sink and not flat.machines[d].needs), None)
        if chest is None or not takes.get(chest):
            continue
        carried = []
        for a, via in g.pred.get(key, ()):
            belt = lay.entities.get(a)
            if via != "pickup" or a in flat.machines or belt is None:
                continue
            carried += [i for n in fkpmod.net_names(belt.attrs.get("net"))
                        for i in (flat.nets[n].items if n in flat.nets else ())]
        wanted = [i for i in dict.fromkeys(carried) if i in takes[chest]]
        if not wanted or set(carried) <= set(wanted):
            continue                         # the belt brings only what the chest takes
        slots = _filter_slots(cat, e.name)
        if len(wanted) > slots:
            out.append(f"  unfiltered {e.attrs.get('net')}: {key} is a {e.name}, which takes "
                       f"{slots} filters, and {flat.machines[chest].inst} takes {len(wanted)} of "
                       "the belt's items, so it pulls the others off the belt too")
            continue
        e.attrs["filter"] = "|".join(wanted)
    return out


# 3.1: the router's version is ``compiled.ROUTER``, the one constant of the one compile store
# (route.COMPILE_VERSION, 2.1.31..3.0.3, is retired with the router's own store).


def _unit(net, sealed):
    """The compile unit of ``net``: the innermost sealed module it is inside, "" for none (a lane
    pair ``a|b`` by its first net)."""
    parts = fkpmod.net_names(net)[0].split("/")[:-1] if net else []
    best = ""
    for i in range(1, len(parts) + 1):
        pre = "/".join(parts[:i])
        if pre in sealed:
            best = pre
    return best


def _renamed(net, src, dst):
    """``net`` (a net of unit ``src``, or a lane pair of them) as the same net of unit ``dst``;
    ``dst`` "" gives the name relative to ``src``. None when a part is outside ``src``."""
    out = []
    for part in re.split(r"([|+])", net):
        if part in ("|", "+", ""):
            out.append(part)
        elif part.startswith(src + "/"):
            out.append((dst + "/" if dst else "") + part[len(src) + 1:])
        else:
            return None
    return "".join(out)


class _UnitTurn:
    """A sealed unit's frame-relative terms (2.1.32): plain, or, for a unit turned 180 degrees
    (``half``), the terms of its unturned frame, so a turned twin keys and stores alike."""

    def __init__(self, frame, rot):
        self.x0, self.y0, x1, y1 = frame[0], frame[1], frame[2], frame[3]
        self.w, self.h = x1 - self.x0, y1 - self.y0
        self.half = int(rot or 0) % 4 == 2

    def point(self, x, y):
        x, y = x - self.x0, y - self.y0
        return (self.w - x, self.h - y) if self.half else (x, y)

    def point_abs(self, x, y):
        if self.half:
            x, y = self.w - x, self.h - y
        return x + self.x0, y + self.y0

    def tile(self, t):
        x, y = t[0] - self.x0, t[1] - self.y0
        return (self.w - 1 - x, self.h - 1 - y) if self.half else (x, y)

    def rect(self, r):
        a0, b0, a1, b1 = r[0] - self.x0, r[1] - self.y0, r[2] - self.x0, r[3] - self.y0
        return (self.w - a1, self.h - b1, self.w - a0, self.h - b0) if self.half             else (a0, b0, a1, b1)

    def d16(self, d):
        return None if d is None else ((int(d) + 8) % 16 if self.half else d)

    def h4(self, h):
        return (h + 2) % 4 if self.half else h


def unit_key(flat, lay, cat, js, u, sealed, mine, ground, terrain, child_keys=(), seeds=None,
             settings=(), *, ctx):
    """The compile key of sealed unit ``u``: ``unit_parts`` as one sha (20 hex), or None when a
    net's name is not the unit's own."""
    parts = unit_parts(flat, lay, cat, js, u, sealed, mine, ground, terrain, child_keys, seeds,
                       settings, ctx=ctx)
    return None if parts is None else key_of_parts(parts)


def key_of_parts(parts):
    """The key of ``unit_parts``' list: the sha of its values in order."""
    return hashlib.sha1(repr([v for _n, v in parts]).encode("utf-8")).hexdigest()[:20]


def part_shas(parts):
    """{part name: a short sha of its value} for ``unit_parts``' list: the store keeps them with
    an entry, so the next build can say which part of a unit changed (``parts_differ``). A net's
    part is split into what it holds (``net x/items``, ``net x/starts``, ...)."""
    out = {}
    for name, v in parts:
        if name.startswith("net ") and isinstance(v, tuple) and len(v) == len(_NET_PART_NAMES):
            for sub, w in zip(_NET_PART_NAMES, v):
                out[f"{name}/{sub}"] = hashlib.sha1(repr(w).encode("utf-8")).hexdigest()[:12]
        else:
            out[name] = hashlib.sha1(repr(v).encode("utf-8")).hexdigest()[:12]
    return out


def parts_differ(mine, theirs):
    """The part names whose shas differ between two ``part_shas`` (a name only one has counts)."""
    return sorted(n for n in set(mine) | set(theirs) if mine.get(n) != theirs.get(n))


#: what a net's part of ``unit_parts`` holds, in order (``part_shas`` names them)
_NET_PART_NAMES = ("name", "items", "starts", "goals", "taps", "sources", "reserved", "lanes",
                   "skip", "fluid", "straight", "wide", "pin", "m2m", "parts", "seed")


def unit_parts(flat, lay, cat, js, u, sealed, mine, ground, terrain, child_keys=(), seeds=None,
               settings=(), *, ctx):
    """The compile key of sealed unit ``u`` (3.1, the one key of the compile store,
    ``fkcore.compiled``): a sha over everything its own nets ``mine`` are laid to, relative to
    its frame -- ``compiled.ROUTER``, the frame's size, the instances placed in it (the module's
    source and parameters, as they elaborate), every entity standing in it (machines, Literals,
    its children's routes, a held route), the keys of the sealed units inside it
    (``child_keys``: [(relative path, key)]), the catalog's version and the footprint of every entity name in
    the frame, the terrain in it, the router's ``settings`` (hand, ribbon tiers, pipe), and each
    net's ends, items, lanes and seed (``seeds``: {net: carriers}). Two units with one key are
    laid the same. -> [(part name, value)], the key's parts in order (``key_of_parts`` hashes
    them; ``part_shas`` names each for the reader), or None when a net's name is not the unit's
    own."""
    x0, y0, x1, y1, _tiles = sealed[u]
    rec = lay.insts.get(u)
    rel = {n: _renamed(n, u, "") for n in mine}
    if rec is None or any(r is None for r in rel.values()):
        return None

    def key_of(k):
        return k[len(u) + 1:] if k.startswith(u + "/") else "^" + k

    tf = _UnitTurn(sealed[u], rec.rot)
    tile, rect = tf.tile, tf.rect

    # 2.1.32: a unit turned 180 degrees is keyed in its unturned frame (a `>` bay's chains are
    # its unturned twin's, turned): its routes are stored unturned (``_store_save``)
    parts = [("router", compiledmod.ROUTER), ("width", x1 - x0), ("height", y1 - y0),
             ("kind", rec.kind), ("rot", 0 if tf.half else rec.rot),
             ("children", sorted(child_keys, key=repr)), ("settings", repr(settings))]
    if len(_tiles) != (x1 - x0) * (y1 - y0):
        # 41-hull: a polygon frame keys by its tiles too (relative to its box, as the unit's
        # frame is); a box adds nothing, so every rectangle keys as before
        parts.append(("frame", sorted(tile(t) for t in _tiles)))
    kids = []
    for p, r in lay.insts.items():
        if not p.startswith(u + "/"):
            continue
        if tf.half:
            inst = flat.insts.get(p)
            try:
                if r.kind == "Literal" and inst is not None and inst.literal is not None:
                    w, h = inst.literal[1]
                    if r.rot % 2:
                        w, h = h, w
                    box = (int(r.x), int(r.y), int(r.x) + w, int(r.y) + h)
                else:
                    box = frame_of(flat, lay, p, cat)
                fx0, fy0, _fx1, _fy1 = tf.rect(box)
            except Exception:                 # noqa: BLE001 (a child with no frame: no key)
                return None
            kids.append((p[len(u) + 1:], r.kind, sorted(r.params.items()), fx0, fy0,
                         (r.rot + 2) % 4))
        else:
            kids.append((p[len(u) + 1:], r.kind, sorted(r.params.items()), r.x - x0, r.y - y0,
                         r.rot))
    parts.append(("instances", sorted(kids)))
    # 2.1.35: a rail or signal another module owns (a shared lane's ramp, the planned signals)
    # is left out of the key: it differs from twin to twin at the frame's edge, and ``_fits``
    # still rejects a moved route that would stand on it
    # 3.1.4: the unit's own nets' carriers are not in its key: a unit whose routes stand keys
    # as a fresh twin of it does (the key is what the routes are laid to, not the routes)
    own = set(mine)
    standing = sorted((e.name,) + tf.point(e.x, e.y) + (tf.d16(e.dir) if e.dir is not None
                                                        else -1,)
                      for e in _near(ground, x0, y0, x1, y1)
                      if x0 <= e.x < x1 and y0 <= e.y < y1
                      and not ("rail" in e.name and not e.key.startswith(u + "/"))
                      and not _own_carrier(e, own))
    parts.append(("standing", standing))
    # 3.1: the catalog facts the routes are laid against: its version and each name's footprint
    facts = [getattr(cat, "version", None)]
    for name in sorted({s[0] for s in standing}):
        try:
            facts.append((name, cat.size(name)))
        except Exception:                 # noqa: BLE001 (a name the catalog has no row for)
            facts.append((name, None))
    parts.append(("catalog", facts))
    if terrain:
        parts.append(("terrain", sorted(tile((x, y)) for x in range(x0, x1)
                                        for y in range(y0, y1) if (x, y) in terrain)))
    for n in sorted(mine, key=lambda m: rel[m]):
        j = js[n]
        items = sorted(i for m in fkpmod.net_names(n) if m in flat.nets for i in flat.nets[m].items)
        parts.append((f"net {rel[n]}", (rel[n], items,
                      sorted((tile(t), tf.h4(h)) for t, h in j.starts),
                      sorted((tile(t), tf.h4(h)) for t, h in j.goals),
                      sorted((key_of(k), rect(r)) for k, r in j.taps),
                      sorted((key_of(k), rect(r)) for k, r in j.sources),
                      sorted(tile(t) for t in j.reserved),
                      sorted((tile(t), sorted((ln, sorted(v)) for ln, v in need.items()),
                              sorted((tf.h4(h), sorted((ln, sorted(v)) for ln, v in held.items()))
                                     for h, held in feeds))
                             for t, (need, feeds) in j.lanes.items()),
                      j.skip, j.fluid, j.straight, j.wide, j.pin, j.m2m is not None,
                      len(j.parts),
                      # 3.1: a seed (fk seed) is an input of the net: it is in the key
                      sorted((key_of(e.key), e.name) + tf.point(e.x, e.y) + (tf.d16(e.dir)
                                                                              if e.dir is not None
                                                                              else -1,)
                             for e in (seeds or {}).get(n, ())))))
    # 3.9.5: how many inserters each link is laid with is an input of the routes. Only a link
    # of more than one is named, so a unit with none keys as before and its stored routes stand;
    # one whose links grow (or shrink) is laid again
    sizing, options = [], []
    for n in sorted(mine, key=lambda m: rel[m]):
        j = js[n]
        got = sorted({(key_of(k), ctx.taps[(n, k)]) for k, _r in list(j.taps) + list(j.sources)
                      if ctx.taps.get((n, k), 1) > 1})
        links = sorted((key_of(s), key_of(t), _link_k(n, s, t, ctx=ctx)) for s, _r in j.sources
                       for t, _r2 in j.taps if _link_k(n, s, t, ctx=ctx) > 1)
        if got or links:
            sizing.append((rel[n], got, links))
        # 5.0 step 2.3: the lane search lays a machine end's hands from its option list, which
        # comes of its flow (no cap, so ``ctx.taps`` no longer says it all: 20/s and 30/s both
        # count six there and lay 8 and 11 hands). Only an end of more than one hand is named
        ends = sorted((key_of(k),) + part for side, row in (("in", j.taps), ("out", j.sources))
                      for k, r in row
                      for part in [_options_part(cat, n, k, side, r, ctx=ctx)] if part is not None)
        if ends:
            options.append((rel[n], ends))
    if sizing:
        parts.append(("sizing", sizing))
    if options:
        parts.append(("hand options", options))
    # 5.0 step 2.3: the options stage's settings are an input of every hand laid; the defaults
    # are not named, so a unit routed under them keys as before. Step 7: they are the ladders
    # that reach the unit (``RouteCtx.key_part``)
    ladders = ctx.key_part(u)
    if ladders:
        parts.append(("ladders", ladders))
    return parts


def _twin_routes(lay, sealed, own_all, routes_of, src, dst):
    """Unit ``src``'s routes (``routes_of``) as unit ``dst``'s, moved to its frame (turned when
    the two stand turned apart, 2.1.32); None when ``src``'s are not all there."""
    routes = routes_of(src)
    if routes is None:
        return None
    if lay.insts[src].rot % 4 == lay.insts[dst].rot % 4:
        return _moved_routes(routes, own_all[src], src, sealed[src], dst, sealed[dst])
    rel = _unit_rel(routes, src, sealed[src], lay.insts[src].rot)
    return None if rel is None else _unit_abs(rel, dst, sealed[dst], lay.insts[dst].rot)


def _own_carrier(e, own):
    """``e`` is a carrier of one of the nets ``own`` (its owner is ``~net``; a lane pair's
    ``~a|b`` counts for the pair and for either member)."""
    o = e.owner
    if not o.startswith("~"):
        return False
    o = o[1:]
    return o in own or any(m in own for m in fkpmod.net_names(o))


def _moved_entity(e, net, new_net, dx, dy, src, dst):
    """Carrier ``e`` of ``net`` (unit ``src``'s) as the same carrier of ``new_net`` (unit
    ``dst``'s), moved by (dx, dy); None when its key or its ``net=`` is not the unit's own. The
    ``net=`` is renamed as written: an inserter of a lane pair says ``a+b``, its belts ``a|b``."""
    head = f"~{net}"
    if not e.key.startswith(head):
        return None
    attrs = dict(e.attrs)
    if "net" in attrs:
        attrs["net"] = _renamed(attrs["net"], src, dst)
        if attrs["net"] is None:
            return None
    return fkpmod.Entity(f"~{new_net}{e.key[len(head):]}", e.name, e.x + dx, e.y + dy, e.dir,
                         attrs)


def _moved_routes(added, nets, src, src_frame, dst, dst_frame):
    """The routes unit ``src`` laid this build (``added``, its ``nets``), moved to unit ``dst``'s
    frame and renamed to its nets: -> {net: carriers}, or None when one is missing."""
    dx, dy = dst_frame[0] - src_frame[0], dst_frame[1] - src_frame[1]
    out = {}
    for n in nets:
        new = _renamed(n, src, dst)
        if n not in added or new is None:
            return None
        ents = [_moved_entity(e, n, new, dx, dy, src, dst) for e in added[n]]
        if any(e is None for e in ents):
            return None
        out[new] = ents
    return out


class _Buckets:
    """Entities by place (2.1.33, lab FRICTION 35): ``near(x0, y0, x1, y1)`` yields every entity
    whose position may lie in the box, from 32-tile buckets. A megabase loop's ~700 sealed units
    each scanned the whole ground to key and fit their compiled routes."""
    S = 32

    def __init__(self, ents=()):
        self.b = {}
        self.extend(ents)

    def extend(self, ents):
        for e in ents:
            self.b.setdefault((math.floor(e.x) // self.S, math.floor(e.y) // self.S),
                              []).append(e)

    def near(self, x0, y0, x1, y1):
        s = self.S
        for bx in range(math.floor(x0) // s, math.floor(x1) // s + 1):
            for by in range(math.floor(y0) // s, math.floor(y1) // s + 1):
                yield from self.b.get((bx, by), ())

    def __iter__(self):
        for ents in self.b.values():
            yield from ents


def _near(ground, x0, y0, x1, y1):
    """The entities of ``ground`` (a list, or ``_Buckets``) that may lie in the box."""
    return ground.near(x0, y0, x1, y1) if isinstance(ground, _Buckets) else ground


def _fits(cat, got, ground, frame, blocked, terrain, claimed, mine):
    """True when the moved routes ``got`` ({net: carriers}) stand in ``frame`` on free tiles: no
    entity of ``ground`` there, no terrain, no blocked frame, no tile another net's direct
    insertion claims (``claimed``: tile -> nets; ``mine``: the unit's own nets)."""
    x0, y0, x1, y1, _tiles = frame
    occ = set()
    for e in _near(ground, x0 - 3, y0 - 3, x1 + 3, y1 + 3):
        if x0 - 3 <= e.x < x1 + 3 and y0 - 3 <= e.y < y1 + 3:
            occ |= fkpmod.tiles_of(cat, e)
    for ents in got.values():
        for e in ents:
            for t in fkpmod.tiles_of(cat, e):
                if not (x0 <= t[0] < x1 and y0 <= t[1] < y1) or t in occ or t in terrain \
                        or t in blocked or claimed.get(t, mine) - mine:
                    return False
    return True


def _prefixed(rel, u):
    """A net name relative to unit ``u`` (``x|y``, ``x+y``) as ``u``'s own (``u/x|u/y``)."""
    return re.sub(r"(^|[|+])", lambda m: m.group(1) + u + "/", rel)


def _unit_rel(routes, u, frame, rot=0):
    """Sealed unit ``u``'s routes ({net: carriers}) in its own terms: its nets' names relative to
    it, the carriers relative to its frame (unturned, ``_UnitTurn``): the compiled store's form.
    -> {rel net: [[tag, name, x, y, dir, attrs, own net]]}, or None when one is not its own."""
    tf = _UnitTurn(frame, rot)
    nets = {}
    for n, ents in routes.items():
        rel = _renamed(n, u, "")
        head = f"~{n}"
        if rel is None or any(not e.key.startswith(head) for e in ents):
            return None
        own = [_renamed(e.attrs["net"], u, "") if "net" in e.attrs else "" for e in ents]
        if any(o is None for o in own):
            return None
        nets[rel] = [[e.key[len(head):], e.name, *tf.point(e.x, e.y), tf.d16(e.dir),
                      {k: v for k, v in e.attrs.items() if k != "net"}, o]
                     for e, o in zip(ents, own)]
    return nets


def _unit_abs(nets, u, frame, rot=0):
    """``_unit_rel``'s inverse: the routes of unit ``u`` in its frame, turned as it is."""
    tf = _UnitTurn(frame, rot)
    out = {}
    for rel, ents in nets.items():
        net = _prefixed(rel, u)
        got = []
        for tag, name, x, y, d, attrs, own in ents:
            attrs = dict(attrs)
            if own:
                attrs["net"] = _prefixed(own, u)
            ax, ay = tf.point_abs(x, y)
            got.append(fkpmod.Entity(f"~{net}{tag}", name, ax, ay, tf.d16(d), attrs))
        out[net] = got
    return out


def _store_differs(store, module, ckey, parts):
    """How unit ``module``'s key ``ckey`` (its ``part_shas``) differs from the store's last
    entry of the module (``current``): -> (that entry's key, [part names]), or None when the
    module has no entry with parts, or the current one is this key."""
    out = getattr(store, "out", None)
    cur = compiledmod.current(out, module) if out else None
    if not cur or cur == ckey:
        return None
    theirs = (store.inputs(module, cur) or {}).get("parts") if hasattr(store, "inputs") else None
    if not theirs:
        return None
    return cur, parts_differ(parts or {}, theirs)


def _store_save(store, ckey, module, u, frame, routes, rot=0, inputs=None):
    """Write sealed unit ``u``'s routes ({net: carriers}) to the compile store
    (``compiled.Store``), relative to its frame (unturned), under ``module`` and its key. -> 1
    when written, 0 when the key was there already or the store can't be written."""
    nets = _unit_rel(routes, u, frame, rot)
    if nets is None:
        return 0
    return store.save(module, ckey, u, nets, inputs)


def _store_load(store, ckey, module, u, frame, rot=0):
    """Sealed unit ``u``'s routes from the compile store under ``module`` and ``ckey``, moved to
    its frame: -> {net: carriers}, or None when the store has none it may take."""
    nets = store.load(module, ckey)
    if nets is None:
        return None
    return _unit_abs(nets, u, frame, rot)


def _module_of(flat, lay, u):
    """The module name sealed unit ``u`` is an instance of (the store's folder)."""
    inst = flat.insts.get(u)
    if inst is not None and (inst.module or inst.kind):
        return compiledmod.module_name(inst.module or inst.kind)
    return compiledmod.module_name(lay.insts[u].kind)


def route_layout(flat, lay, cat, bounds=None, margin=4, retries=None, limit=60000,
                 blocked=(), hand=None, patch=None, ug=None, m2m=False, group_budget=None,
                 group_max=None, first=(), skip=(), memo=None, again=(), on_net=None,
                 on_reach=None, seeds=None, retry="changed", pipe=None, store=None,
                 keep=(), stale=None, regions=(), pinned_hand=None, hand_size=None,
                 costs=None, standing=None, manual=(), ladders=None) -> Routed:
    """``_route_layout`` with direct insertion by ``hand`` (a short inserter) instead of the
    fast one; long-handed ones still go where only they reach. ``pinned_hand`` (3.9.5): the
    design pinned ``hand`` (``route --hand inserter``, which the ``hands`` step never raises), so
    each link's inserters are counted in it; False when ``hand`` is only the lowest rung of
    ``--hand any`` (``hands`` raises it), so they are counted in the best rung; None (a caller
    that doesn't say): pinned when ``hand`` is given and is not the fast inserter. ``hand_size``
    (3.9.6): the force's (hand, bulk hand) the links are counted at; default (1, 1). ``ug``: the fastest belt tier a
    ribbon's tunnels may have (yellow, red, blue, turbo; default yellow): a ribbon reaches as far
    as it, and lays each tunnel with the slowest tier that reaches it (2.1 ribbon tunnels).
    ``m2m`` (2.1, ``route --m2m``): a net with two or more drivers and two or more consumers
    whose flow is above one lane (or whose ``width`` above 2 asks for that many lanes) is laid by
    ``fkcore.m2m`` and gets a ``MAXFLOW`` line; without it nothing changes. ``m2m="left"``: on
    the left lane only (version 1); otherwise on both lanes (2.1.21).

    3.0, the build script's routing policy: ``group_budget`` / ``group_max`` (GROUP_BUDGET,
    GROUP_MAX; a budget of 0 lays every net once and alone), ``first``: net names or patterns
    (``fnmatch``, ``mall/*``) laid first, in that order; ``skip``: nets or patterns the router
    leaves to the player (reported ``manual``; a failure only where carriers of the player's
    stand for it and the judge finds them at fault), ``manual``: the nets a net file leaves to
    the player the same way (``status: manual``). ``memo``: the last build's
    ``Routed.memo``; a net in it whose ends and ground are as they were then is not searched again
    (it fails with its last reason), unless ``again`` (names or patterns) names it.

    3.0, the design database on disk (``fkcore.design``): ``on_net(net, status, carriers, why,
    seconds)`` is told each net the moment it lands (routed or unrouted), so a build that stops
    leaves what it finished; ``on_reach(net, which, k, n)`` is asked as the router reaches a net,
    and may answer carriers to take as they stand (a net the player held while the build ran).
    ``seeds``: {net: carriers the player pinned} (``fk seed``), each such net laid through its
    seed (``_route_seeded``). ``retry`` (``route --retry-failed``): a net that failed last build is
    searched again when its ground ``changed`` (the default), ``always``, or ``never`` (until
    ``again`` names it or the player unroutes it). ``pipe``: (pipe, pipe-to-ground) the fluid
    nets are laid with (``fluid_route.material``; default the iron ones). ``store`` (a folder,
    or None): the compiled sealed modules (PLAN-3.0 §4), read and written (``_route_layout``).
    ``keep`` (67-router-keep R4, ``route --keep standing``): the nets of ``patch`` whose committed
    route is kept or patched, never laid again whole: one the patch can't mend stands as it is and
    its net fails (``_standing``), as ``fk hold`` holds a net. ``stale``: {net: why} of the routes
    in ``patch`` the caller knows no longer serve (a port moved): judged faulty whatever the
    connect judge says of them. ``regions`` (PLAN-FOOTPRINT, ``route --avoid/--within``):
    [(mode "avoid" | "within", Frame in the factory frame, label, net patterns or ())]: the
    nets outside sealed modules a region names keep off its tiles (avoid) or stand only on
    them (within; ``_region_ground``). ``costs`` (4.0.17, ``route --cost``): {belt, turn, ug,
    split: price} the search weighs routes by for this call (``parse_costs``; ``PRICE_KEYS``),
    over ``steiner.COSTS``; a net or module searched at other prices than its memo or store
    entry is searched again (``price_part``). ``standing`` (4.0.33, ``terrain.frame_fluid``):
    (tiles, pipe-to-ground ends) of the standing fluid carriers that are no entity of ``lay``
    (they are tiles of ``blocked``): the fluid nets lay no pipe where it would join one
    (``RouteCtx.standing_pipes``). ``ladders`` (5.0 step 7): {"" | module path | net:
    ``ladder.Ladder``}, the choices of the build, a module or a net over the defaults
    (``RouteCtx.ladder_of``); None: the ones ``flat``'s source writes (``rungs.resolve``).

    The settings of the call are one ``ladder.RouteCtx`` (``route_ctx``), made here and handed
    down to every search; no module global is set, so nothing is put back on return."""
    over = parse_costs(costs)
    if ladders is None:
        # W15: the ladders the source writes (a net's width, lane and accept words, the
        # `ladder` lines); a caller with a build script or net files resolves its own
        # (``rungs.resolve``, as ``flow`` does)
        from . import rungs as rungsmod
        ladders = rungsmod.resolve(flat)
    policy = dict(group_budget=group_budget, group_max=group_max, first=tuple(first or ()),
                  skip=tuple(skip or ()), memo=memo or {}, fresh=tuple(again or ()),
                  on_net=on_net, on_reach=on_reach, seeds=dict(seeds or {}), retry=retry,
                  keep=frozenset(keep or ()), stale=dict(stale or {}),
                  regions=tuple(regions or ()), manual=tuple(manual or ()))
    ctx = route_ctx(cat, hand=hand, pinned_hand=pinned_hand, hand_size=hand_size, ug=ug, m2m=m2m,
                    costs=over, ladders=ladders, pipe=pipe, standing=standing)
    res = _route_layout(flat, lay, cat, bounds, margin, retries, limit, blocked, patch,
                        store=store, **policy, ctx=ctx)
    res.sizing = {"taps": dict(ctx.taps), "need": dict(ctx.need), "hand": ctx.hand_rate}
    return res


def route_ctx(cat, hand=None, pinned_hand=None, hand_size=None, ug=None, m2m=False, costs=None,
              ladders=None, pipe=None, standing=None) -> RouteCtx:
    """The settings one ``route_layout`` runs with (``fkcore.ladder.RouteCtx``), from its
    arguments: ``hand``, ``pinned_hand``, ``hand_size``, ``ug``, ``m2m`` and ``costs`` as
    ``route_layout`` documents them; ``ladders``: {"" | module path | net: Ladder} over the
    defaults; ``pipe`` and ``standing``: the fluid router's (the names it lays, the standing
    carriers that are no entity). The sizing (``taps``, ``need``, ``hand_rate``) and the inserter vectors
    (``arms``) are the design's: ``_route_layout`` fills them in before it searches."""
    from . import ribbons as ribmod
    over = parse_costs(costs)
    ctx = RouteCtx()
    if hand and hand != "fast-inserter":
        if _REACH.get(hand) != 1:
            short = ", ".join(sorted(n for n, r in _REACH.items() if r == 1))
            raise ValueError(f"hand is a short inserter ({short}), got {hand!r}")
        ctx.hands = ((hand,), (hand, "long-handed-inserter"))
    ctx.ug_tiers = ribmod.ug_tiers(cat, ug or "yellow")
    ctx.m2m = "left" if m2m == "left" else bool(m2m)
    ctx.hand_size = tuple(int(v) for v in hand_size) if hand_size else (1, 1)
    if pinned_hand is None:
        pinned_hand = bool(hand) and hand != "fast-inserter"
    ctx.pinned = hand if pinned_hand and hand else None
    if over:
        over = dict(over, ug_open=ug_open(dict(ctx.costs, **over)))
    ctx.costs.update(over)
    # 5.0: the lane search's driver hand (``hand``) is a tap by another name: priced with it
    ctx.lane_costs.update(over, **({"hand": over["tap"]} if "tap" in (over or {}) else {}))
    if steinermod.carry_on(ctx.costs):
        # 4.1: what one carry inserter passes, onto a belt, at the force's hand sizes
        from . import lanes as lanesmod
        name = hand if hand and _REACH.get(hand) == 1 else _sizing_hand(cat, ctx=ctx)
        rate = lanesmod.inserter_rate(name, ctx.hand_size[0], ctx.hand_size[1], onto_belt=True,
                                      cat=cat)
        ctx.costs.update(carry_name=name, carry_rate=rate or ctx.costs["carry_rate"])
    if ladders:
        ctx.ladders.update(ladders)
    if pipe:
        ctx.pipe = tuple(pipe)
    if standing:
        ctx.standing_pipes = (tuple(sorted((tuple(t), tuple(s)) for t, s in standing[0])),
                              tuple(sorted((tuple(t), int(d)) for t, d in standing[1])))
    return ctx


def parse_costs(spec):
    """``route --cost`` (``belt=2,ug=8,split=5``) -> {key: price}; ValueError on a key not in
    ``PRICE_KEYS`` or a price that is not a number above 0. A dict passes through checked."""
    if not spec:
        return {}
    pairs = spec.items() if isinstance(spec, dict) else \
        [p.split("=", 1) if "=" in p else (p, "") for p in str(spec).split(",") if p.strip()]
    out = {}
    for k, v in pairs:
        k = str(k).strip()
        if k not in PRICE_KEYS and k not in PRICE_ITEMS and k != "belts":
            raise ValueError(f"route --cost KEY=PRICE,... with KEY one of {', '.join(PRICE_KEYS)}, "
                             f"belts, or an item ({', '.join(PRICE_ITEMS)}), got {k!r}")
        try:
            price = float(v)
        except (TypeError, ValueError):
            raise ValueError(f"route --cost {k}=PRICE needs a number, got {v!r}") from None
        if not (price > 0 and math.isfinite(price)):
            raise ValueError(f"route --cost {k}={v}: a price above 0")
        if k == "belts":                 # every belt item, at N times its default price
            for b in ("belt", "ug", "split"):
                out[b] = _DEFAULT_COSTS[b] * price
            continue
        for key in PRICE_ITEMS.get(k, (k,)):
            out[key] = price
    return out


def price_part(*, ctx):
    """The search's prices that differ from the defaults, as ((key, price), ...): () at the
    defaults, so the memo and compile keys of the builds before ``route --cost`` stand. A net or
    a module searched at other prices is searched again."""
    return tuple((k, float(ctx.costs[k])) for k in PRICE_KEYS if ctx.costs[k] != _DEFAULT_COSTS[k])


def price_lines(over):
    """The route step's lines for ``route --cost`` (``over``: parse_costs' dict): the prices it
    searched at, and a warning when one runs below the search's distance guess (1 a tile)."""
    if not over:
        return []
    k = dict(_DEFAULT_COSTS, **over)
    reach = int(k["max_ug"])
    out = ["route --cost: belt %g a tile, turn %g, underground pair %g, splitter %g (defaults %g, "
           "%g, %g, %g); a pair costs %g belt tiles, %s"
           % (k["belt"], k["turn"], k["ug"], k["split"], _DEFAULT_COSTS["belt"],
              _DEFAULT_COSTS["turn"], _DEFAULT_COSTS["ug"], _DEFAULT_COSTS["split"],
              k["ug"] / k["belt"],
              f"so tunnels go over open ground too (a jump spans up to {reach})" if ug_open(k)
              else f"so tunnels go only under what stands (over open ground a pair pays when it "
                   f"costs under {reach} belt tiles)")]
    if k["belt"] < 1 or k["ug"] < reach:
        out.append("COST_BELOW_GUESS route --cost: a belt below 1 a tile, or an underground pair "
                   f"below {reach} (1 a tile over its longest jump), is cheaper than the search's "
                   "distance guess: a route it finds may cost more than the cheapest")
    return out


def ug_open(k):
    """True when prices ``k`` make an underground pair over open ground cheaper than the belts of
    its longest jump (ug < max_ug * belt): the search then offers it there too. Never at the
    default prices, so a route without ``--cost`` searches as before."""
    return float(k["ug"]) < int(k["max_ug"]) * float(k["belt"])


def _named(net, patterns):
    """True when ``net`` matches one of ``patterns`` (names or ``fnmatch`` patterns)."""
    return any(net == p or fnmatchcase(net, p) for p in patterns)


# -- negotiation (PathFinder): nets share ground at a price until none overlaps ---------------------
#: rounds, the price of a tile another net holds (x2 each round), the history a contested tile adds
NEG_ROUNDS, NEG_PRES, NEG_GROW, NEG_HIST = 8, 1.0, 2.0, 1.0


def negotiate_on():
    """FK_NEGOTIATE=1: route_layout negotiates before its passes (opt-in while it is measured)."""
    return os.environ.get("FK_NEGOTIATE", "0") == "1"


def _holds(cat, laid):
    """(the resources a net's carriers hold, the resources they forbid another net: those, the
    tiles their belts point into, the tiles their hands reach; their tunnels' spans per axis) --
    ``_ground``'s and ``_ug_spans``' rules for one net. PLAN-4.0 N4: a belt's resource is a lane
    slot ``(x, y, lane)`` for each lane its ``net=`` holds (``A|B`` both, ``A|`` the left, a V1
    net both); everything else (an underground, a splitter, an inserter, a front tile, a hand's
    reach) is the tile ``(x, y)``, and a tile forbidden covers both its slots. Two nets holding
    one belt tile on different lanes do not clash: a rider on a host's free lane lays no carrier
    of its own there (its hold is the slot it rides; a belt laid there is an entity and forbids
    the whole tile)."""
    on, forbid = set(), set()
    for e in laid:
        ts, fs, hs, _ins = _ent_ground(cat, e)
        if e.name == "transport-belt":
            lanes = fkpmod.net_lanes(e.attrs.get("net"))
            held = [ln for ln in ("L", "R") if lanes is None or lanes.get(ln)]
            on.update((t[0], t[1], ln) for t in ts for ln in held)
        else:
            on.update(ts)
        forbid.update(ts)
        forbid.update(fs)
        forbid.update(hs)
    return on, forbid, _ug_spans(cat, laid)


def _tile_of(res):
    """The tile of a negotiation resource: a lane slot's or the tile itself."""
    return (res[0], res[1])


def _negotiate(flat, cat, js, order, ribs, base_ents, net_frames, claims, rib_of, joints, limit,
               terrain, region_of=None, *, ctx):
    """Every net routed as if alone but for a price: on the hard ground (the layout, ribbons,
    terrain, claims), a belt may go where another net's route is, paying (1 + history) *
    (1 + pres * nets there) - 1 a tile (``soft``; its tree and hub only, never a splitter or a
    tap). A clash: a net's carrier on a resource another net's route forbids (``_holds``: a
    belt's lane slots, every other carrier's tile), or two nets' tunnels overlapping on one
    axis. The price and the history are per tile (the kernel's ``soft`` is), the most of the
    tile's slots. Round by round the clashing nets are routed again, ``pres`` doubling
    and every contested tile's history growing, until none clashes (PathFinder); a net that
    cannot move (a straight belt, a pair) keeps its tiles and the others go round it. Nets still
    clashing after ``NEG_ROUNDS`` are laid again on hard ground, in order, each seeing the rest.
    Ribbons are laid first, on hard ground, as a pass lays them. -> the pass loop's ``best``."""
    from . import ribbons as ribmod
    added, failed, how, rlines = {}, {}, {}, {}
    hard = list(base_ents)
    plain = []

    def avoid_of(net):
        out = set()
        for other, tiles in claims.items():
            if other != net and rib_of.get(other) != net:
                out |= tiles
        out -= claims.get(net, set())            # Rory 11-11: a hand two nets share
        if region_of is not None:                # PLAN-FOOTPRINT wave 2: FK_NEGOTIATE too
            for m in (ribs[net].nets if net in ribs else (net,)):
                out |= region_of(m)
        return out

    for key in order:
        if key not in ribs:
            plain.append(key)
            continue
        rib = ribs[key]
        fnet, bnet = net_frames(rib.nets[0])
        got, why, summary = ribmod.route(cat, rib, hard, fnet, js, bnet, limit, terrain,
                                         avoid_of(key), joints, ctx=ctx)
        if got is None:
            for m in rib.nets:
                if js[m].skip is None:
                    failed[m] = why
            continue
        for m, laid in got.items():
            added[m] = laid
            how[m] = why[m]
            hard += laid
        rlines[key] = summary

    routes, holds, hist = {}, {}, {}
    total = {}                       # resource (a lane slot or a tile) -> nets whose routes forbid it

    def hold(net, h):
        old = holds.pop(net, None)
        if old is not None:
            for t in old[1]:
                total[t] -= 1
                if not total[t]:
                    del total[t]
        if h is not None:
            holds[net] = h
            for t in h[1]:
                total[t] = total.get(t, 0) + 1

    todo, rounds, clash = list(plain), 0, set()
    for rnd in range(NEG_ROUNDS):
        rounds = rnd + 1
        pres = NEG_PRES * NEG_GROW ** rnd
        for k, net in enumerate(todo):
            _progress(rnd, k, todo, net, which="negotiate")
            fnet, bnet = net_frames(net)
            avoid = avoid_of(net)
            mine = holds[net][1] if net in holds else ()
            soft = {}                    # _route_in keeps what its own ground blocks out of it
            for res, n in total.items():
                n -= res in mine
                if n > 0:
                    t = _tile_of(res)
                    soft[t] = max(soft.get(t, 0.0),
                                  (1.0 + hist.get(t, 0.0)) * (1.0 + pres * n) - 1.0)
            got, why = _route_one(cat, js[net], hard, fnet, js, bnet, limit, terrain, avoid,
                                  allow=joints, soft=soft, ctx=ctx)
            if got is not None and (js[net].wide or js[net].pin or _pair(net)):
                got = _serving_only(flat, cat, js[net], hard, got)
            if got is None:
                routes.pop(net, None)
                hold(net, None)
                failed[net] = why
                continue
            failed.pop(net, None)
            routes[net], how[net] = got, why
            hold(net, _holds(cat, got))
        # a clash: a net's carrier on a tile another net's route forbids (its own ends excepted:
        # _ground frees those for it)
        owners, tunnels = {}, ({}, {})
        for net, (_on, forbid, spans) in holds.items():
            for res in forbid:
                owners.setdefault(res, []).append(net)
            for ax in (0, 1):
                for t in spans[ax]:
                    tunnels[ax].setdefault(t, []).append(net)
        clash, bad = set(), set()
        for a, (on, _forbid, _spans) in holds.items():
            ends = set(js[a].ends())
            for res in on:
                if _tile_of(res) in ends:
                    continue
                others = [b for b in list(owners.get(res, ())) + list(owners.get(_tile_of(res), ()))
                          if b != a]
                if others:
                    clash.add(a)
                    clash.update(others)
                    bad.add(_tile_of(res))
        for ax in (0, 1):
            for t, nets in tunnels[ax].items():
                if len(set(nets)) > 1:
                    clash.update(nets)
                    bad.add(t)
        for t in bad:
            hist[t] = hist.get(t, 0.0) + NEG_HIST
        if not clash:
            break
        todo = [n for n in plain if n in clash or n in failed]

    # still overlapping: rip those up, lay them again on hard ground in order
    for net in clash:
        routes.pop(net, None)
        hold(net, None)
    for k, net in enumerate([n for n in plain if n in clash]):
        _progress(rounds, k, plain, net, which="negotiate: settle")
        fnet, bnet = net_frames(net)
        ents = hard + [e for laid in routes.values() for e in laid]
        got, why = _route_one(cat, js[net], ents, fnet, js, bnet, limit, terrain, avoid_of(net),
                              allow=joints, ctx=ctx)
        if got is not None and (js[net].wide or js[net].pin or _pair(net)):
            got = _serving_only(flat, cat, js[net], ents, got)
        if got is None:
            failed[net] = why
            how.pop(net, None)
            continue
        failed.pop(net, None)
        routes[net], how[net] = got, why
    for net in plain:
        if net in routes:
            added[net] = routes[net]
    _NEG_LAST.clear()
    _NEG_LAST.update(rounds=rounds, settled=len(clash), routed=len(added), failed=len(failed),
                     why={n: str(w)[:160] for n, w in failed.items()})
    # the last element (PLAN-ORGANIC R2): the contested tiles' history and the last round's pres,
    # what the layout's price field starts from
    return ((len(added), 0, 0), added, failed, how, rounds, list(order), [], rlines,
            (dict(hist), NEG_PRES * NEG_GROW ** max(0, rounds - 1), rounds))


#: the last negotiation's numbers: rounds, nets settled on hard ground, routed, failed
_NEG_LAST = {}


def _route_layout(flat, lay, cat, bounds=None, margin=4, retries=None, limit=60000,
                  blocked=(), patch=None, group_budget=None, group_max=None, first=(),
                  skip=(), memo=None, fresh=(), on_net=None, on_reach=None,
                  seeds=None, retry="changed", store=None, keep=frozenset(),
                  stale=None, regions=(), manual=(), *, ctx) -> Routed:
    """Route every net of ``flat`` that has no carriers in ``lay`` yet; -> Routed.

    5.0 (PLAN-ROUTER step 6, one contract): a net whose carriers are in ``lay`` already (a held
    or manual net file's, a route outside ``route --area``) is not searched, and it is judged
    as a route laid this run is (``_judge``: it joins its placed ends, leaks into no other net,
    its underground ends pair, it has no turn where the source says ``straight``). One at fault
    fails with the judge's reason, its carriers standing as they are; a leak between it and a
    committed route (``patch``) is its fault, and the committed route stands. ``manual``: the
    nets whose net file leaves them to the player (``status: manual``, with carriers or none
    yet), reported as the ones ``skip`` names are and never searched.

    The nets route per compile unit (PLAN-3.0 §4): each sealed module's own nets on their own,
    innermost first, then the rest. FK_NEGOTIATE=1 (3.0.1): a unit's nets are negotiated
    first, and each negotiated route is laid when its net comes up, if it still fits. A sealed
    module routed whole is compiled: a twin of it later in the build, or in a later build
    through ``store`` (a folder), takes its routes moved to the twin's frame.

    ``bounds`` (x0, y0, x1, y1) limits the search; default: the factory frame plus ``margin``
    tiles east and south (the frame starts at 0, 0). ``blocked``: ground no carrier may use,
    in the factory frame (terrain: water, cliffs). ``patch``: {net: its committed carriers} for
    nets none of whose ends moved (``route --only stale``): each stands as it is, is patched,
    or is routed again (``_standing``), before the nets with nothing laid are routed.

    3.0: each net is laid once, in order, and keeps what it laid; a net that fails gets its group
    try (GROUP_BUDGET), then one promoting search of its own. ``retries`` is not used any more
    (kept for callers)."""
    # the design's sizing and the force's inserter vectors: set once, before any search (the
    # context is this build's own, made by ``route_layout``)
    ctx.arms = armsmod.of()
    ctx.taps, ctx.need, ctx.hand_rate = _sizing(flat, cat, ctx=ctx)
    js = jobs(flat, lay, cat, ctx=ctx)
    flat._port_edges = port_edges(flat, lay, cat)   # 2.0.48: a port is an edge of its frame
    for name, job in js.items():                      # 2.0.49: a stack cell's nets go straight first
        job.straight = any(name.startswith(f"{p}/") and name.count("/") > p.count("/") + 1
                           for p in getattr(flat, "stacks", {}))
        # 5.0 (D4): `net NAME straight:` in the source, a constraint the search honours
        if any(getattr(flat.nets.get(m), "straight", False)
               for m in fkpmod.net_names(name) or [name]):
            job.straight = STRAIGHT_NET
    terrain = frozenset(tuple(t) for t in blocked)
    region_of = _region_ground(flat, js, regions)
    have = {e.owner[1:] for e in lay.entities.values() if e.owner.startswith("~")}
    patch = {n: ents for n, ents in (patch or {}).items() if n in js and n not in have}
    todo = [n for n in js if n not in have and n not in patch and js[n].skip is None
            and not js[n].fluid]
    frames = set()
    owned = {}                                   # instance path -> its frame's tiles
    owned_rect = {}                              # instance path -> its frame (x0, y0, x1, y1)
    owned_shape = {}                             # 41-hull: path -> its Frame when not a box
    sealed = {}                                  # module path -> its frame, for a sealed module
    for path, rec in lay.insts.items():
        if rec.kind in ("Literal", "Bus") or path not in flat.insts:
            continue
        if path not in flat.sealed:
            # 5.0 (Rory 12-06, "the blocking on template frame"): only a sealed module's frame
            # is a boundary (the designer's, crossed at ports). A template, a machine or an
            # unsealed module blocks only what it lays, which stands in ``lay`` as entities:
            # its frame's free tiles are ground for any net of the enclosing frame
            continue
        # 41-hull (H4): the keep-out is the frame's tiles, a polygon's included; what lies in
        # the box outside a polygon is the parent's ground
        shape = frame_shape_of(flat, lay, path, cat)
        x0, y0, x1, y1 = shape.box
        mine = shape.tiles()
        frames |= mine
        owned[path] = mine
        owned_rect[path] = (x0, y0, x1, y1)
        if not shape.is_box:
            owned_shape[path] = shape
        if path in flat.sealed:
            # 43-hull (H5): the unit's own frame (its key, its store coordinates, its nets'
            # search box) is what it claims, its territory or its declaration; the hull above
            # is what every other net keeps out of
            sealed[path] = (x0, y0, x1, y1, claim_shape_of(flat, lay, path, cat).tiles())
    w, h = lay.size or (0, 0)
    box = bounds or (0, 0, w + margin, h + margin)
    # the joint carriers a route may hand over into: a sealed module's port belts and a bus's load and
    # mouth stubs (2.0.36, PLAN-MODULES phase 3)
    joints = set()
    for path, rec in lay.insts.items():
        if path not in flat.insts:
            continue
        for key in flat.insts[path].machines:
            m = flat.machines.get(key)
            if m is not None and (m.extra.get("port") in ("load", "mouth")
                                  or m.extra.get("belt_end")):
                joints.add(key)         # 2.1.19: a Literal's named belt is one too
            if m is not None and m.extra.get("mouth"):
                # a mouth is a belt end of the bus itself: its carrier is the bus's own belt
                name = m.extra.get("at") or ""
                if name.startswith("in") and name[2:].isdigit():
                    joints.add(f"{path}/b{int(name[2:])}_0")
    joints |= _crossings(flat)          # 2.0.48: a route's belt may point across a port's edge
    # two ports that meet on one edge (a stack's cells): the net between them lays nothing
    abut = {n for n in todo if _abuts(js[n])}
    todo = [n for n in todo if n not in abut]

    frames_of_unit = {}
    rect_at = {}                     # 2.1.33: 64-tile bucket -> the instance frames over it
    for path, (a0, b0, a1, b1) in owned_rect.items():
        for bx in range(int(a0) // 64, int(a1 - 1) // 64 + 1):
            for by in range(int(b0) // 64, int(b1 - 1) // 64 + 1):
                rect_at.setdefault((bx, by), []).append(path)

    def net_frames(net):
        """The blocked frames for ``net`` and its box: a net inside a sealed module routes in that
        module's frame (bounded by the innermost one); every other net keeps every frame blocked,
        so a crossing can only be a port (PLAN-MODULES phase 3). Only the frames of the modules
        the net is inside are free: a template's frame or a sealed child's inside them stays
        blocked, as it is for a net outside (2.0.40: the child's frame was freed with its
        parent's, and a parent net ran straight across a sealed child).

        Two sealed frames that overlap (neither inside the other) share the tiles they both
        cover (2.0.75): a net of either may use them, and what the other has laid there is in
        its way as an entity; the rest of the other's frame, and every template frame in it,
        stays blocked."""
        parts = net.split("/")[:-1]
        inside = []
        for i in range(1, len(parts) + 1):
            pre = "/".join(parts[:i])
            if pre in sealed:
                inside.append(pre)
        if not inside:
            return frames, box
        inner = inside[-1]
        # 2.1.32: the same for every net of one innermost module (worked out again for each net,
        # 12 s of a 3-band megabase grid's route)
        if inner in frames_of_unit:
            return frames_of_unit[inner]
        x0, y0, x1, y1, mine = sealed[inner]
        # 2.1.32: only the tiles inside the module's own box (the net routes in it, and its grid
        # blocks all else), frame by frame as rectangles: every frame's tiles for every module
        # was most of a megabase grid's route setup
        blocked = set()
        near = {p for bx in range(int(x0) // 64, int(x1 - 1) // 64 + 1)
                for by in range(int(y0) // 64, int(y1 - 1) // 64 + 1)
                for p in rect_at.get((bx, by), ())}
        for path in sorted(near):
            a0, b0, a1, b1 = owned_rect[path]
            if path in inside:
                continue
            if path in sealed and not path.startswith(inner + "/") \
                    and not inner.startswith(path + "/"):
                continue                              # a foreign sealed frame: the overlap is shared
            c0, d0, c1, d1 = max(a0, x0), max(b0, y0), min(a1, x1), min(b1, y1)
            if c0 < c1 and d0 < d1:
                if path in owned_shape:               # 41-hull: a polygon blocks its tiles only
                    blocked |= owned_shape[path].clip((c0, d0, c1, d1)).tiles()
                else:
                    blocked |= {(x, y) for x in range(c0, c1) for y in range(d0, d1)}
        frames_of_unit[inner] = frozenset(blocked), (x0, y0, x1, y1)
        return frames_of_unit[inner]
    base = lay.copy()
    standing, patched, again, held = [], {}, {}, {}
    if patch:
        claims = _direct_claims(cat, js, todo, list(base.entities.values()), frames, box, terrain, ctx=ctx)
        standing, patched, again, held = _standing(flat, base, cat, js, patch, frames, box, limit,
                                                   terrain, set().union(*claims.values()),
                                                   net_frames, hold=retry != "always",
                                                   keep_all=keep, stale=stale,
                                                   planted=frozenset(have), ctx=ctx)
        todo += [n for n in again if js[n].skip is None and not js[n].fluid]
    # 5.0 step 6: a net left to the player (route --skip, or its net file says manual) whose
    # carriers are on the layout is manual still, not kept: laid as they are and judged
    by_file = frozenset(manual)
    yours = {n for n in js if n in have and (_named(n, skip) or n in by_file)}
    kept = sorted(n for n in js if (n in have and n not in yours) or n in standing)
    # 3.0: the nets the build script leaves to the player (route --skip)
    manual = sorted({n for n in todo if _named(n, skip) or n in by_file} | yours)
    todo = [n for n in todo if n not in manual]
    # 3.1.4: a sealed unit's fluid nets are laid with the unit, in its frame, as its belts are
    # (PLAN-3.0 §4's "not done": every fluid net went to one whole-world pass after the belts,
    # keyed and stored by no unit, so a module of pipes never compiled and the pass took the
    # build's minutes); the fluid nets outside every sealed module still go to the pass after
    fluid_units = {}
    direct_fluid = set()             # the fluid pass-throughs whose boxes join directly
    fluid_abut = _fluid_plugin()
    for n in sorted(js, key=fkpmod.natural_key):
        if js[n].fluid and n not in have and n not in kept and js[n].skip is None:
            if _named(n, skip) or n in by_file:
                manual.append(n)              # the build script leaves it (route --skip)
                continue
            # 3.1.5: two fluid ports that meet on one edge (a Stack's cells) lay nothing, as two
            # belt ports do (``_abuts``): a pass-through, not a net of its unit to lay. Until now
            # each such net put its unit through the store and the fluid judge every build
            # (fen: 151 nets "laid from the store" on a no-op, the judge 60 s of a 76 s route)
            if fluid_abut is not None and fluid_abut._abut(flat, lay, cat, n):
                abut.add(n)
                continue
            # 43-hierarchy (D2): a fluid net whose boxes join directly as they stand (fen's
            # rx/f5_gas3: 0 pipes, 1 direct join) lays nothing too. It was routed each build,
            # pinned by nothing, and was the one "routed" net of fen's no-op, with the fluid
            # world built for its judge alone
            if fluid_abut is not None and fluid_abut._direct(flat, lay, cat, n):
                abut.add(n)
                direct_fluid.add(n)
                continue
            u = _unit(n, sealed)
            if u:
                fluid_units.setdefault(u, []).append(n)
    manual.sort()
    todo.sort(key=lambda n: (-len(js[n].ends()), n))
    claims = _direct_claims(cat, js, todo, list(base.entities.values()), frames, box, terrain, ctx=ctx)
    # 2.1: ribbons (a net each, a bundle, a wide net) are routed as one, first: they need the
    # widest ways. A ribbon is routed whole only when every net of it is laid this run.
    from . import ribbons as ribmod
    pending = set(todo) | {n for n in js if n not in have and n not in patch and n not in abut
                           and not js[n].fluid}
    pending = {n for n in pending if js[n].m2m is None}     # 2.1 --m2m: lanes, not a ribbon
    ribs = ribmod.plan(flat, cat, js, pending)
    ribs = {k: r for k, r in ribs.items() if any(n in todo for n in r.nets)}
    rib_of = {n: k for k, r in ribs.items() for n in r.nets}
    rib_seen = {}
    budget = GROUP_BUDGET if group_budget is None else float(group_budget)
    gmax = GROUP_MAX if group_max is None else int(group_max)
    memo = {} if retry == "always" else (memo or {})
    seeds = seeds or {}

    def ranked(keys):
        """3.0: the build script's order (route --first): the nets it names, in its order, then
        the rest as before."""
        if not first:
            return list(keys)

        def rank(key):
            names = ribs[key].nets if key in ribs else [key]
            return next((i for i, p in enumerate(first) if any(_named(m, (p,)) for m in names)),
                        len(first))
        return sorted(keys, key=rank)

    def same(net, key):
        """Its last failure stands: ``--retry-failed never``, or its ground is as it was."""
        return retry == "never" or memo[net].get("key") == key

    def unrouted(key, failed):
        if key in ribs:
            return any(n in failed for n in ribs[key].nets)
        return key in failed

    claim_at = {}                               # 2.1.33: tile -> the nets that claim it
    for other, tiles in claims.items():
        for t in tiles:
            claim_at.setdefault(t, set()).add(other)

    def avoid_of(net, bound):
        """The tiles other nets' direct inserters claim, inside ``bound`` (the net's search never
        leaves it). 2.1.33: was every claim of the layout, unioned again for every net."""
        x0, y0, x1, y1 = bound
        if (x1 - x0) * (y1 - y0) < len(claim_at):
            tiles = ((x, y) for x in range(x0, x1) for y in range(y0, y1) if (x, y) in claim_at)
        else:
            tiles = (t for t in claim_at if x0 <= t[0] < x1 and y0 <= t[1] < y1)
        # Rory 11-11: a hand two nets share is claimed by both (``_direct_claims``): neither
        # keeps out of it (one claimer: as before, the tile is kept out of unless it is the net's)
        return {t for t in tiles
                if not any(o == net or rib_of.get(o) == net for o in claim_at[t])}

    def avoid(net):
        """``avoid_of`` in the box of ``net`` (a net, or a ribbon's key), and the footprints
        ``route --avoid/--within`` give it (``region_of``)."""
        got = avoid_of(net, net_frames(ribs[net].nets[0] if net in ribs else net)[1])
        for m in (ribs[net].nets if net in ribs else (net,)):
            got |= region_of(m)
        return got

    # -- the routing state every unit adds to ------------------------------------------------------
    ents = list(base.entities.values())          # the ground: the layout and every carrier laid
    added, failed, how, swaps, rlines = {}, {}, {}, [], {}
    # Rory 11-11: driver machine -> the nets it drives (whose hands a net may ride on), and
    # net -> the nets whose hands it rode on (``lay_net``)
    by_source, riders = {}, {}
    # 5.0 step 2.3c: {machine: [(net, side)]} the belt nets on each machine
    nets_on = {}
    for n in sorted(flat.nets):
        fn = flat.nets[n]
        for key, item in fn.consumers:
            if not cat.is_fluid(item) and (n, "in") not in nets_on.setdefault(key, []):
                nets_on[key].append((n, "in"))
        for key, item in fn.drivers:
            if not cat.is_fluid(item) and (n, "out") not in nets_on.setdefault(key, []):
                nets_on[key].append((n, "out"))
    for n, j in js.items():
        for sk, _r in j.sources:
            by_source.setdefault(sk, []).append(n)

    # -- FK_NEGOTIATE=1 (3.0.1): negotiation proposes a unit's routes; ``lay_net`` lays a
    # proposed route when it still fits the ground, so seeds, holds, the memo and the group try
    # apply to negotiated nets as to any. Empty unless FK_NEGOTIATE=1.
    proposed = {}

    # -- 3.0: each net once, in order, keeping what it lays -----------------------------------------
    def unsearched(net, why):
        why = why.split("; not searched again:")[0]          # the net file's why has it already
        when = ("the route step's --retry-failed never" if retry == "never"
                else "it failed on this same ground last build")
        return f"{why}; not searched again: {when} (route --again {net} tries it)"
    fresh = tuple(fresh) + tuple(seeds)     # a seeded net is searched, whatever it did last
    remembered, last_key, known = {}, {}, {}
    held_now = set()                   # nets the player held while this build ran (on_reach)
    groups = []

    def landed(net, took):
        """Tell ``on_net`` how ``net`` (or each net of a ribbon) landed."""
        if on_net is None:
            return
        for m in (ribs[net].nets if net in ribs else [net]):
            if m in added:
                on_net(m, "routed", added[m], how.get(m, ""), took)
            elif m in failed:
                on_net(m, "unrouted", (), failed[m], took)

    def key_of(net, ents):
        _fnet, bnet = net_frames(net)
        return _ground_key(cat, js[net], ents, bnet, terrain, avoid(net), (limit, budget, gmax), ctx=ctx)

    def lay_net(net, ents, k, steps, which, promo=False):
        """Lay ``net`` (a net, or a ribbon's key) on ``ents``, into added / failed / how: -> the
        entities with its carriers. ``promo``: only the promoting search (the plain one failed on
        this ground already)."""
        _progress(0, k, steps, net, which=which)
        if on_reach is not None and net not in ribs:
            mine = on_reach(net, which, k, len(steps))
            if mine is not None:
                taken = {t for e in ents for t in fkpmod.tiles_of(cat, e)}
                mine = [e for e in mine if not fkpmod.tiles_of(cat, e) & taken]
                added[net], how[net] = mine, "held: your net file, as it stands"
                failed.pop(net, None)
                held_now.add(net)
                return ents + mine
        av = avoid(net)
        if net in ribs:
            rib = ribs[net]
            fnet, bnet = net_frames(rib.nets[0])
            # the same ground as a try before (the same nets laid first): the same answer
            seen = (net, tuple(sorted(added)), tuple(s[2] for s in swaps))
            if seen not in rib_seen:
                rib_seen[seen] = ribmod.route(cat, rib, ents, fnet, js, bnet, limit,
                                              terrain, av, joints, ctx=ctx)
            got, why, summary = rib_seen[seen]
            if got is None:
                for m in rib.nets:
                    if js[m].skip is None:
                        failed[m] = why
                return ents
            for m, laid in got.items():
                added[m] = laid
                how[m] = why[m]
                failed.pop(m, None)
                ents = ents + laid
            rlines[net] = summary
            return ents
        fnet, bnet = net_frames(net)
        if net in seeds:
            got, why = _route_seeded(cat, js[net], ents, fnet, js, bnet, limit, terrain, av,
                                     seeds[net], allow=joints, ctx=ctx)
            if got is None:
                failed[net] = f"through your seed: {why}"
                return ents
            failed.pop(net, None)
            added[net], how[net] = got, why
            return ents + got
        offer = None if promo else proposed.pop(net, None)
        if offer is not None:
            taken = {t for e in ents for t in fkpmod.tiles_of(cat, e)}
            if any(fkpmod.tiles_of(cat, e) & taken for e in offer[0]):
                offer = None                  # the ground changed under it: searched as any net
        job, hands = js[net], ridable(net)
        if hands:
            job = _replace(job, shared={p: o for p, (o, _k) in hands.items()})
        later = _later_on(job, set(added) | set(standing_of), nets_on)
        if later:
            job = _replace(job, later=later)
        if offer is not None:
            got, why = offer
        else:
            got, why = (None, failed.get(net)) if promo else \
                _route_one(cat, job, ents, fnet, js, bnet, limit, terrain, av, allow=joints, ctx=ctx)
        if got is None and promo:
            # once more, crossing other nets' straight belts by promoting them
            prom = _route_promoted(cat, job, ents, fnet, js, bnet, limit, terrain, av,
                                   joints, ctx=ctx)
            if prom is not None:
                got, why, mine = prom
                gone = {k for s in mine for k in s[0]}
                ents = [e for e in ents if e.key not in gone] + [e for s in mine for e in s[1]]
                _swap_added(added, mine)
                swaps.extend(mine)
        if got is None:
            failed[net] = why
            return ents
        failed.pop(net, None)
        if js[net].wide or js[net].pin or _pair(net):
            got = _serving_only(flat, cat, js[net], ents, got)
        added[net] = got
        how[net] = why
        # Rory 11-11: the hands this net rides on carry it too (``net=`` of both, as a pair's
        # hands are), so connect and the judge see it served there. A copy in place of the hand
        # (in the owner's carriers and on the ground): a group try that is undone gets the
        # untagged hand back with the rest
        rode = [hands[p] for p in getattr(job, "rode", ()) if p in hands] if offer is None else []
        if rode:
            new_of = {}
            for owner, key in rode:
                if owner in added:
                    i = next(i for i, e in enumerate(added[owner]) if e.key == key)
                    new_of[key] = _with_rider(added[owner][i], net)
                    added[owner] = added[owner][:i] + [new_of[key]] + added[owner][i + 1:]
                elif owner in standing_of:
                    # a route that stands (route --only stale): the rider of the build that laid
                    # it has no carrier of its own to keep, so it rides again
                    mine = standing_of[owner]
                    i = next(i for i, e in enumerate(mine) if e.key == key)
                    new_of[key] = mine[i] = _with_rider(mine[i], net)
                    base.entities[key] = new_of[key]
            ents = [new_of.get(e.key, e) for e in ents]
            riders.setdefault(net, set()).update(o for o, _k in rode)
        return ents + got

    def ridable(net):
        """``_ridden`` over the nets of ``net``'s unit, laid this run or standing, that share a
        driver machine with it (Rory 11-11): a hand of theirs into a consumer of ``net`` carries
        ``net`` too. A
        wide net, a pin or an m2m net lays hands of its own; a lane pair rides by its machine
        drivers and consumers (``pairs._direct``)."""
        job = js[net]
        if not job.sources or not job.taps or job.wide or job.pin \
                or job.m2m is not None or job.straight:
            return {}
        u = _unit(net, sealed)
        others = {o for sk, _r in job.sources for o in by_source.get(sk, ())
                  if o != net and (o in added or o in standing_of) and o not in rib_of
                  and _unit(o, sealed) == u}
        items = [i for m in fkpmod.net_names(net) if m in flat.nets for i in flat.nets[m].items]
        return _ridden(cat, job, {o: added[o] if o in added else standing_of[o]
                                  for o in others}, items) if others else {}

    def inside(other, unit):
        """True when net ``other`` belongs to compile unit ``unit`` or to a unit nested in it (the
        top level, ``""``, holds them all)."""
        if not unit:
            return True
        mine = _unit(other, sealed)
        return mine == unit or mine.startswith(unit + "/")

    def in_way(net, unit):
        """The nets laid this run in ``unit`` or a unit nested in it that stand in ``net``'s way:
        ``net`` searched once with them lifted, and the nets whose carriers are on or beside that
        way, most carriers first, at most ``gmax`` (never a ribbon's: a ribbon is laid whole).
        None when ``net`` finds no way even then: the ground, not the order, stops it. A sibling
        unit's routes are never lifted (a unit's failed net never rips up another unit's
        routes); a nested one's may be, laid again in its own frame (a top-level net past a
        routing.fk Waypoint lifts the Waypoint's belt), but only a nested unit whose frame the
        way enters (3.0.1): a module the way only runs beside keeps its routes."""
        lift = {e.key: other for other, laid in added.items() if inside(other, unit)
                and other not in rib_of and other not in held_now for e in laid}
        fnet, bnet = net_frames(net)
        _progress(0, 0, [net], net, which=f"the way of {net}")
        got, _why = _route_one(cat, js[net], [e for e in ents if e.key not in lift], fnet, js,
                               bnet, limit, terrain, avoid(net), allow=joints, ctx=ctx)
        if got is None:
            return None
        path, way = set(), set()
        for e in got:
            path |= fkpmod.tiles_of(cat, e)
        for x, y in path:
            way |= {(x + dx, y + dy) for dx in range(-GROUP_MARGIN, GROUP_MARGIN + 1)
                    for dy in range(-GROUP_MARGIN, GROUP_MARGIN + 1)}

        ends = set(js[net].ends())

        def entered(v):
            """The way enters ``v``'s frame, or the net ends at it (a port on its edge)."""
            x0, y0, x1, y1 = sealed[v][:4]
            return any(x0 <= x < x1 and y0 <= y < y1 for x, y in path) or \
                any(x0 - 1 <= x <= x1 and y0 - 1 <= y <= y1 for x, y in ends)
        units_in = {}

        def liftable(other):
            """``other``'s unit is ``unit``, or every sealed unit from it out to ``unit`` is one
            the way enters."""
            mine = _unit(other, sealed)
            if mine == unit:
                return True
            if mine not in units_in:
                chain, v = [], mine
                while v and v != unit:
                    chain.append(v)
                    v = "/".join(v.split("/")[:-1])
                    while v and v not in sealed and v != unit:
                        v = "/".join(v.split("/")[:-1])
                units_in[mine] = all(entered(c) for c in chain)
            return units_in[mine]
        hits = {}
        for e in ents:
            other = lift.get(e.key)
            if other is not None and other != net and fkpmod.tiles_of(cat, e) & way \
                    and liftable(other):
                hits[other] = hits.get(other, 0) + 1
        return sorted(hits, key=lambda o: (-hits[o], o))[:gmax]

    def route_once(order, unit):
        """3.0: lay compile unit ``unit``'s ``order`` (net names and ribbon keys) once each, in
        order; a net that failed gets its group try on the budget, then one promoting search.
        -> passes (1 or 2)."""
        nonlocal ents
        # a net that failed last build, on ground as it stands now, is not searched again; one
        # whose ground differs waits for the end of the pass, where its last search was
        later = []
        for k, net in enumerate(order + [None]):
            if net is None:
                for j, net in enumerate(later):
                    if same(net, key_of(net, ents)):
                        failed[net] = memo[net]["why"]
                        remembered[net] = memo[net]
                    else:
                        t0 = time.monotonic()
                        ents = lay_net(net, ents, j, later, "pass 1, the nets that failed last build")
                        landed(net, time.monotonic() - t0)
                break
            if memo.get(net) and net not in ribs and not _named(net, fresh):
                if same(net, key_of(net, ents)):
                    failed[net] = memo[net]["why"]
                    remembered[net] = memo[net]
                else:
                    later.append(net)
                continue
            t0 = time.monotonic()
            ents = lay_net(net, ents, k, order, "pass 1")
            landed(net, time.monotonic() - t0)
        # a net that failed: laid again together with the nets in its way, for up to the budget
        for net in [n for n in order if n in failed and n not in ribs and n not in remembered]:
            if budget <= 0 or net not in failed:
                continue
            t0 = time.monotonic()
            members = in_way(net, unit)
            if members is None:
                groups.append((net, None, False, time.monotonic() - t0))
                continue
            if not members:
                continue
            steps, tried, settled = [net] + members, set(), False
            while tuple(steps) not in tried:
                tried.add(tuple(steps))
                saved = (dict(added), dict(failed), dict(how), dict(rlines), ents)
                members = [m for m in steps if m != net]
                gone = {e.key for m in members for e in added[m]}
                trial = [e for e in ents if e.key not in gone]
                for m in members:
                    added.pop(m)
                    how.pop(m, None)
                hopeless = False
                for k, m in enumerate(steps):
                    trial = lay_net(m, trial, k, steps, f"the group of {net}")
                    if m not in added and m == net:
                        # the failed net, with the others lifted, fails: no order of them helps
                        hopeless = True
                        break
                    if time.monotonic() - t0 >= budget and k < len(steps) - 1:
                        hopeless = True               # the budget is spent: no half-laid group
                        break
                if not hopeless and all(m in added for m in steps):
                    ents, settled = trial, True
                    for m in steps:
                        landed(m, time.monotonic() - t0)
                    break
                lost = [m for m in steps if m not in added]
                for d, was in zip((added, failed, how, rlines), saved):
                    d.clear()
                    d.update(was)
                ents = saved[4]
                if hopeless or time.monotonic() - t0 >= budget:
                    break
                # a net of the group that failed: what stands in its way joins the group
                for m in lost:
                    if m != net and len(steps) <= gmax:
                        more = in_way(m, unit) or []
                        steps += [o for o in more if o not in steps][:gmax + 1 - len(steps)]
                # the failed net stays first (the group is for it), then the ones that failed now
                steps = [net] + [m for m in lost if m != net] + \
                    [m for m in steps if m not in lost and m != net]
            groups.append((net, len(steps) - 1, settled, time.monotonic() - t0))
        # 2.0.78: last, a net still unrouted may promote other nets' belts (its own search only)
        passes = 1
        left = [n for n in order if n in failed and n not in ribs and n not in remembered]
        for k, net in enumerate(left):
            passes = 2
            t0 = time.monotonic()
            ents = lay_net(net, ents, k, left, "the promoting pass", promo=True)
            landed(net, time.monotonic() - t0)
            if net in failed:
                last_key[net] = key_of(net, ents)      # the ground of its last search
        return passes

    # PLAN-3.0 §4 (sealed modules compile once): each sealed module is a compile unit. Its own
    # nets (those whose innermost sealed module it is) are laid on their own, the innermost
    # units first, then the nets outside every sealed module; a unit's failed net never rips up
    # another unit's routes. A unit whose twin (the same module, the same ground in its frame)
    # routed earlier in this build, or in an earlier build (``store``), takes the twin's routes
    # moved to its frame, and the judge (``_repair``) checks them as any route.
    unit_keys = {}
    for key in list(ribs) + [n for n in todo if n not in rib_of]:
        unit_keys.setdefault(_unit(ribs[key].nets[0] if key in ribs else key, sealed),
                             []).append(key)
    nets_of = {u: [m for k in keys for m in (dict.fromkeys(ribs[k].nets) if k in ribs else [k])]
               for u, keys in unit_keys.items()}          # the belt nets laid this run
    # 3.1.4: every sealed unit with a net of its own is a compile unit, whether its nets are laid
    # this run or stand (kept, patched): its key covers all of them (its own carriers left out
    # of the ground, so a unit that stands keys as a fresh twin does), and the store gets the
    # unit whole. Until now a unit was keyed only when a belt net of it was stale, over those
    # nets alone: the entries were pieces of a unit (one FurnColX3 under three keys with 3, 2
    # and 1 nets), a twin rarely matched one, and a unit whose routes stood was never written
    # again after the store was lost.
    own_all = {u: [] for u in nets_of if u}
    for n in sorted(js, key=fkpmod.natural_key):
        if js[n].skip is not None or n in have or n in manual or n in abut:
            continue
        u = _unit(n, sealed)
        if u:
            own_all.setdefault(u, []).append(n)
    for u, keys in nets_of.items():
        if u:
            own_all[u] = list(dict.fromkeys(keys + [n for n in own_all[u] if n not in keys]))
    standing_of = {}                 # net -> its carriers as they stand (kept, patched, held)
    for e in base.entities.values():
        if e.owner.startswith("~"):
            standing_of.setdefault(e.owner[1:], []).append(e)
    units = sorted(set(unit_keys) | set(own_all),
                   key=lambda u: (-(u.count("/") + 1) if u else 1, u))
    gidx = _Buckets(ents)            # 2.1.33: the ground by place, for the per-unit reads
    order, passes = [], 1
    claimed = {}
    for other, tiles in claims.items():
        for t in tiles:
            claimed.setdefault(t, set()).add(other)
    # 3.1: the one compile store (fkcore.compiled); a path names the game folder's
    if isinstance(store, str):
        store = compiledmod.Store(store)
    from . import fluid_route as fluidmod
    settings = (tuple(ctx.hands), tuple(ctx.ug_tiers or ()), tuple(ctx.pipe),
                ctx.m2m) + ((price_part(ctx=ctx),) if price_part(ctx=ctx) else ())
    twins, compiled, reused, keys_of, cinfo = {}, {}, {}, {}, {}
    pressure = {}                # R2: unit -> the negotiation's history (negotiate_on only)
    fpass = None                 # 3.1.4: the fluid world, built at the first unit with pipes
    fluid_done = []              # the fluid nets laid with their units (not in the pass after)

    def routes_of(u):
        """Unit ``u``'s own routes as they are now ({net: carriers}): laid this run, or standing;
        None when one is missing (failed, held)."""
        out = {}
        for n in own_all[u]:
            if n in added:
                out[n] = added[n]
            elif n in standing_of and n not in failed:
                out[n] = standing_of[n]
            else:
                return None
        return out

    def near_ground(u):
        """What stands in and just around unit ``u``'s frame now."""
        x0, y0, x1, y1, _t = sealed[u]
        return [e for e in gidx.near(x0 - 3, y0 - 3, x1 + 3, y1 + 3)
                if x0 - 3 <= e.x < x1 + 3 and y0 - 3 <= e.y < y1 + 3]

    def fluid_pass():
        nonlocal fpass
        if fpass is None:
            fpass = fluidmod.Pass(flat, base, cat, terrain, box, limit, jobs=js,
                                  region_of=region_of, pipe=ctx.pipe,
                                  standing=ctx.standing_pipes)
        return fpass

    def fluid_key(net, ents):
        """The ground a unit's fluid net is searched on (its frame), as one hash."""
        # 4.0.33: the standing pipes' join tiles are ground too (none: the key as it was)
        stand = tuple(ctx.standing_pipes) if any(ctx.standing_pipes) else ()
        return _ground_key(cat, js[net], ents, net_frames(net)[1], terrain, region_of(net),
                           (limit, budget) + ((stand,) if stand else ()), whole=True, ctx=ctx)

    def fluid_unit(u, order):
        """3.1.4: lay unit ``u``'s fluid nets in its frame, on the ground as it stands (its belts
        included): once each, a failed one remembered with the ground it failed on."""
        nonlocal ents
        todo_f = []
        for net in order:
            if memo.get(net) and not _named(net, fresh) and same(net, fluid_key(net, ents)):
                failed[net] = memo[net]["why"]
                remembered[net] = memo[net]
                landed(net, 0.0)
            else:
                todo_f.append(net)
        if not todo_f:
            return
        t0 = time.monotonic()
        f_added, f_how, f_failed = fluid_pass().lay(todo_f, near_ground(u), budget=budget,
                                                   which=f"fluid, {u}, pass")
        took = time.monotonic() - t0
        for net in todo_f:
            if net in f_added:
                added[net], how[net] = f_added[net], f_how[net]
                failed.pop(net, None)
                ents = ents + f_added[net]
                gidx.extend(f_added[net])
                fluid_done.append(net)
            else:
                failed[net] = f_failed.get(net, "no pipe route")
                last_key[net] = fluid_key(net, ents)
            landed(net, took)

    # 53-lanetrace: the items a sealed unit's out-ports put on their belts, traced once the unit
    # is laid (its in-ports at their declared lanes: what feeds them is laid later), so a pair
    # that starts at one is judged by what rides on it even while that belt is lifted
    feed_at, unit_feed = {}, {}
    if any(j.parts for j in js.values()):
        try:
            pe_all = port_edges(flat, lay, cat)
        except Exception:                       # a frame that can't place its ports: no feeds
            pe_all = {}
        for pkey, pe in pe_all.items():
            port = flat.ports.get(pkey)
            if port is not None and not pe.fluid and port.dir == "out":
                feed_at[tuple(pe.inside)] = pkey.rsplit("/", 1)[0]

    def feeds_of(v):
        """{inside tile: {"L": items, "R": items}} of unit ``v``'s out-ports, traced on its frame."""
        if v in unit_feed:
            return unit_feed[v]
        from . import lanes as lanesmod
        x0, y0, x1, y1, _t = sealed[v]
        near = [e for e in gidx.near(x0, y0, x1, y1) if x0 <= e.x < x1 and y0 <= e.y < y1]
        lg = lanesmod.build(near, cat)
        g = lg.graph
        makes = {k: [i for i in m.makes if not cat.is_fluid(i)] for k, m in flat.machines.items()
                 if m.makes and not m.extra.get("port") and k in g.nodes}
        seeds, outs = [], []
        for pkey, pe in pe_all.items():
            port = flat.ports.get(pkey)
            if port is None or pe.fluid or pkey.rsplit("/", 1)[0] != v:
                continue
            node = g.at.get(tuple(pe.inside))
            if node is None:
                continue
            if port.dir == "in":
                left = list(port.items)
                right = list(port.right) if port.right else left
                seeds += [((node, "L"), left), ((node, "R"), right)]
            else:
                outs.append((tuple(pe.inside), node))
        items_of = {n: tuple(net.items) for n, net in flat.nets.items()}
        got = lanesmod.contents(lg, cat, makes=makes, seeds=seeds,
                                filters=lanesmod.filters_of(near, items_of))
        unit_feed[v] = {t: {ln: frozenset(got.get((node, ln), ())) for ln in ("L", "R")}
                        for t, node in outs}
        return unit_feed[v]

    def mark_feeds(u, keys):
        """Give the pairs among ``keys`` the feeds of the sealed units they start at."""
        for k in keys:
            j = js.get(k)
            if j is None or not j.parts:
                continue
            for part in j.parts:
                for t, h in part.starts:
                    back = (int(t[0]) - _DX[h], int(t[1]) - _DY[h])
                    v = feed_at.get(back)
                    if v is not None and v != u and v in sealed:
                        part.feeds[back] = feeds_of(v).get(back, {})

    levels = {}                                      # PLAN-ORGANIC D5: unit -> what it searched
    for u in units:
        mine = list(nets_of.get(u, ()))              # the belt nets laid this run
        fl = fluid_units.get(u, [])                  # the fluid nets laid this run
        lay_now = mine + fl
        allmine = own_all.get(u, lay_now) if u else lay_now
        ckey = None
        if u:
            child_keys = [(c[len(u) + 1:], k) for c, k in keys_of.items()
                          if c.startswith(u + "/")]
            kparts = unit_parts(flat, lay, cat, js, u, sealed, allmine, gidx, terrain,
                                child_keys, seeds, settings, ctx=ctx)
            rpart = _region_part(region_of, allmine, sealed[u], lay.insts[u].rot) \
                if kparts is not None else []
            if rpart:
                kparts = kparts + [("regions", rpart)]   # PLAN-FOOTPRINT wave 2
            ckey = None if kparts is None else key_of_parts(kparts)
            keys_of[u] = ckey
            cinfo[u] = {"module": _module_of(flat, lay, u), "key": ckey, "nets": list(allmine),
                        "laid": list(lay_now), "from": None, "stored": 0, "refused": [],
                        "parts": part_shas(kparts) if kparts is not None else {},
                        "differs": None}
        if ckey is not None and lay_now:
            got, src = None, None
            twin_u = twins.get(ckey)
            # a twin routed this build first (its routes are the store's), then the store, then
            # a twin that stands (3.1.4: its routes may have been re-handed or patched since,
            # and the store's entry is the canonical one; one holding an entity the force
            # can't build is refused as the store refuses it)
            twin_first = twin_u is not None and cinfo[twin_u]["from"] != "standing"
            if twin_first:
                got, src = _twin_routes(lay, sealed, own_all, routes_of, twin_u, u), twin_u
            if got is None and store:
                got = _store_load(store, ckey, cinfo[u]["module"], u, sealed[u],
                                  lay.insts[u].rot)
                src = "the compiled store" if got is not None else None
                cinfo[u]["refused"] = store.refused.get((cinfo[u]["module"], ckey), [])
                if got is None:
                    # 3.1.5: a miss says which part of the key differs from the module's last
                    # entry (``current``), so a build that routes a unit again says why
                    cinfo[u]["differs"] = _store_differs(store, cinfo[u]["module"], ckey,
                                                         cinfo[u]["parts"])
            if got is None and twin_u is not None and not twin_first:
                got, src = _twin_routes(lay, sealed, own_all, routes_of, twin_u, u), twin_u
                locked = getattr(store, "locked", None) if store else None
                if got is not None and locked is not None \
                        and any(locked(e.name) for ents_ in got.values() for e in ents_):
                    got, src = None, None
            # the whole unit is stored; what stands of it stands, the rest is laid from there
            take = {n: got[n] for n in lay_now} if got is not None and set(got) == set(allmine) \
                else None
            if take is not None and _fits(cat, take, gidx, sealed[u], net_frames(lay_now[0])[0],
                                          terrain, claimed, set(allmine)):
                ok = True
                if fl:
                    # a moved pipe route is judged as any (the belts' judge is _repair, after)
                    ground = near_ground(u) + [e for n in lay_now for e in take[n]]
                    for n in fl:
                        keys_n = {e.key for e in take[n]}
                        others = [e for e in ground if e.key not in keys_n]
                        if fluid_pass().judge(n, take[n], others) is not None:
                            ok = False
                            break
                if ok:
                    for net in lay_now:
                        added[net] = take[net]
                        how[net] = f"laid as {src} laid it (compiled once, PLAN-3.0 §4)"
                        failed.pop(net, None)
                        ents = ents + take[net]
                        gidx.extend(take[net])
                        if net in fl:
                            fpass.adopt(net, take[net])
                            fluid_done.append(net)
                    order += mine
                    reused[u] = src
                    cinfo[u]["from"] = "store" if src == "the compiled store" else f"twin {src}"
                    for net in lay_now:
                        landed(net, 0.0)
                    continue
        if ckey is not None and not lay_now:
            # 3.1.4: nothing of it is laid this run: its routes stand, and it is compiled as it
            # stands (a twin takes them; a build after the store was lost writes it again)
            twins.setdefault(ckey, u)
            compiled[u] = ckey
            cinfo[u]["from"] = "standing"
            continue
        t_level = time.monotonic()
        keys = _feed_order(js, ranked(unit_keys.get(u, [])))   # 53-lanetrace
        if feed_at:
            mark_feeds(u, keys)
        swaps_before = len(swaps)
        if negotiate_on():
            plain = [n for n in keys if n not in ribs and n not in seeds
                     and not (memo.get(n) and not _named(n, fresh))]
            if plain:
                neg = _negotiate(flat, cat, js, plain, {}, list(ents), net_frames, claims,
                                 rib_of, joints, limit, terrain, region_of, ctx=ctx)
                _score, n_added, _f, n_how = neg[:4]
                proposed.update({n: (laid, n_how.get(n, "")) for n, laid in n_added.items()})
                hist, pres, rounds = neg[8]
                if u:
                    tf = _UnitTurn(sealed[u], lay.insts[u].rot)
                    fw, fh = tf.w, tf.h
                else:
                    tf = _UnitTurn((0, 0, w, h), 0)
                    fw, fh = w, h
                pressure[u] = {
                    "module": cinfo[u]["module"] if u else compiledmod.module_name(flat.name),
                    "key": ckey, "frame": [fw, fh], "rounds": rounds, "pres": pres,
                    "tiles": sorted([*tf.tile(t), round(v, 3)] for t, v in hist.items()
                                    if 0 <= tf.tile(t)[0] < fw and 0 <= tf.tile(t)[1] < fh)}
        u_order, u_passes = keys, route_once(keys, u)
        proposed.clear()
        gidx = _Buckets(ents)
        order += [m for n in u_order for m in (dict.fromkeys(ribs[n].nets) if n in ribs else [n])]
        passes = max(passes, u_passes)
        if fl:
            fluid_unit(u, fl)            # 3.1.4: the unit's pipes, on its belts
        levels[u] = {"nets": list(lay_now), "took": time.monotonic() - t_level}
        if ckey is not None and not any(n in failed for n in lay_now) \
                and len(swaps) == swaps_before:
            twins.setdefault(ckey, u)
            compiled[u] = ckey
            cinfo[u]["from"] = "routed"
    added, failed, how, rib_lines = dict(added), dict(failed), dict(how), dict(rlines)
    new = base.copy()
    for gone, _new, _text in swaps:
        for k in gone:
            new.entities.pop(k, None)
    for _gone, more, _text in swaps:
        for e in more:
            if e.owner[1:] not in added:
                new.add(e)         # a standing net's (an added one's are in its carriers now)
    for net in todo:
        for e in added.get(net, ()):
            new.add(e)
    for net in fluid_done:
        for e in added.get(net, ()):
            new.add(e)
    _repair(flat, new, cat, js, order, added, failed, how, frames, box, limit, terrain, swaps,
            (ribs, rib_of, rib_lines, net_frames, claims, joints), riders, region_of, ctx=ctx)
    for net in sorted(failed):
        if net in rib_of or net in remembered or js[net].fluid:
            continue          # a ribbon's net is never tried alone (it would be a loose belt)
        fnet, bnet = net_frames(net)       # its unit's frame, as _repair searched it
        guard = _guarded(cat, js[net], list(new.entities.values()), fnet, js, bnet, limit,
                         terrain, ctx=ctx)
        if guard:
            failed[net] = f"{failed[net]}; {guard}"
    # 3.0: remembered while the ground of its last search stands as it does now
    final = list(new.entities.values())
    for net, key in last_key.items():
        if net in failed and (fluid_key(net, final) if js[net].fluid
                              else key_of(net, final)) == key:
            known[net] = {"key": key, "why": failed[net]}
    for net, was in remembered.items():
        known[net] = was
        failed[net] = unsearched(net, was["why"])
    failed.update(held)
    # 5.0 step 6: the routes that were on the layout before this step (held, manual, outside
    # route --area) get the judge a route laid this run gets, on the layout as it is now. They
    # are judged after the nets of this run, so a leak between the two is the standing one's
    # only where the repair above left it
    planted = {}
    stand = [n for n in sorted(js, key=fkpmod.natural_key)
             if n in have and n not in failed and not js[n].fluid and js[n].skip is None]
    if stand:
        count = {}
        for e in new.entities.values():
            if e.owner.startswith("~"):
                count[e.owner[1:]] = count.get(e.owner[1:], 0) + 1
        for net, (why, _tiles) in _judge(flat, new, cat, stand, js).items():
            planted[net] = why
            if net not in manual:
                failed[net] = (f"{why}; its {count.get(net, 0)} carriers were laid before this "
                               "route step (a held net, or one outside route --area) and "
                               "stand as they are: nothing of it was searched")
            else:
                failed[net] = (f"{why}; its {count.get(net, 0)} carriers are yours (a manual "
                               "net) and stand as they are")
        kept = [n for n in kept if n not in planted]
    # the fluid nets outside every sealed unit (3.1.4: a unit's own are laid with the unit)
    fluid_todo = sorted(n for n in js if js[n].fluid and n not in have and n not in kept
                        and js[n].skip is None and n not in manual and n not in abut
                        and n not in added and n not in failed)

    # a fluid net is searched in the whole box: its key is the ground as the fluid router finds it
    # (the fluid nets it lays this run are not in it), one hash for all of them
    if fluid_todo:
        world = _ground_key(cat, NetJob(""), list(new.entities.values()), box, terrain, (), (),
                            whole=True, ctx=ctx)
    f_keys = {net: hashlib.sha1(repr((world, js[net].signature(), sorted(js[net].ends()),
                                      "fluid", limit, budget)
                                     # PLAN-FOOTPRINT wave 2: a region is part of its ground
                                     + ((sorted(region_of(net)),) if region_of(net) else ())
                                     ).encode()).hexdigest()
              for net in fluid_todo}
    for net in list(fluid_todo):
        if memo.get(net) and not _named(net, fresh) and same(net, f_keys[net]):
            known[net] = memo[net]
            failed[net] = unsearched(net, memo[net]["why"])
            fluid_todo.remove(net)
    plugin = _fluid_plugin() if fluid_todo else None
    if plugin is not None:
        f_added, f_how, f_failed = plugin.route(flat, new, cat, fluid_todo, terrain, box, limit,
                                                budget=budget, jobs=js, region_of=region_of,
                                                pipe=ctx.pipe, standing=ctx.standing_pipes)
        for net in fluid_todo:
            for e in f_added.get(net, ()):
                new.add(e)
        added.update(f_added)
        how.update(f_how)
        failed.update(f_failed)
        for net in f_failed:
            if net in js:
                known[net] = {"key": f_keys.get(net), "why": f_failed[net]}
    xs = [t[0] + 1 for e in new.entities.values() for t in fkpmod.tiles_of(cat, e)]
    ys = [t[1] + 1 for e in new.entities.values() for t in fkpmod.tiles_of(cat, e)]
    new.size = (max(xs + [w]), max(ys + [h]))
    lines = []
    for net in sorted(js, key=fkpmod.natural_key):
        job = js[net]
        if net in abut:
            if job.direct:
                lines.append(f"routed    {net}: {len(job.direct)} -> "
                             f"{len({c for _d, c in job.direct})}, nothing to lay "
                             "(dropped straight in)")
            else:
                n_d, n_c = ((len(flat.nets[net].drivers), len(flat.nets[net].consumers))
                            if job.fluid and net in flat.nets
                            else (job.drivers(), job.consumers()))
                why = ("its boxes join directly" if net in direct_fluid
                       else "its ports meet on one edge")
                lines.append(f"routed    {net}: {n_d} -> {n_c}, nothing to lay ({why})")
        elif net in kept:
            lines.append(f"kept      {net}: its carriers are already laid (pinned)")
        elif net in patched:
            lines.append(f"patched   {net}: {patched[net]}")
        elif job.skip:
            lines.append(f"skipped   {net}: {job.skip}")
        elif net in manual:
            who = ("the build script leaves it to you (route --skip)" if _named(net, skip)
                   else "its net file leaves it to you (status: manual)")
            if net in planted:
                who += f"; FAILED: {failed[net]}"
            elif net in have:
                who += "; your carriers stand and join its ends"
            lines.append(f"manual    {net}: {who}")
        elif net in added and job.fluid:
            lines.append(f"routed    {net}: {how[net]}")
        elif net in added:
            lines.append(f"routed    {net}: {job.drivers()} -> {job.consumers()}, {how[net]}")
        else:
            lines.append(f"FAILED    {net}: {failed.get(net)}")
    for gone, _more, text in swaps:
        lines.append(f"promoted  {text.split(' crossed ', 1)[0]}: {gone[0]}, {gone[1]}, {gone[2]} "
                     f"are an underground pair now, so another net's belt crosses it")
    for key in sorted(rib_lines, key=fkpmod.natural_key):
        if all(n in added for n in ribs[key].nets):
            lines.append(rib_lines[key])
    short = {}
    for net in sorted(js, key=fkpmod.natural_key):
        if js[net].m2m is not None and net in added and net in todo:
            from . import m2m as m2mmod
            text, why = m2mmod.report(cat, js[net], added[net], list(new.entities.values()))
            lines.append(text)
            if why:
                short[net] = why
    sealed_units = [u for u in units if u]
    if sealed_units:
        # 43-hull (H5): every sealed unit's achieved hull (its entities and carriers, the 1-tile
        # closure, its gap, clipped to the frame it was routed in) into out/frames.json beside
        # the design; the parent's next layout and build keep out of it instead of the claim
        hull_lines = hullmod.record(flat, lay, cat, new, sealed, compiled, own_all, failed, store,
                                    cinfo)
        stored = 0
        for u, ckey in compiled.items():
            # 3.1.4: the unit whole, its routes laid this run and those that stand
            routes = routes_of(u) if store else None
            if routes is not None and not any(n in failed for n in own_all[u]):
                x0, y0, x1, y1, _t = sealed[u]
                inputs = {"frame": [x1 - x0, y1 - y0],
                          "parts": cinfo[u].get("parts") or {},
                          "nets": [_renamed(n, u, "") for n in own_all[u]],
                          "children": sorted((c[len(u) + 1:], k) for c, k in keys_of.items()
                                             if c.startswith(u + "/")),
                          "seeded": sorted(_renamed(n, u, "") for n in own_all[u]
                                           if seeds.get(n)),
                          "settings": repr(settings)}
                cinfo[u]["stored"] = _store_save(
                    store, ckey, cinfo[u]["module"], u, sealed[u],
                    {n: [new.entities.get(e.key, e) for e in routes[n]] for n in own_all[u]},
                    lay.insts[u].rot, inputs)
                stored += cinfo[u]["stored"]
        twin = sum(1 for s in reused.values() if s != "the compiled store")
        lines.append(f"compile   {len(sealed_units)} sealed module{'s' if len(sealed_units) != 1 else ''}"
                     f", each routed on its own in its frame "
                     f"({sum(len(own_all.get(u, ())) for u in sealed_units)} nets): "
                     f"{twin} laid as a twin "
                     "laid this build, "
                     f"{len(reused) - twin} from the compiled store"
                     + (f", {stored} stored" if store else ""))
        if store and store.out:
            lines += compiledmod.old_lines(store.out)
        lines += hull_lines
    for net, size, settled, took in groups:
        if size is None:
            lines.append(f"group     {net}: no way even with the nets laid this run lifted: the "
                         f"ground stops it, not the order ({took:.1f} s)")
            continue
        lines.append(f"group     {net}: laid again with {size} net{'s' if size != 1 else ''} in its "
                     f"way, {'all routed' if settled else 'not settled in the budget, left alone'}"
                     f" ({took:.1f} s)")
    lines += seal_checks(flat, new, cat)
    lines += port_checks(flat, new, cat)
    lines += _filter_loads(flat, new, cat)
    # 43-hierarchy: a net laid with no carrier (a stored route of nothing) is a pass-through in
    # the summary too: nothing was searched or laid, and nothing will pin it
    through = set(abut) | {n for n in added if not added[n] and n not in failed}
    return Routed(new, lines, sorted(set(added) | abut), failed, kept, passes, patched, again,
                  short, known, cinfo, sorted(through), pressure, levels)


def seal_checks(flat, lay, cat):
    """crosses-frame (PLAN-MODULES phase 3): a net's carrier inside a sealed module's frame that the net does
    not belong to -- a crossing that is not at a port -- or one of the module's own nets' carriers
    outside its frame. One line per carrier at fault; none when every sealed module is sealed.
    FRAME (2.0.40): an entity of the module's own (a machine, a template's belt) outside its frame.
    A carrier of another sealed module's net on the tiles the two frames share is not a crossing
    (2.0.75: overlapping frames share those tiles).

    5.0: a module's own entities and own nets are judged against its claim (``claim_shape_of``:
    its declaration or territory, the box the router lays them in), a foreign net against its
    hull (``frame_shape_of``, what other nets keep out of). The hull in out/frames.json is the
    last build's: the first build after a router change re-lays the unit and its new carriers
    may stand past the old hull but inside the claim, which is sealed (the twin tests' flake)."""
    out = []
    boxes = {}
    shapes = {}                                   # 41-hull: path -> its Frame (tiles, a polygon's)
    claims = {}                                   # 5.0: path -> its claim (own contents' frame)
    for path in lay.insts:
        if path in flat.insts and path in flat.sealed:
            try:
                shape = frame_shape_of(flat, lay, path, cat)
            except Exception:
                continue
            try:
                claim = claim_shape_of(flat, lay, path, cat)
            except Exception:
                claim = shape                     # no claim to read: its hull judges its own too
            boxes[path] = shape.box
            shapes[path] = shape
            claims[path] = claim

    def shared(path, net, tiles):
        """True when ``net`` is a net of a sealed module foreign to ``path`` (neither inside the
        other) whose frame holds ``tiles`` too."""
        scopes = [p for p in boxes if net.startswith(p + "/")]
        if not scopes:
            return False
        q = max(scopes, key=len)
        return not q.startswith(path + "/") and not path.startswith(q + "/") \
            and all(t in shapes[q] for t in tiles)

    # 54-presearch: each module judges only the entities that can be at fault in it: those with a
    # tile in its box (only they can stand inside), its own (their key under it) and its nets'
    # carriers. Every module walked every entity and worked out its tiles again: on the T6
    # flower (43,755 entities, 1284 sealed modules) 115 s of a no-op's 156 s route step (278 s
    # of 406 on the open flower, 3.2.1). Same lines, in the same order (the layout's).
    rows = list(lay.entities.items())
    tiles_at, by_bucket, by_prefix, by_net = [], {}, {}, {}
    S = 32
    for i, (key, e) in enumerate(rows):
        tiles = fkpmod.tiles_of(cat, e)
        tiles_at.append(tiles)
        for b in {(t[0] // S, t[1] // S) for t in tiles} or {None}:
            by_bucket.setdefault(b, []).append(i)        # None: no tiles, inside every frame
        for j, ch in enumerate(key):
            if ch == "/":
                by_prefix.setdefault(key[:j], []).append(i)
        net = e.attrs.get("net")
        if net:
            by_net.setdefault(net, []).append(i)
            for j, ch in enumerate(net):
                if ch == "/":
                    by_net.setdefault(net[:j], []).append(i)

    for path, rec in sorted(lay.insts.items()):
        if path not in boxes:
            continue
        frame, claim = shapes[path], claims[path]
        x0, y0, x1, y1 = claim.box
        where = f"{x0},{y0}..{x1 - 1},{y1 - 1}" if claim.is_box else \
            f"{x0},{y0}..{x1 - 1},{y1 - 1} ({claim.area} tiles of the box: its shape)"
        near = (set(by_prefix.get(path, ())) | set(by_net.get(path, ()))
                | set(by_bucket.get(None, ())))
        bx0, by0 = (min(frame.box[0], claim.box[0]), min(frame.box[1], claim.box[1]))
        bx1, by1 = (max(frame.box[2], claim.box[2]), max(frame.box[3], claim.box[3]))
        for bx in range(math.floor(bx0) // S, math.floor(bx1 - 1) // S + 1):
            for by in range(math.floor(by0) // S, math.floor(by1 - 1) // S + 1):
                near.update(by_bucket.get((bx, by), ()))
        for i in sorted(near):
            key, e = rows[i]
            net = e.attrs.get("net")
            tiles = tiles_at[i]
            inside = all(t in frame for t in tiles)          # the hull: a foreign net keeps out
            within = all(t in claim for t in tiles)          # the claim: its own stay in
            if key.startswith(path + "/") and not within:
                # FRAME (2.0.40): the module's own contents past its declared size (2.0.37's rib:
                # a row one tile past the south edge, its port under the assembler)
                out.append(f"FRAME     {key} ({e.name}) is part of sealed module {path} but stands "
                           f"outside its frame {where}: grow its size or "
                           "move it in")
                continue
            if not net:
                continue
            mine = net == path or net.startswith(path + "/")
            if inside and not mine and not shared(path, net, tiles):
                out.append(f"crosses-frame      {key} ({net}) stands inside sealed module {path}: a net "
                           "crosses a sealed frame only at a port's edge")
            elif mine and not within:
                # 5.0: a unit's own nets are searched in its claim (``claim_shape_of``), and the
                # hull is the last build's: a unit laid anew on other routes with its inside
                # unchanged (other hands buildable, a router upgrade, --cost) stands in its
                # claim but not in that hull, and every such carrier was a false line for one
                # build (the hull it records now is the next build's). So the claim judges it
                out.append(f"crosses-frame      {key} ({net}) belongs to sealed module {path} but stands "
                           "outside its frame")
    return out


def _in_box(t, box):
    return box[0] <= t[0] < box[2] and box[1] <= t[1] < box[3]


def port_checks(flat, lay, cat):
    """port, warn and never gate.

    2.0.48: a port is an edge of its module's frame, and the routes meet across it: the module's
    own on the tile just inside, the parent's on the tile just outside. A machine standing on
    either of those tiles (the rib's assembler against its port, say) leaves the route nowhere to
    meet the port. One line per taken tile; another module's route there is fine (a stack's next
    cell meets the port on the same edge).

    2.0.41 (PLAN-GLOBAL phase A): a committed port record and a pin must agree; the pin wins, since
    the source is what someone decided (the rebuild then records the pinned tile)."""
    out = []
    for key in sorted(getattr(flat, "port_records", ())):
        port = flat.ports.get(key)
        if port is None:
            continue
        rec = flat.port_records[key]
        why = record_misfit(port, rec)
        if why is not None:
            out.append(f"port      {key}: the committed tile {rec.x},{rec.y} is dropped: {why}")
    occ = {}
    for key, e in lay.entities.items():
        for tile in fkpmod.tiles_of(cat, e):
            occ.setdefault(tile, key)
    edges = getattr(flat, "_port_edges", None) or port_edges(flat, lay, cat)
    for key in sorted(edges, key=fkpmod.natural_key):
        pe = edges[key]
        name = f"{key.rsplit('/', 1)[0]}.{key.rsplit('/', 1)[1]}"
        for where, tile in (("inside", pe.inside), ("outside", pe.outside)):
            other = occ.get(tuple(tile))
            if other is None or other.startswith("~"):
                continue
            out.append(f"port      {name}: the tile {where} its edge, {tile[0]},{tile[1]}, is "
                       f"taken by {other}")
    return out


def _ports(flat):
    """The sealed modules' port edges of the layout being routed (``expand.port_edges``)."""
    return getattr(flat, "_port_edges", None) or {}


def _crossings(flat):
    """{(from tile, to tile)}: the edges a belt crosses at a port; a route's belt may point across
    one into the other side's belt (2.0.48)."""
    return frozenset((tuple(pe.src), tuple(pe.dst)) for pe in _ports(flat).values())


def _abuts(job):
    """A net whose one driver's belt points straight into its one consumer's first belt: two
    ports meeting on one edge (2.0.48, a stack's cells). It is connected and lays nothing."""
    if job.direct and not (job.taps or job.sources or job.starts or job.goals):
        return True                     # 3.0: every driver drops straight into its consumer
    if job.taps or job.sources or len(job.starts) != 1 or len(job.goals) != 1:
        return False
    (st, sh), (gt, gh) = job.starts[0], job.goals[0]
    return sh == gh and tuple(st) == (gt[0] + _DX[gh], gt[1] + _DY[gh])


#: the wall round a ``within`` region: wider than the longest underground jumps
_REGION_WALL = 11


def _region_ground(flat, js, regions):
    """PLAN-FOOTPRINT: -> region_of(net, ends=None), the tiles the ``route --avoid/--within``
    footprints (and the design's ``keep-out`` / ``within`` lines) keep ``net`` off. ``regions``
    [(mode, Frame in the factory frame, label, patterns)]: a pattern list (``--for``) names the
    nets; none, every net. Wave 2: a net inside a sealed module is given one too (its unit's
    compile key holds it, ``_region_part``), and a fluid net (``ends``: its connection tiles, a
    pipe job having no belt ends). ``avoid``: the footprint's tiles. ``within``: the footprint's
    box (with the net's ends grown by 2, room for a hand and the belt beside it) minus the
    footprint and those ends, and a wall ``_REGION_WALL`` thick round the box so no tunnel
    leaves it. The net's own ends are never kept off."""
    import fnmatch
    from .frame import Frame
    if not regions:
        return lambda net, ends=None: frozenset()
    tiles_of = {}
    memo = {}

    def region_of(net, ends=None):
        mkey = (net, None if ends is None else frozenset(map(tuple, ends)))
        got = memo.get(mkey)
        if got is not None:
            return got
        out = set()
        job = js.get(net)
        if ends is not None or job is not None:
            ends = {tuple(t) for t in (ends if ends is not None else job.ends())}
            for i, (mode, f, _label, pats) in enumerate(regions):
                if pats and not any(fnmatch.fnmatchcase(net, p) for p in pats):
                    continue
                if mode == "avoid":
                    if i not in tiles_of:
                        tiles_of[i] = frozenset(f)
                    out |= tiles_of[i] - ends
                    continue
                ok = f | Frame.from_tiles(ends).grow(2) if ends else f
                if ok.box is None:
                    continue
                x0, y0, x1, y1 = ok.box
                w = _REGION_WALL
                inner = Frame.from_box(x0, y0, x1, y1)
                out |= (inner - ok).tiles()
                out |= (Frame.from_box(x0 - w, y0 - w, x1 + w, y1 + w) - inner).tiles()
                out -= ends
        memo[mkey] = got = frozenset(out)
        return got
    region_of.on = True
    return region_of


def _region_part(region_of, nets, frame, rot):
    """PLAN-FOOTPRINT wave 2: the part of a sealed unit's compile key the regions of its nets
    make: [(net's own name, sorted tiles relative to the unit's frame, in the frame)], or [] when
    none has one (so a unit without regions keys as before). Its routes never leave its frame,
    so the tiles outside it change nothing."""
    if not getattr(region_of, "on", False):
        return []
    x0, y0, x1, y1 = frame[:4]
    tile = _UnitTurn(frame, rot).tile
    out = []
    for net in sorted(nets):
        r = region_of(net)
        if r:
            out.append((net.rsplit("/", 1)[-1], sorted(tile(t) for t in r
                                                     if x0 <= t[0] < x1 and y0 <= t[1] < y1)))
    return out


def _repair(flat, new, cat, js, order, added, failed, how, frames, box, limit, terrain,
            swaps=None, ribbons=None, rode=(), region_of=None, *, ctx):
    """Judge the belt routes laid this run; re-route a net that leaks or does not connect around
    the tiles at fault (promoting other nets' belts when nothing else routes, into ``swaps``),
    else refuse it (its carriers go, the judge's line is the reason). A ribbon's net (2.1,
    ``ribbons``: the ribbons, net -> ribbon, their report lines, net_frames, claims, joints) is
    re-routed with its whole ribbon, or the whole ribbon is refused.

    ``rode``: the nets that rode on another net's hand (Rory 11-11). One the judge finds apart
    (that hand went: its net was refused, or laid again with a hand of its own) is routed again
    as a net of its own, which lays its own hand; any other net found apart with no tile at
    fault is refused, as before."""
    avoid, soft_kept = {}, set()
    ribs, rib_of, rib_lines, net_frames, claims, joints = ribbons or ({}, {}, {}, None, {}, ())
    for round_ in range(_REPAIRS + 1):
        mine = [n for n in order if n in added]
        bad = _judge(flat, new, cat, mine, js)
        if not bad:
            return
        seen = set()
        for net in sorted(bad, key=order.index):
            reason, tiles = bad[net]
            if net in rib_of:
                key = rib_of[net]
                if key in seen:
                    continue
                seen.add(key)
                rib = ribs[key]
                why_all = "; ".join(f"{m}: {bad[m][0]}" for m in dict.fromkeys(rib.nets)
                                    if m in bad)
                for m in dict.fromkeys(rib.nets):
                    if m in bad:
                        avoid.setdefault(key, set()).update(bad[m][1])
                    for e in added.pop(m, ()):
                        new.entities.pop(e.key, None)
                    how.pop(m, None)
                rib_lines.pop(key, None)
                if round_ == _REPAIRS or not avoid.get(key):
                    for m in rib.nets:
                        failed[m] = f"ribbon {key}: {why_all}"
                    continue
                fnet, bnet = net_frames(rib.nets[0])
                near = set(avoid[key])
                if region_of is not None:
                    for m in rib.nets:
                        near |= region_of(m)
                for other, ts in claims.items():
                    if other not in rib.nets:
                        near |= ts
                from . import ribbons as ribmod
                got, why, summary = ribmod.route(cat, rib, list(new.entities.values()), fnet, js,
                                                 bnet, limit, terrain, near, joints, ctx=ctx)
                if got is None:
                    for m in rib.nets:
                        failed[m] = f"ribbon {key}: {why_all}; re-routed around it: {why}"
                    continue
                for m, laid in got.items():
                    added[m] = laid
                    how[m] = why[m]
                    for e in laid:
                        new.add(e)
                rib_lines[key] = summary
                continue
            # 4.0.34: an end only the build order would turn round (ug-order) is moved when a
            # route around it is found, else it stands as laid, and the ug-order line says so
            soft = reason.startswith(_ORDER_WHY)
            if soft and (round_ == _REPAIRS or net in soft_kept):
                continue
            old, old_how = added[net], how.get(net, "")
            for e in added.pop(net):
                del new.entities[e.key]
            how.pop(net, None)
            if round_ == _REPAIRS or (not tiles and net not in rode):
                failed[net] = reason
                continue
            avoid.setdefault(net, set()).update(tiles)
            if region_of is not None:
                avoid[net] |= region_of(net)
            # 5.0 step 6 (tests/test_net_contract.py): a sealed unit's net searches in its unit's
            # frame; the top level's blocks every sealed frame, the net's own included
            fnet, bnet = net_frames(net) if net_frames else (frames, box)
            got, why = _route_one(cat, js[net], list(new.entities.values()), fnet, js, bnet,
                                  limit, terrain, avoid[net], allow=_crossings(flat), ctx=ctx)
            if got is None and soft:
                added[net] = old
                how[net] = f"{old_how}; kept with a ug-order end: {reason}".lstrip("; ")
                for e in old:
                    new.add(e)
                soft_kept.add(net)
                continue
            if got is None and swaps is not None:
                prom = _route_promoted(cat, js[net], list(new.entities.values()), fnet, js, bnet,
                                       limit, terrain, avoid[net], _crossings(flat), ctx=ctx)
                if prom is not None:
                    got, why, mine = prom
                    gone = {k for s in mine for k in s[0]}
                    for k in gone:
                        del new.entities[k]
                    for s in mine:
                        for e in s[1]:
                            new.add(e)
                    _swap_added(added, mine)
                    swaps += mine
            if got is None:
                failed[net] = f"{reason}; re-routed around it: {why}"
                continue
            added[net] = got
            how[net] = why
            for e in got:
                new.add(e)

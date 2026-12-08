"""fkcore.route: the router chunk (CORE-V1.md §9): a factory's nets -> keyed route carriers.

Input: the flat netlist, the factory layout (its fragments placed, each role with an attach
point) and the catalog. For every net that has no carriers of its own yet, the router lays the
belts between the attach points: from each driver role's product belt (the route starts on the
tile its belt points into) to each consumer role's input belt (the route ends on the tile behind
its first belt, pointing into it). Output: carriers keyed ``~<net>/b<k>`` (belts), ``u<k>``
(undergrounds) and ``s<k>`` (splitters), ``net=<net>``, plus a report line per net. A net it
can't route is reported with the reason, never raised; nothing else is moved.

The search is the lane-state search (``fkcore.lanesearch``; router 5.0): one net is one job
(``_lane_job``, built by ``fkcore.lanejob``) whose state is a belt tile, its heading and what
each of its two lanes carries. Every driver must reach every consumer (CORE: a route is any
connected graph joining every driver to every consumer). The first driver's tree goes to every
consumer, branching by splitters; every other driver joins it where the search finds it
cheapest (a side-load, straight into an unfed root's back, a drop onto a tree belt). One driver
or many, one consumer or many, a belt end or a machine: the same job. Until 5.0 a net was laid
by v4's tile-state tree (forward or reversed) or by a hub of two trees; the finish (W16) took
those engines, their switch and their fallbacks out, so a net the lane search cannot lay fails
with its reason.

A consumer that is a single machine (a chest, an assembler cell: its role has no attach tile) is
reached by direct insertion: inserters beside the belt pick into it (``lanesearch.Tap``), keyed
``~<net>/i<k>``; how many, which type and which row are the search's, from the end's hand
options (``fkcore.handopts``). A single machine as a driver is emptied the same way, its hands
dropping onto the belt. A driver that puts its output down itself (3.0: a drill, a recycler;
``Catalog.drop_tile``, the game's drop vector) is reached by a belt over its drop tile, any
heading and no inserter (``NetJob.drops``; ``lanesearch.LaneJob.mines``, a start on that tile);
the tile is its net's end, so the through-belt of a cell may pass it. A recycler no belt reaches
that way is emptied by an inserter. One whose drop tile lies in a consumer of its net (a drill
into a furnace or a chest) feeds it straight: nothing to lay (``NetJob.direct``). Two machines
an inserter apart are linked by hands alone (``lanesearch.hand_link``), and a net asked more
than its belt carries gets more runs from the ladder's width rung (``fkcore.m2m.augment``).

Two nets that share a belt (``lanes A | B``, 2.0) are one job, ``A|B`` (``NetJob.parts``): the
lane search carries each net on its own lane, and ``fkcore.pairs`` joins two nets that arrive
on belts of their own.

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
the tiles it protects.

The nets of a unit are negotiated (``fkcore.unitroute``): each is laid seeing the others' tiles
at a price, and the ones that still clash are laid again. ``fkcore.connect`` is the judge: a
routed layout is done when every net is connected with no SPILL. The router runs it on its own
result: a net whose route leaks or does not connect is re-routed around the tiles at fault, else
refused with the judge's line. What a unit carries is judged by ``fkcore.flowcut``, and a unit
that is short climbs its ladder (``fkcore.ladder``).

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
from .steiner import Grid
from .ladder import RouteCtx
from . import unitroute
from . import handopts as handoptsmod

__all__ = ["NetJob", "Routed", "jobs", "route_layout", "route_unit", "route_net", "unit_order",
           "fluid_nets"]

_H = {0: 0, 4: 1, 8: 2, 12: 3}
_DX = (0, 1, 0, -1)
_DY = (-1, 0, 1, 0)
_BELT_KINDS = frozenset({"transport-belt", "underground-belt", "splitter"})
#: each inserter's reach (4.0.10: the game's, ``facts.json`` ``reach``; the hand-written table
#: before it had no bulk or stack inserter, so ``--hand bulk-inserter`` was refused)
_REACH = {"fast-inserter": 1, "inserter": 1, "burner-inserter": 1, "long-handed-inserter": 2,
          **factsmod.inserter_reach()}
_NEAR = 12         # tiles around a net's own ends it is searched in first (2.0.45)
_REPAIRS = 2       # judge-and-reroute rounds before a leaking net is refused
#: What a fluid net that failed the first pass gets for passes in another order
#: (``fluid_route.Pass.lay``; the build script's ``route --group-budget S``): counted in net
#: searches, ``fluid_route.SEARCHES_A_SECOND`` for each unit, never on a clock (SPEC U4). The finish, W10:
#: the belts' group try (GROUP_BUDGET, GROUP_MAX, GROUP_MARGIN: a failed net laid again with the
#: nets in its way, in new orders, on a clock) is gone; a unit's belt nets negotiate for the
#: ground (``fkcore.unitroute``), and nothing in a unit's belt routing reads a clock
FLUID_BUDGET = 3.0
#: 3.0: a net that failed is not searched again while its ends and the ground it was searched on
#: stand as they did (``route --again NET`` tries it); the 20261030-2352 world's six nets that
#: never route cost 5-10 s each in every build. Bump it when the router can find more.
#: 2 (review, store and keys): the key holds what the net is searched under (``_search_part``)
MEMO_VERSION = 2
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
    drops: dict = field(default_factory=dict)      # 3.0: {source key: tile} a drill drops onto
    # 5.0 review: a `balance` net (fkcore.balance): its consumers along one belt, no splitter.
    # A consumer before a splitter sees all of the flow and one after it half, and the search
    # has no flow model to keep every hand after the split (as a wide net's, LaneJob.rates)
    even: bool = False
    direct: list = field(default_factory=list)     # 3.0: [(driver, consumer)] dropped straight in
    # 53-lanetrace: the items the netlist gives the net (its lane's goal: a lane of it holds
    # these and nothing else); not part of the signature
    items: tuple = ()
    feeds: dict = field(default_factory=dict)   # 53-lanetrace: {tile: {"L", "R": items}} a
    #                                          sealed unit's out-port puts on the belt there
    # Rory 11-11: {(driver, consumer): net} the pairs another net's hand (laid this run, or
    # standing) already joins (``unitroute.hands_of``): the net rides on it instead of laying its own; not
    # part of the signature
    shared: dict = field(default_factory=dict)
    # what the search of the net said of the route it laid (``_route_one`` sets both anew): the
    # consumers the route leaves short, and its notes. Empty on a net no search of this run
    # touched (kept, skipped, left to the player, failed before a search): the ladder's
    # snapshot reads them for every net of the unit. Not part of the signature
    short: list = field(default_factory=list, compare=False)
    notes: list = field(default_factory=list, compare=False)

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
    maxflow: dict = field(default_factory=dict)    # a net the width rung widened -> why its max-flow is short
    memo: dict = field(default_factory=dict)       # 3.0: net -> {key, why} of a net that failed
    #: 3.1, the compile store: sealed unit -> {module, key, nets (its own, in order), from
    #: ("routed", "twin <unit>", "store", or None: not keyed), stored (1 when this run wrote it),
    #: refused (names the force can't build in the stored entry, which was not taken)}
    compiled: dict = field(default_factory=dict)
    #: 3.1.5: the nets of ``routed`` that lay nothing (two ports that meet on one edge, a drill
    #: dropping straight into its consumer): counted apart from the nets searched, so a build's
    #: summary says what it searched (a stack base's 584 pass-through nets read as "584 routed")
    passthrough: list = field(default_factory=list)
    #: PLAN-ORGANIC R2: the negotiation's history per unit that negotiated, unit path ('' the
    #: top level) -> {module, key, frame [w, h], rounds, pres, tiles [[x, y, hist], ...] relative to
    #: the unit's unturned frame}; ``fk layout --from`` seeds its price field from it
    pressure: dict = field(default_factory=dict)
    #: PLAN-ORGANIC D5: what each level searched this build, unit path ('' the top level) ->
    #: {nets: [the nets laid this run at that level], took: seconds}; a unit laid from the store
    #: or as a twin searched nothing and is not here. fkcore.flow's `level` lines read it
    levels: dict = field(default_factory=dict)
    #: 5.0: the inserter sizing this build routed with, {"need": ctx.need,
    #: "hand": ctx.hand_rate} (the build's ``RouteCtx`` is gone on return: read it here)
    sizing: dict = field(default_factory=dict)
    #: the finish, W11: net -> the nets whose carriers its route rides (a belt's free lane, a
    #: shared hand), sorted; the net file's ``rides:`` and ``fk status``'s dependency line
    rides: dict = field(default_factory=dict)
    #: the finish, W13: the rows the unit judges left short after the climbs
    #: (``fkcore.flowcut.Short``, every unit climbed this build: ``reason`` design, accepted or
    #: router, ``rung``, ``would``, ``why``, the element and its tile), and ``climbs``: one
    #: line a decision of the climbs (a try kept, a row stopped)
    shorts: list = field(default_factory=list)
    climbs: list = field(default_factory=list)
    #: the join of W13 and W15: {net: text} for the rows the climbs stopped at a rung the
    #: net's ladder accepts (``Short.reason`` accepted), the net file's ``accepted`` line
    accepted: dict = field(default_factory=dict)
    #: seconds the build's climbs took, and of them the unit judges' own (``judge_unit`` and
    #: the classification of its rows)
    climb_secs: float = 0.0
    judge_secs: float = 0.0
    #: SPEC B9: the nets a call for one unit or one net (``only``) left as they were, sorted
    left: list = field(default_factory=list)


class _Dressing:
    """The carriers of this build that carry a rider (the finish, W11): a host belt's ``net=``
    names the rider on the lane it rides, a shared hand's names both nets
    (``unitroute.with_rider``). ``rides`` {rider: its ``unitroute.Ride``}; ``orig`` {key: the
    carrier as its own net laid it}; ``by`` {key: {rider: lanes or None}}. ``put`` and
    ``take`` answer {key: the carrier as it reads now} for the caller to put on its ground
    and in the owner's carriers (``swap``)."""

    def __init__(self):
        self.rides, self.orig, self.by = {}, {}, {}

    def __contains__(self, net):
        return net in self.rides

    def _now(self, key):
        e = self.orig[key]
        for net, lanes in self.by.get(key, {}).items():
            e = unitroute.with_rider(e, net, lanes)
        return e

    def put(self, net, ride, find):
        """``net`` rides ``ride`` now. ``find(key)`` -> the carrier as it stands, or None."""
        want = {}
        for t, lanes in ride.belts:
            key = ride.keys.get(t)
            if key is not None:
                was = want.get(key) or (False, False)
                want[key] = (was[0] or lanes[0], was[1] or lanes[1])
        for key in [k for _t, k in ride.lent] + [k for _o, k in ride.hands]:
            want.setdefault(key, None)
        out = {}
        for key, lanes in want.items():
            if key not in self.orig:
                e = find(key)
                if e is None or not key.startswith("~"):
                    continue                # a template's belt is not written on
                self.orig[key] = e
            self.by.setdefault(key, {})[net] = lanes
            out[key] = self._now(key)
        self.rides[net] = ride
        return out

    def take(self, net):
        """``net``'s route is gone: it rides nothing, and what rode its carriers hangs (those
        riders stay in ``rides``: the judge finds them apart and they are routed again)."""
        out = {}
        self.rides.pop(net, None)
        for key in list(self.by):
            if key.startswith(f"~{net}/"):
                del self.by[key], self.orig[key]
            elif net in self.by[key]:
                del self.by[key][net]
                out[key] = self._now(key)
                if not self.by[key]:
                    del self.by[key], self.orig[key]
        return out

    @staticmethod
    def swap(carriers, new_of):
        """``carriers`` with the ones of ``new_of`` {key: carrier} in place."""
        return [new_of.get(e.key, e) for e in carriers]


#: PLAN-ORGANIC D5: the seconds one level (the top, or one sealed unit) may search before the
#: build's `level` line calls it `flat`; elaborate.LEVEL_NETS is the count on paper
LEVEL_SECONDS = 60.0
#: the finish, W13: the most entities a unit is judged and climbed at (``climb_unit``; a larger
#: level is not judged: the unit judge is one flow solve over the unit, and a level that size
#: is a ``flat`` finding); the options forced one at a time by rung 1; what a ring tile of the
#: hold costs the nets that stand on it when rung 4 negotiates them again
CLIMB_MAX = 1500
CLIMB_FORCED = 2
CLIMB_RING_PRICE = 4.0


class _Bounded(Grid):
    """A Grid that is also blocked outside a box, so no search wanders off the factory.
    ``ctx``: the route's settings; the grid takes its soft ground (``RouteCtx.softened``: a
    negotiated round)."""

    def __init__(self, blocked, box, spans=None, *, ctx):
        super().__init__(blocked, (), spans, soft=ctx.soft, ug_open=bool(ctx.costs.get("ug_open")))
        self.box = box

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
    _lane_asks(flat, cat, out)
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
    """A drop tile; ``hand``: an inserter may take the output instead (a recycler); ``m``: the
    heading (0-3) the machine drops towards, or None (read off the tile's place beside it)."""
    hand = False
    m = None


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
            job.drops[key].m = _heading(e)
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
    if not any(j.parts or j.wide or j.pin for j in jobs.values()):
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
    need = {k: feeders(k) & here for k, j in jobs.items() if j.parts or j.wide or j.pin}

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
    if job.parts or job.wide or job.pin or job.fluid:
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
        attrs = {"net": p.get("owner_net") or net}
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
#: earlygame"), 3.9.6 (Rory 11-14, bulk and more than 3 a link: a 9.6/s link is four fast hands):
#: a machine end one hand can't keep up with gets the hands of one of its options
#: (``_end_options``, ``fkcore.handopts``: sets of the force's hands that carry its flow), a
#: machine-to-machine link as many short hands as its flow asks (``_link_k``) and fit. The
#: finish, W16: the count per machine the old engines were handed (``_tap_counts``, capped at
#: TAPS_MAX = 6) is gone with them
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
    one hand of the best the force can build carries, 1 at least. 1 when nothing is known."""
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
#: The finish, target 3: in "last" a machine one long hand serves has both priced in one
#: search as well (``lanesearch.Tap.far_now``, ``Put.far_now``), and so has a driver machine a
#: set of long hands side by side serves (two carry 2.4/s), the set laid whole or not started.
#: 5.0 step 7: they are the ``hands`` of the net's ladder (``RouteCtx.ladder_of(net).hands``)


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
    (``ctx.need``; an end with none gets one hand of any kind), the rates and prices of
    every inserter type the force has (``_hand_rates``), and the room of the machine's two
    rings (``rect``). -> ([Option] cheapest first, rates, prices, flow), the rates and prices of
    the types no other type beats (``handopts``: of two of one reach, the one that moves as
    much for no more). No set meets the flow on the perimeter: [] (the search lays what fits);
    with the count fixed by the settings, that count."""
    # a lane pair's end (``A|B``): what both its nets bring the machine (one inserter picks
    # both lanes), or put on from it
    flows = [ctx.need[(n, key, side)] for n in fkpmod.net_names(net) or [net]
             if (n, key, side) in ctx.need]
    flow = sum(flows) if flows else None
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
    weighted = {n: p * hset.weight(n) for n, p in prices.items()}
    if not _own_names(net, ctx=ctx):
        lay = {n: (ctx.hands[0][0] if _REACH.get(n, 1) == 1 else n) for n in rates}
        opts = [handoptsmod.Option(tuple(sorted((lay[n], c) for n, c in o.hands)), o.rate,
                                   o.price) for o in opts]
        rates = {lay[n]: r for n, r in rates.items()}
        weighted = {lay[n]: p for n, p in weighted.items()}
    return opts, rates, weighted, flow


def _lack(job):
    """What net ``job``'s last search left short, as the negotiation compares it
    (``unitroute.negotiate``'s ``short_of``): the machines short first, then what they lack
    in items/s (``job.gap``, ``lanejob.lacks``), in one number: the count plus gap / (1 + gap),
    which stays under the next count. A route that leaves as many machines short as another
    but with less between them is not the better one for its fewer carriers (PLAN-ROUTER step
    5: rate is the goal; the test stage's round 1: with the landfill net's one long hand
    priced, the stone net's 30/s machine lost a fast hand, 27.5 -> 25.0/s, to a route of
    fewer belts that left the same two ends short)."""
    gap = max(0.0, float(getattr(job, "gap", 0.0) or 0.0))
    return len(job.short) + gap / (1.0 + gap)


def _far_now(opts, rates, ask):
    """Is the machine end one a long hand alone serves (``lanesearch.Tap.far_now``): one long
    hand is an option of its, and it carries the ask."""
    return ask is not None and any(
        o.count == 1 and _REACH.get(o.hands[0][0], 1) == 2
        and ask <= rates.get(o.hands[0][0], 0.0) + 1e-9 for o in opts)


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
        # (target 3) one hand whatever it is: named only where a long hand is priced at once
        far = _far_now(opts, rates, flow)
        return (side, "far") if far else None
    read = not opts or (side == "out" and flow > _lane_cap(cat) + 1e-9)
    return (side, [o.hands for o in opts], round(flow, 6) if read else None)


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


def _sizing(flat, cat, *, ctx, asks=None):
    """What flows through every machine's side of a belt net as the design asks, and what one
    hand carries: ({(net, machine, "in" | "out"): items/s}, the sizing hand's take in items/s)
    for ``ctx.need`` and ``ctx.hand_rate``, read from the ask table (``asks``, ``steps.asks``'
    result; made here when None). A consumer's take is its need at the utilisation the
    rate model solves (``routed.sizing_model``); a chest at a net's end takes its share of what
    reaches the sinks; a driver puts on what it makes. Every machine alike (12-07, Rory: no
    mall rule; a designer who wants a slow mall writes rate= on its chests, and the model
    carries it back to the makers); fluids are left out. ({}, 0.0) where the force has no hand
    to size by."""
    from . import lanes as lanesmod
    best = _sizing_hand(cat, ctx=ctx)
    hsize, bsize = ctx.hand_size
    take = lanesmod.inserter_rate(best, hsize, bsize, cat=cat)
    put = lanesmod.inserter_rate(best, hsize, bsize, onto_belt=True, cat=cat)
    if not take or not put:
        return {}, 0.0
    # SPEC A3: the one ask table (``steps.asks``); the router builds to its figures
    from . import steps as stepsmod
    need = stepsmod.need_of(asks if asks is not None else stepsmod.asks(flat, cat, ctx.model))
    return need, take


def _table_model(flat, cat, table, model):
    """The ask table (``steps.asks``' result) in the shape of a rate model, for the parts of
    the router that read their asks off one (the climb's judge ``flowcut.judge_unit``, the tap
    order ``_over_asks``, the through belts ``_thru``): ``model`` (the design's own solve) with

    - each machine's utilisation the highest share of its need the table asks at one of its
      inputs (of its make at an output, for a machine with no input row): full speed times
      ``duty=`` unless its nets supply less (SPEC A2, P1);
    - each chest's share of a net the figure of its row, and a net's ``delivered`` and
      ``to_sinks`` the net's total and what its chests are asked together;
    - what crosses each sealed port the figure of the port's row (``routed.port_flows``), so a
      module routed alone with open ports is asked what its ports state, where the rate model
      sends nothing through a port nothing is wired to.

    An end with no figure (intermittent, unrated on a shared net) asks nothing."""
    from . import rates as ratesmod
    ins, outs, sinks, port, shares = {}, {}, {}, {}, {}
    ports = getattr(flat, "ports", None) or {}
    for r in table.rows:
        rate = r.rate
        m = flat.machines.get(r.end)
        if r.end in ports:
            if rate is not None:
                k = (r.end, r.item)
                port[k] = max(port.get(k, 0.0), rate)
            else:
                port.setdefault((r.end, r.item), 0.0)
            continue
        if m is None:
            continue
        if m.sink:
            if r.role == "consumer":
                shares[(r.end, r.net, r.item)] = 0.0 if rate is None else rate
                if rate is not None:
                    sinks[(r.net, r.item)] = sinks.get((r.net, r.item), 0.0) + rate
            continue
        if rate is None:
            continue
        full = (m.needs if r.role == "consumer" else m.makes).get(r.item, 0.0)
        if not full or full >= INF_RATE or rate >= INF_RATE:
            continue
        tab = ins if r.role == "consumer" else outs
        tab[r.end] = max(tab.get(r.end, 0.0), rate / full)
    util = dict(model.util)
    for key in set(ins) | set(outs):
        util[key] = ins[key] if key in ins else outs[key]
    nets = dict(model.nets)
    for (net, item), st in model.nets.items():
        tot = table.nets.get(net)
        total = getattr(tot, "total", None)
        if total is None:
            continue
        nets[(net, item)] = _replace(
            st, delivered=total, to_sinks=sinks.get((net, item), st.to_sinks
                                                    if (net, item) not in sinks else 0.0))
    share = dict(model.sink_share)
    share.update(shares)
    got = _replace(model, util=util, nets=nets, sink_share=share)
    for k in ports:
        for item in dict.fromkeys(ports[k].all_items):
            port.setdefault((k, item), 0.0)
    got._port_flows = (flat, port)
    got._rows = {(r.net, r.end, r.role, r.item): r.rate for r in table.rows}
    took, put = {}, {}
    for r in table.rows:
        if r.rate is not None:
            tab = took if r.role == "consumer" else put
            tab[(r.net, r.item)] = tab.get((r.net, r.item), 0.0) + r.rate
    got._totals = {}
    for ni, v in took.items():
        net = flat.nets.get(ni[0])
        total = getattr(table.nets.get(ni[0]), "total", None)
        if net is not None and len(net.items) > 1:
            total = min(v, put.get(ni, 0.0))        # a net of several items: each its own
        got._totals[ni] = (total, v, put.get(ni, 0.0))
    return got


def _over_asks(flat, cat, model):
    """{(net, machine): items/s} what each consumer end can take of a net above what the
    design's rate model asks of it (``model``, ``RouteCtx.model``): a machine the rates of the
    model with every net's supply unlimited (``routed.sizing_model``) run faster than the
    design's own (its output drains: a chest takes it), by its need times the difference; a
    chest with no rate= all that reaches it (INF). Absent where it is 0. The lane search taps
    the ends of a net that take least above their asks first along its belt
    (``lanesearch.Tap.over``): an end upstream takes what it can, and one with room above its
    ask leaves the ends behind it short (the review of 5.0, empirical[6])."""
    from . import routed as routedmod
    if model is None:
        return {}
    free = routedmod.sizing_model(flat, model)
    out = {}
    for name, net in flat.nets.items():
        for key, item in net.consumers:
            m = flat.machines.get(key)
            if m is None or cat.is_fluid(item) or m.extra.get("port"):
                continue
            if m.sink:
                r = INF_RATE if m.drain is None else 0.0
            else:
                r = m.needs.get(item, 0.0) * (free.util.get(key, 1.0) - model.util.get(key, 1.0))
            if r > 1e-9:
                out[(name, key)] = out.get((name, key), 0.0) + r
    return out


def _thru(flat, cat, model=None):
    """``RouteCtx.thru``: {net: items/s} what the sealed units' ports bring into a belt net
    as the design asks (``routed.port_flows``), for the nets a machine drives too (a stack
    cell's through belt: ``net p: p_in, plant -> p_out``). {} for a design with no such net."""
    from . import routed as routedmod
    ports = getattr(flat, "ports", None) or {}
    if not ports:
        return {}
    out, flows = {}, None
    for name, net in flat.nets.items():
        keys = [(k, i) for k, i in net.drivers if k in ports and not cat.is_fluid(i)]
        if not keys or len(keys) == len(net.drivers):
            continue
        if flows is None:
            flows = routedmod.port_flows(flat, model if getattr(model, "_port_flows", None)
                                         else routedmod.sizing_model(flat, model))
        total = sum(flows.get(ki, 0.0) for ki in keys)
        if 0 < total < INF_RATE:
            out[name] = total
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


# -- walks, links ---------------------------------------------------------------------------------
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


def _link_ks(job, *, ctx):
    """{(driver key, consumer key): inserters} every machine pair's link count (``_link_k``)."""
    return {(sk, tk): _link_k(job.net, sk, tk, ctx=ctx) for sk, _r in job.sources for tk, _t in job.taps}


def _hand_link(src, dst, grid, taken=(), k=1, *, ctx):
    """Up to ``k`` inserters from machine rect ``src`` into ``dst`` as plan entities, on free
    tiles not in ``taken`` (``lanesearch.hand_link``: the one inserter move of the search; the
    force's hands, ``ctx.hands``, and vectors, ``ctx.arms``)."""
    from . import lanesearch as ls
    return [ls.hand_plan(mv) for mv in ls.hand_link(
        src, dst, lambda q: q not in taken and not grid.blocked(q), k, ctx.hands[-1], ctx.arms,
        soft=getattr(grid, "soft", None))]


def _tiles_of(plans):
    return {(math.floor(p["x"]), math.floor(p["y"])) for p in plans}


def _hand_from(job, key):
    """Whether an inserter may take from driver machine ``key`` of ``job``: not a drill that
    drops onto a belt (``_Drop.hand`` False); a recycler's drop may be emptied by a hand."""
    return key not in job.drops or getattr(job.drops[key], "hand", False)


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


def _cut_feeds_own(t, p, s):
    """Would ``p``, left a leaf by cutting ``s`` off, point into a carrier of the tree's own?
    A leaf runs its arrival heading (``LaneTree.out_heading``): where the leg turned into ``s``
    that is a new tile, and a belt of the tree there makes a loop or a second side feed the
    lanes know nothing of (review, balancers: a balance net's last leg turned off its own
    trunk's side, and the cut turned it back into the trunk, a ring)."""
    d = t.edir_at.get(p, p[2])
    front = (p[0] + steinermod.DX[d], p[1] + steinermod.DY[d])
    if front == (s[0], s[1]):
        return False
    return any(o[0] != "ins" for o in t.tiles().get(front, ()))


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
                                        and not _cut_feeds_own(t, p, s) for _h, p in preds[s])]
        if not cut:
            return t
        for s in cut:
            for _h, p in preds[s]:
                t.succ.pop(p, None)
            t.sink_at.pop(s, None)
            t.also = {i: a for i, a in t.also.items() if a != s}
            t.lanes.pop(s, None)
        t.touch()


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
            # a driver's line says why its next hand did not join, then what stands on its
            # rings; a consumer's what stands on its rings, or that no belt came to a free tile
            said = [f"the next hand {info['why']}"] if info.get("why") else []
            text += "; blocked: " + ("; ".join(said + why) if said or why else
                                     "no belt of the net reaches a free hand tile")
            if info.get("thin"):
                gain, ask, lose = info["thin"]
                text += (f"; a splitter's branch to one more hand would carry {gain:.2f}/s of "
                         f"the {ask:.2f}/s it asks"
                         + (f" and take from {', '.join(lose)}" if lose else ""))
        elif info.get("why"):
            text += f"; blocked: the next hand {info['why']}"
        out.append(text)
    return out


def _lane_job(cat, job, blocked, spans, box, limit, straight=False, standing=None, ents=(),
              allow=frozenset(), relax=True, member=None, *, ctx):
    """A belt net as one lane-state job (``fkcore.lanesearch``), whatever its ends ask of the
    lanes: built by the one builder (``fkcore.lanejob.build``: a plain net, a lane pair, a pair
    that comes in paired, a wide net, a pin) and searched by ``lanejob.run``. The first
    driver's tree to every consumer, then every other driver attached to it where the search
    finds it cheapest, by the moves of the lane table (a side-load onto the tree, straight into
    an unfed root's back, a drop onto a tree belt), no splitter merging the drivers. A driver
    reaches a consumer the way its items really flow, so a later stage that adds a driver grows
    the same tree. One driver or many, one consumer or many.

    5.0 step 2.3: every machine end goes in with its hand options (``_end_options``,
    ``fkcore.handopts``): an end is met when any one option's hands are laid, and which option,
    which tiles, the near or the far row, which side and which hand are the search's, priced.
    Nothing counts a machine's hands or names their type beforehand. Where no option fits, what
    fits is laid and the report says what it carries, the cheapest option that would have met
    the flow, and what stood in its way. A hand may stand on a tile another net's route holds
    this negotiation round, at that tile's price (the finish, W10: the tiles kept for the nets
    laid later, ``_leave``, are gone; the ring tiles are the negotiation's,
    ``fkcore.unitroute``). A machine's drops spread over both lanes where one lane cannot take
    its flow (``LaneJob.cap``).

    The search runs once in the common case. More searches are the same job with a
    ``lanejob.Delta``: for a machine left short by short
    hands first (the hand settings' far row "last") whose options hold long hands, both rows
    priced in one search, and where that too leaves it short, the same laid towards its
    cheapest option (``Delta.forced``; test round 2); each is kept where the ends lack less.
    (The finish, W5: the machine's
    cheapest options forced one at a time after that are gone: an option's hands are counted
    against the edge tiles they share, ``handopts.room_of``, so the list holds no set the
    perimeter cannot take; one option forced is the ladder's rung, ``lanejob.Delta.forced``.)

    ``straight``: no turn (``LaneJob.straight``). ``standing`` (5.0 step 3,
    ``lanesearch.Standing``): what stands of the net; the job's tree is seeded with it and
    the search lays only what the ends that do not stand in it need (``_grow_net``); the tree
    is left in ``job.grown``. ``member`` (the finish, W9): 0 or 1, one net of a lane pair over
    what stands of the pair (``lanejob.build``); the plan is that net's tree. ``ents``: what stands (the lane graph a pair's lanes are judged
    on, ``pairs.write``). ``relax`` False: a wide net or a pin is not offered on any lane yet
    (``lanejob.build``).
    -> (plan entities, report text) for a plain net and a pair that comes in paired; (the
    carriers as the record has them, report text) for a pair, a wide net and a pin
    (``pairs.write``); or (None, why)."""
    from . import lanejob
    from . import lanesearch as ls
    from . import pairs as pairsmod
    job.short = []
    job.gap = 0.0           # what the ends ``short`` names lack, items/s (``_lack``)
    job.notes = []
    job.ride = None
    job.apart = None        # ``lanejob.thru_of``: the through belt kept on a lane of its own
    net = job.net
    hset = ctx.ladder_of(net).hands
    grid = _Bounded(blocked, box, spans, ctx=ctx)
    asked = member is None and lanejob.kind(job) in ("pair", "wide", "pin")
    # the finish, W11: what stands is a host (``unitroute.HostView``, handed in by the unit
    # pass as ``ctx.hosts``): a plain net's search may enter, ride and pick off other nets'
    # belts. A pair, a wide net, a pin and a growth get none yet
    # the finish, W13: a climb's search is the same job with the rung's delta
    # (``RouteCtx.climbing``)
    base = ctx.delta or lanejob.Delta()
    hosts = ctx.hosts(net) if ctx.hosts is not None and not asked and member is None \
        and standing is None and lanejob.kind(job) == "plain" else None

    def accept(v, res):
        if lanejob.kind(v.sub) in ("pair", "wide", "pin"):
            return pairsmod.write(cat, job, v, res, ents)
        return True, ""

    def once(delta):
        vs = lanejob.build(cat, job, ctx, standing=standing, delta=delta, straight=straight,
                           grid=grid, relax=relax, member=member)
        return lanejob.run(grid, vs, ctx, limit, hosts=hosts or (), accept=accept)

    def far_short(v, res):
        return [v.job.goals[k] for t in (res.trees.values() if res is not None else ())
                for k in t.short if isinstance(k, int) and v.job.goals[k].far_types()]
    v, res, got = once(base)
    if hset.far.mode == "last" and base.far_last is None:
        # short hands first left a machine short where a set with long hands is among its
        # options: once more with both rows priced in one search ("auto"), kept where the
        # ends lack less. Where that too leaves such a machine short, once more laid
        # towards its cheapest option from its first hand (test round 2: a leg at a time
        # towards whichever option gets a hand drifted to a set of short hands whose belts
        # took the far row the rest's long hands needed, 12.86 of 15/s on a 3x3 where the
        # cheapest option, 1 plain + 12 long, fits)
        for cheapest in (False, True):
            short = far_short(v, res) if v is not None else []
            if not short:
                break
            forced = dict(base.forced)
            if cheapest:
                forced.update((g.name, g.options_all[0]) for g in short
                              if g.name not in forced and getattr(g, "options_all", None))
            v2, res2, got2 = once(_replace(base, far_last=False, forced=forced))
            if v2 is not None and lanejob.lacks(v2, res2) < lanejob.lacks(v, res):
                v, res, got = v2, res2, got2
    if v is None:
        return None, got
    lj = v.job
    notes = []
    job.gap = lanejob.lacks(v, res)[1]
    for me, tree in sorted(res.trees.items() if res is not None else ()):
        # the machines left short of hands (``_sink_short``)
        job.short += [lj.goals[k].name if isinstance(k, int) else k for k in tree.short]
        notes += [f"short: {line}" for line in _short_lines(job, lj, tree, box, me)]
        # (the finish, W10) and the ones a splitter left with less than their hands had
        job.short += [n for n in tree.starved if n not in job.short]
        notes += [f"short: {n} gets half of what its hands had (a splitter is the only way "
                  f"on to the net's next end)" for n in tree.starved]
    if v.note:
        notes.append(f"{v.note} ({v.before})" if v.before else v.note)
    job.apart = bool(lj is not None and lj.thru)
    if lj is not None and (lj.thru or lj.mixed):
        # the finish's target 2 (``lanejob.thru_of``): whether the through flow and the
        # machines' drops were kept on a lane each, in words (the unit judge cannot say: its
        # in-port brings the flow on whichever lane takes it)
        if lj.thru:
            notes.append(f"the {lj.thru:.2f}/s that comes in by its belt end kept off the "
                         "lane its machines drop on")
        else:
            notes.append(f"lanes: the {lj.mixed:.2f}/s that comes in by its belt end and "
                         "its machines' drops may meet on one lane (more than a lane's "
                         f"{lj.cap:.2f}/s together): no route keeps them apart")
    if lanejob.kind(v.sub) in ("pair", "wide", "pin"):
        laid, text = got
        job.rode = list(v.ridden)
        job.notes = notes
        job.grown = res.trees.get(1) if res is not None else None
        return laid, text + "".join(f"; {n}" for n in notes)
    me = 1
    tree = _no_tails(res.trees[me], net, standing.used() if standing else ())
    job.grown = tree
    c = tree.counts()
    links = [ls.hand_plan(mv[:4]) for mv in tree.links]
    job.rode = list(tree.ridden)
    direct = _direct_how(links, tree.ridden, job.shared) if links or tree.ridden else ""
    if hosts and tree.rides:
        job.ride = unitroute.Ride(
            [((s[0], s[1]), tuple(x == me for x in tree.lanes.get(s, (0, 0))))
             for s in tree.rides],
            [b for g in lj.goals if isinstance(g, ls.Tap) for b in g.borrowed(tree)],
            key_at=hosts.key_at)
    # what the report says past the counts; a growth's report says the same (``_grow_net``)
    job.notes = notes
    if not tree.own() and not tree.taps and not tree.drops:
        plan, text = tree.entities(net), direct
    else:
        joins = {}
        for s, mv in tree.succ.items():
            if mv[0] == "side" and tree.roots.get(s, ((), ("",)))[1][0] != "stub":
                joins["side-loads"] = joins.get("side-loads", 0) + 1
        attached = sum(1 for _q, *_r in tree.drops) - len(
            [r for r in tree.roots.values() if r[1][0] in ("drop", "carry")])
        if attached:
            joins["drops onto the tree"] = attached
        if tree.mines:
            joins["drills on their drop tiles"] = len(tree.mines)
        said = ", ".join(f"{n} {w}" for w, n in joins.items())
        ins = len(tree.taps) + len(tree.drops) - c["carries"]
        text = (f"{c['belts']} belts, {c['undergrounds']} underground ends, {c['splitters']} "
                f"splitters" + (f", {ins} inserters" if ins else "")
                + _carry_how(c)
                + f", lane search ({job.drivers()} drivers on one tree"
                + (f": {said}" if said else "") + (", straight" if straight else "") + ")")
        text += "".join(f"; {n}" for n in notes)
        plan, text = tree.entities(net), (f"{direct}, then {text}" if direct else text)
    if lanejob.kind(v.sub) == "paired" and res is not None and len(res.trees) > 1:
        # 5.0.1 (exp10): a paired pair searched as two ids, the right net's makers onto the
        # left net's tree where its right lane holds them: both trees are the paired net's
        for me2, t2 in sorted(res.trees.items()):
            if me2 != me:
                plan = plan + _no_tails(t2, net, ()).entities(net)
        left, right, _pair = job.parts
        # a belt whose lanes hold one net alone (a maker's leg before it side-loads onto the
        # trunk) is that net's: the paired name says which lane holds which, and a leg's
        # items ride whichever lane its hand gives them
        names, alone = {lanejob.A_: left.net, lanejob.B_: right.net}, {}
        for t in res.trees.values():
            held = {s: {x for x in t.lanes.get(s, ()) if x in names} for s in t.own()}
            for s in held:
                ids, at, seen = held[s], s, set()
                # a tile that holds nothing yet (a leg's head, before its maker's drop) is
                # what the belt it runs into holds
                while not ids and at not in seen and at in t.succ:
                    seen.add(at)
                    kids = [c for c in ls._children(t.succ[at]) if c in held]
                    if not kids:
                        break
                    at = kids[0]
                    ids = held[at]
                if len(ids) == 1:
                    alone[(s[0], s[1])] = names[next(iter(ids))]
        maker = {key: part.net for part in (left, right) for key, _r in part.sources}
        for e in plan:
            if e.get("name") in ("transport-belt", "underground-belt"):
                at = alone.get((int(e["x"] // 1), int(e["y"] // 1)))
                if at is not None:
                    e["owner_net"] = at        # ``_carriers`` keeps it
            elif "->" in str(e.get("link", "")):
                # a maker's hand carries its own net only (onto its leg or the trunk)
                at = maker.get(str(e["link"]).split("->", 1)[0])
                if at is not None:
                    e["owner_net"] = at
        text += f"; each net's makers onto its own lane ({left.net} on the left lane, " \
                f"{right.net} on the right)"
    if not asked:
        return plan, text
    # a wide net or a pin laid on any lane: its carriers, as a plain net's are written
    laid = _settle_leaves(cat, _carriers(job, plan, net), ents, allow=allow)
    if laid is None:
        return None, "a tapped belt's last tile points into another net's belt"
    return laid, text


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
            # (the finish, W9: by the nets the two carry, not by how ``net=`` is written: one
            # net of a lane pair runs into the pair's belt on purpose)
            return o is not None and o.key not in allow and (
                not set(fkpmod.net_names(o.net)) & set(fkpmod.net_names(e.net)) or o.key in also)

        if not bad(h):
            out.append(e)
            continue
        behind = (tx - _DX[h], ty - _DY[h])
        # 5.0.1 (fuzz z3_5): a belt of one plain net that nothing of its own feeds from behind
        # (a hand's drop onto a lone tile, tapped there) may face any way clear of other nets'
        # belts, back included: its items are dropped and picked on the one tile
        lone = behind not in mine and "|" not in str(e.net or "") and not any(
            (bx, by) == behind and _heading(o) is not None
            and (bx + _DX[_heading(o)], by + _DY[_heading(o)]) == (tx, ty)
            for o in ents if _is_belt(cat, o) for (bx, by) in fkpmod.tiles_of(cat, o))
        turns = [d for d in ((h + 1) % 4, (h + 3) % 4) + (((h + 2) % 4,) if lone else ())
                 if not bad(d) and (tx + _DX[d], ty + _DY[d]) not in mine]
        if (behind not in mine and not lone) or not turns:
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


def _lane_asks(flat, cat, js):
    """A net on both lanes of its belt (``width 2``, or a flow above one lane with two or more
    drivers) is ``NetJob.wide``, and one the source pins to a lane (``lane L``) is
    ``NetJob.pin``: what its ends ask of the lanes in its lane job (``lanejob.build``: both
    lanes at every consumer, or the one lane and the other empty). A wide net's ``rates`` are
    what each driver puts on, so the search fills one lane, then the other (Rory, 2026-10-28:
    the router picks the grouping; nothing prescribes it). Until the finish (W4) such a net
    was made a pair of itself (``_widen``)."""
    cap = _lane_cap(cat)
    for net, job in list(js.items()):
        fn = flat.nets.get(net)
        if fn is None or job.parts or job.fluid or job.skip or not job.drivers() or \
                not job.consumers() or net in getattr(flat, "lane_of", {}) or fn.width > 2:
            continue          # 2.1: a wide net (width above 2) is a ribbon (fkcore.ribbons)
        pin = fn.lane if fn.width < 2 else None
        if pin is None and (job.drivers() < 2 or
                            fn.width < 2 and _flow(flat, fn) <= cap + 1e-9):
            continue
        # a wide net balances its drivers' flow over both lanes; a pin puts it all on one, by a
        # stub (the search lays no stub on a net that balances its flow)
        job.wide, job.pin = pin is None, pin
        job.rates = {(entry[0] if isinstance(entry[0], str) else tuple(entry[0])):
                     _driver_rate(flat, fn, entry, path) for entry, path in job.drv} \
            if pin is None else {}
        if not job.items:
            job.items = tuple(fn.items)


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


def _search_part(net, *, ctx):
    """What the failure memo's key (``_ground_key``) says of the settings ``net`` is searched
    under, beyond its ground: the ladder that reaches it without its accepts
    (``rungs.routing``), the force's hand sizes and the pinned hand, each only where it is not
    the default. A net that failed under a ladder that took a way away is searched again when
    the ladder gives it back."""
    from . import rungs as rungsmod
    from .ladder import Ladder
    lad = rungsmod.routing(ctx.ladder_of(net))
    return (((("ladder", repr(lad)),) if lad != Ladder() else ())
            + ((("hand size",) + tuple(ctx.hand_size),) if tuple(ctx.hand_size) != (1, 1) else ())
            + ((("pinned", ctx.pinned),) if ctx.pinned else ()))


def _route_one(cat, job, ents, frames, js, box, limit, terrain=(), avoid=(), spans=None,
               allow=frozenset(), promoted=frozenset(), soft=None, *, ctx):
    """One net's route in ``box``: first in its own neighbourhood (``_near_box``), then, if that
    fails, in the whole box, so bounding the search never loses a route the box allowed. 2.1.26:
    when the whole box would cost more than ``WALK_BUDGET``, in boxes twice as big in turn, as far
    as the budget allows; then it fails, saying how far it looked. ``promoted``: tiles freed for it
    (``_route_promoted``). ``soft``: {tile: extra cost} of the tiles only other nets' routes hold
    (``unitroute.negotiate``): its lane job may lay belts there, paying."""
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
        # the widest box: a wide net or a pin that finds no join for its lanes there is
        # offered on any lane (``lanejob.build``'s ``relax``)
        got, how = _route_in(cat, job, ents, frames, js, b, limit, terrain, avoid, spans, allow,
                             promoted, soft, relax=k == len(boxes) - 1, ctx=ctx)
        if got is not None:
            break
    return got, how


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
                  allow=frozenset(), flat=None, *, ctx):
    """3.0 ``fk seed NET``: one net laid through carriers the player pinned (a splitter, a belt,
    a short run), the rest of it the router's (Rory, 2026-11-01: "a manual way to just pin the
    splitter in"). Each driver goes to the seed's nearest way in, each consumer comes from its
    nearest way out, a piece of the router's own search each, laid on the seed and the pieces
    before it. -> (carriers, report text) or (None, reason).

    3.0 (the walker's blueprints): a seed may hold inserters too. One that picks from a machine
    and drops on a seed belt feeds it from that driver, one that picks from a seed belt and drops
    into a machine feeds that consumer, so the router lays no hand of its own for them.

    The finish, W9: a seed is what stands of the net with nothing taken up
    (``lanesearch.Standing`` with ``must_keep``), and the net is grown from it by its own lane
    job (``_grow_net``), whatever its kind: a plain net, a wide net, a pin, a lane pair (the
    seed is a belt of both). Where the seed is no tree the search can go on from (two runs
    apart, a hand that joins no end yet), a net on one belt is laid piece by piece as before:
    each driver to the seed's nearest way in, each consumer from its nearest way out."""
    if job.fluid:
        return None, "a seed takes a belt net (not a pipe)"
    grown = why_not = None
    if flat is not None:
        pinned = []
        for e in seed:
            lanes = cat.has_entity(e.name) and cat.kind(e.name) in fkpmod.LANE_TYPES
            pinned.append(fkpmod.Entity(e.key, e.name, e.x, e.y, e.dir, dict(
                e.attrs, net=job.net if lanes else fkpmod.hand_net(job.net))))
        grown, why_not, _held = _grow_net(flat, cat, connectmod.endpoints(flat), job, pinned,
                                          list(ents), frames, js, box, limit, terrain, avoid,
                                          seed=True, ctx=ctx)
        if grown is not None:
            return grown, why_not
    if job.parts or job.wide or job.pin:
        return None, (f"the lane search does not grow the net from the seed ({why_not}), and "
                      "only a net on one belt is laid through a seed piece by piece")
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
              allow=frozenset(), promoted=frozenset(), soft=None, relax=True, *, ctx):
    from . import lanejob
    net = job.net
    job.ride = None
    ents, frames = _clipped(ents, frames, box)
    if terrain:
        terrain = _clipped((), terrain, box)[1]
    blocked = (_ground(cat, ents, frames, js, net, terrain, box)
               | (set(avoid) - set(job.ends()))) - set(promoted)
    spans = _ug_spans(cat, ents) if spans is None else spans
    kind = lanejob.kind(job)
    if kind != "plain":
        # lanes asked (a pair, a pair that comes in paired, a wide net, a pin): the lane job
        # and nothing else, drills among its drivers or not (the finish, W6)
        return _lanes_asked(cat, job, kind, ents, blocked, spans, box, limit, allow, soft,
                            relax, ctx=ctx)
    # negotiated: the search may lay belts on what only other nets' routes hold, paying (a
    # tile its own ground blocks stays blocked)
    soft = unitroute.unblocked(soft, blocked)

    def search(ctx):
        # a plain belt net is one lane-state job (``_lane_job``), whatever its ends: one driver
        # or many, machines, belt ends, drills, a carry hop. A straight net (``NetJob.straight``:
        # a stack cell's through belt, Rory 2026-10-26, "every belt routing as 3 belts in a
        # row, no bends"; 5.0, D4: `net NAME straight:` in the source) is searched straight
        # first; the source's word is the only shape tried, a stack cell's net then goes any
        # way. The finish, W16: no other engine lays a belt net (the tile-state tree, the hub
        # and 4.3.0's straight belt are gone, with FK_LANE_HUB)
        sctx = ctx.softened(soft)
        # (the finish's target 2: a stack cell's through belt that its machines cannot share
        # a lane with is not laid straight: the straight run puts both on the one lane a hand
        # reaches, ``lanejob.thru_of``; the source's own ``straight`` word is still honoured)
        if job.straight and job.straight != STRAIGHT_NET and lanejob.thru_of(cat, job, sctx):
            plan, why = _lane_job(cat, job, blocked, spans, box, limit, ctx=sctx)
            if plan is not None and getattr(job, "apart", None):
                return plan, why
        if job.straight:
            plan, why = _lane_job(cat, job, blocked, spans, box, limit, straight=True, ctx=sctx)
            if plan is not None:
                return plan, why
            if job.straight == STRAIGHT_NET:
                return None, (f"no straight route (net {job.net} straight)"
                              + (f": {why}" if why else ""))
        return _lane_job(cat, job, blocked, spans, box, limit, ctx=sctx)
    # route --cost with open-ground tunnels (``ug_open``) is this one search too: the lane
    # search branches off a trunk of tunnels (the belt between two tunnels, a met end taken up
    # and laid again), so 4.0.17's second search with tunnels under what stands only is gone
    plan, how = search(ctx)
    if plan is None:
        return None, how
    ride = getattr(job, "ride", None)
    if ride:
        # the host belts it rides: its own belts point into those on purpose
        allow = set(allow) | set(ride.keys.values())
    laid = _settle_leaves(cat, _carriers(job, plan, net), ents, allow=allow)
    if laid is None:
        return None, "a tapped belt's last tile points into another net's belt"
    return laid, how


_BELT_NAMES = ("transport-belt", "underground-belt", "splitter")


def _lanes_asked(cat, job, kind, ents, blocked, spans, box, limit, allow, soft, relax, *, ctx):
    """A net whose ends ask lanes, by its lane job (``_lane_job``): a pair (two nets, a lane
    each), a wide net (both lanes), a pin (one lane, the other empty), and a pair whose two
    nets come in on one belt already (both start where a paired port's belt crosses into a
    stack cell, 2.0.48; a river's tap from its mouth port, 45-pairports): one lane job from
    that start, which holds both lanes (5.0, PLAN-ROUTER step 1: "a paired port is a start
    holding (A, B)"), straight first (a stack cell's through belt), then any way; every belt
    end wants both lanes, so no side-load squeezes them together.
    -> (carriers, report text) or (None, why)."""
    net = job.net
    soft = unitroute.unblocked(soft, blocked)
    sctx = ctx.softened(soft)
    got, how, why = None, "", ""
    best = None
    for straight in ((True, False) if kind == "paired" else (False,)):
        got, how = _lane_job(cat, job, blocked, spans, box, limit, straight=straight, ents=ents,
                             allow=allow, relax=relax, ctx=sctx)
        if got is not None and "LANES MIXED" not in how:
            best = (got, how, straight)
            break
        if got is not None and best is None:
            # 5.0.1 (exp10): a straight run that mixes the lanes is kept only where no turning
            # one keeps them
            best = (got, how, straight)
        why = why or how
    if best is not None:
        got, how, straight = best
    if kind != "paired":
        return got, how
    if got is None:
        return None, f"its two lanes come in paired, and no belt runs on from there: {why}"
    laid = _settle_leaves(cat, _carriers(job, got, net), ents, allow=allow)
    if laid is None:
        return None, "a tapped belt's last tile points into another net's belt"
    for e in laid:
        if e.name not in _BELT_NAMES:
            # (a maker's hand of a pair searched as two ids is its own net's, ``_lane_job``)
            e.attrs["net"] = fkpmod.hand_net(e.attrs.get("net") or net)
    return laid, (f"{how}, both lanes (paired at its port)" if straight else
                  f"{how}; both lanes on one belt from its paired port")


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


def _soft_key(soft):
    """A negotiation search's prices (``unitroute.Soft``, a plain {tile: price} or None) as a
    key: its tiles and, for a ``Soft``, its spans."""
    if not soft:
        return None
    spans = getattr(soft, "spans", None)
    return (tuple(sorted(soft.items())),
            None if spans is None else tuple(tuple(sorted(s.items())) for s in spans))


def _ride_copy(ride):
    """A ``unitroute.Ride`` as its search found it, apart from the one a route landed with
    (``UnitState.land`` writes ``seen`` on the one it lands)."""
    if ride is None:
        return None
    import copy
    out = copy.copy(ride)
    out.seen = {}
    return out


def _serving_only(flat, cat, job, ents, laid):
    """``laid`` less what serves no end (a tail past its last pickup): the rule a rebuild keeps a
    committed route by (``_grow_net``), so the next build keeps this one as it stands. A lane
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
        tail = e.key.rsplit("/", 1)[1]
        m = re.fullmatch(r"([lr]?)([a-z])(\d+)", tail)
        pre, letter = (prefix or m[1], m[2]) if m else (prefix, tail[0])
        top[pre, letter] = top.get((pre, letter), -1) + 1
        out.append(fkpmod.Entity(f"~{owner}/{pre}{letter}{top[pre, letter]}", e.name,
                                 e.x, e.y, e.dir, dict(e.attrs)))
    return out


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
    a growth's judge reads (``_grow_net``): each patched net built the graph of the whole layout (43,755 entities on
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


#: counts of this process, for the notes: nets grown, and nets the lane search could not grow
#: (with why)
GROWN = {"grown": 0, "failed": []}


def _lane_ids(net, member):
    """What a standing belt written ``net=`` holds, for the tree of ``member`` (id 1): (L, R)
    with 1 the member, ``FOREIGN`` another net, ``EMPTY`` nothing; None for a ``net=`` written
    without lanes."""
    from . import lanesearch as ls
    lanes = fkpmod.net_lanes(net)
    if lanes is None:
        return None
    return tuple(1 if member in lanes[side] else ls.FOREIGN if lanes[side] else ls.EMPTY
                 for side in "LR")


def _standing_of(cat, kept, member=None, must_keep=False, net=None):
    """``kept`` (a net's standing carriers) as a ``lanesearch.Standing``, or None where one of
    them is no belt, underground end, splitter or inserter the search knows. ``member`` (the
    finish, W9): one net of a lane pair: the carriers that carry it, with what else their
    lanes hold (``Standing.lanes``: the other net is ``FOREIGN`` on the belts they share), and
    the pair's hands that join none of its ends left standing. ``must_keep``: a seed. ``net``:
    the net of a tree that is one net (no ``member``): its belts a rider shares hold the rider
    ``FOREIGN`` there too (the review of 5.0, empirical[1]), so a new branch keeps off them."""
    from . import lanesearch as ls
    belts, hands, lanes, outside = [], [], {}, []
    for e in kept:
        if not cat.has_entity(e.name):
            return None
        if member is not None and member not in (fkpmod.net_names(e.attrs.get("net")) or ()):
            h = _heading(e)
            if _is_belt(cat, e) and h is not None and e.attrs.get("ug") != "in":
                outside += [((t[0] + _DX[h], t[1] + _DY[h]), h)
                            for t in fkpmod.tiles_of(cat, e)]
            continue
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
        ids = _lane_ids(e.attrs.get("net"), member or net) if (member or net) else None
        if ids is not None and ls.FOREIGN in ids and not _is_stub(e):
            for t in tiles:
                lanes[t] = ids
    mine = {t for t, _h, _k in belts}
    feeds = {}
    for t, h in outside:
        if t in mine:
            feeds.setdefault(t, []).append(h)
    return ls.Standing(belts, hands, lanes, must_keep, partial=member is not None, feeds=feeds)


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


def _fragments(cat, job, loose, taken, runs=None):
    """The finish, W9: the pieces of a holed route that still lead to an end. ``loose``: the
    carriers of a plain net's committed route that are on no path from a driver to a consumer
    now; ``taken``: the tiles of what is kept. A piece is a run of belts that nothing feeds any
    more (one first belt, the tile behind it free: the hole) and that still reaches a consumer
    of the net by its own belts and hands. ``runs``: {goal: {tile: heading}} the belts of the
    net that stand from each goal's own belt on (a unit's port belt), which a piece may feed
    from a side as the search may have laid it (``_end_runs``). A piece stays as it stands,
    and the tile behind its first belt becomes a belt end of the net: the growth then lays what
    the hole takes and no more.
    -> [(carriers, (tile, heading) the new belt end, the job's belt ends it meets, the machine
    keys its hands feed)]."""
    st = _standing_of(cat, loose)
    if st is None or not st.belts:
        return []
    at = {t: (h, kind) for t, h, kind in st.belts}
    if len(at) != len(st.belts):
        return []
    ent_at = {}
    for e in loose:
        for t in fkpmod.tiles_of(cat, e):
            ent_at[t] = e
    succ, mate = {t: [] for t in at}, {}
    for t, (h, kind) in at.items():
        if kind == "splitter":
            m = next((m for m in ((t[0] + _DX[(h + s) % 4], t[1] + _DY[(h + s) % 4])
                                  for s in (1, 3))
                      if at.get(m) == (h, "splitter") and ent_at.get(m) is ent_at.get(t)), None)
            if m is None:
                return []
            mate[t] = m
        if kind == "ug_in":
            for k in range(1, 12):
                f = (t[0] + _DX[h] * k, t[1] + _DY[h] * k)
                if at.get(f, (None, ""))[0] == h and at[f][1] in ("ug_in", "ug_out"):
                    if at[f][1] == "ug_out":
                        succ[t].append(f)
                    break
            continue
        f = (t[0] + _DX[h], t[1] + _DY[h])
        if f in at and at[f][0] != (h + 2) % 4 and not (at[f][1] == "splitter" and at[f][0] != h) \
                and not (at[f][1] != "belt" and at[f][0] != h):
            succ[t].append(f)
    fed = {f for fs in succ.values() for f in fs}
    comp, comps = {}, []
    link = {t: set(fs) for t, fs in succ.items()}
    for t, fs in succ.items():
        for f in fs:
            link[f].add(t)
    for t, m in mate.items():
        link[t].add(m)
    for t in sorted(at):
        if t in comp:
            continue
        todo, got = [t], set()
        while todo:
            u = todo.pop()
            if u in got:
                continue
            got.add(u)
            todo.extend(link[u])
        for u in got:
            comp[u] = len(comps)
        comps.append(got)
    taps = dict(job.taps)
    out = []
    for tiles in comps:
        roots = [t for t in sorted(tiles) if t not in fed and not (t in mate and mate[t] in fed)]
        if len(roots) != 1 or at[roots[0]][1] not in ("belt", "ug_in"):
            continue
        r, h = roots[0], at[roots[0]][0]
        behind = (r[0] - _DX[h], r[1] - _DY[h])
        if behind in taken or behind in ent_at:
            continue
        ents, keys, ok = {id(ent_at[t]): ent_at[t] for t in tiles}, set(), True
        for q, _name, _d, _arm, pick, drop in st.hands:
            q, pick, drop = tuple(q), tuple(pick), tuple(drop)
            if drop in tiles:
                ok = False                     # something still drops onto it: no plain hole
            if pick not in tiles:
                continue
            key = next((k for k, rc in taps.items()
                        if rc[0] <= drop[0] < rc[2] and rc[1] <= drop[1] < rc[3]), None)
            if key is None:
                ok = False                     # a hand into a machine the net has no end in now
                break
            keys.add(key)
            ents[id(ent_at[q])] = ent_at[q]
        if not ok:
            continue
        # a goal the piece meets: its last belt is the goal's (the tile behind the end, heading
        # in), or it feeds the end's own belt run as it stands from a side, as the search may
        # lay it (a unit's port belt joined from the side: redgreen's gear into ins.in2)
        fronts = {(t[0] + _DX[at[t][0]], t[1] + _DY[at[t][0]]): at[t][0] for t in tiles
                  if not succ[t] and at[t][1] in ("belt", "ug_out")}
        goals = [(tuple(t), gh) for t, gh in job.goals
                 if (tuple(t) in tiles and at[tuple(t)][0] == gh and not succ[tuple(t)])
                 or any(f in fronts and fronts[f] != (rh + 2) % 4
                        for f, rh in (runs or {}).get((tuple(t), gh), {}).items())]
        if not goals and not keys:
            continue
        out.append((list(ents.values()), (behind, h), goals, keys))
    return out


def _end_runs(cat, job, members, on_ground):
    """{goal: {tile: heading}}: from each belt goal's own belt (the tile past the goal) on, the
    transport belts of the net that stand on ``on_ground`` ({tile: entity}), followed while
    they carry one of ``members``."""
    out = {}
    for t, gh in job.goals:
        t = tuple(t)
        run, cur = {}, (t[0] + _DX[gh], t[1] + _DY[gh])
        while cur not in run and len(run) < 64:
            e = on_ground.get(cur)
            if e is None or not cat.has_entity(e.name) or cat.kind(e.name) != "transport-belt" \
                    or not set(members) & set(fkpmod.net_names(e.attrs.get("net")) or ()):
                break
            h = _heading(e)
            if h is None:
                break
            run[cur] = h
            cur = (cur[0] + _DX[h], cur[1] + _DY[h])
        out[(t, gh)] = run
    return out


def _grow_net(flat, cat, table, job, old, ents, frames, js, box, limit, terrain=(), avoid=(),
              near=None, seed=False, *, ctx):
    """5.0 step 3 (PLAN-ROUTER, "what stands is a host"): one net's committed route ``old`` on
    the layout ``ents``, whose ends all still stand where they stood, grown by the router
    itself. What still serves is kept, what serves no end is taken up (the judge's test), and
    what is kept is the net's own tree in its lane job (``_lane_job`` with ``standing``): a new
    consumer branches off it and a new driver joins it by the search's own moves (a leaf
    extended, a splitter cut into a straight belt, a hand off a belt; a side-load, a belt's
    back, a hand onto a belt), on the router's ground, and ``fkcore.connect`` judges the
    result. -> (carriers, report text, None), or (None, why, held): ``held`` is what stands of
    the route when only a new end could not be joined (it stays as it is, the net fails), None
    when what stands is no route to keep.

    The finish, W9: every kind of lane job grows this way, and nothing else patches a route.
    A wide net and a pin are one id's tree, seeded like a plain net's; a pair that comes in
    paired is one net on both lanes; a lane pair is grown a net at a time, each over the
    carriers that carry it, the other net a passenger on the belts they share
    (``Standing.lanes``), so a new end joins its own net's lane and a new consumer of both
    branches off where both are aboard. A piece of a holed route that still leads to an end
    stays and is joined again (``_fragments``): a one-belt hole is mended by one belt. A
    many-to-many net is not grown (it is laid again whole).

    ``seed``: ``old`` is a seed (``fk seed``, ``_route_seeded``), a ``Standing`` with
    ``must_keep``: every carrier of it stays as the player put it, whatever it serves yet, and
    the net is grown from it and into it; a growth that would turn or replace one is none."""
    from . import lanejob
    from . import lanesearch as ls
    net = job.net
    members = fkpmod.net_names(net) or [net]
    if not job.drivers() or not job.consumers():
        return None, "no driver or no consumer of it is placed", None
    kind = lanejob.kind(job)
    mine = {e.key for e in old}

    def sub(g):
        """The judge's table: the net's members, and every net that shares a carrier with one
        (a rider on its free lane, a lane pair's other net), as the whole build's judge has
        them (the review of 5.0, empirical[1]: with the members alone a hand of the net that
        picks off a belt a rider shares was a SPILL, and a net whose rider stood was laid
        again whole on that word)."""
        names = set(members)
        for n in g.nodes.values():
            if n.carrier and names.intersection(n.nets):
                names.update(n.nets)
        return {m: table[m] for m in names if m in table} | \
            {m: table.get(m, ((), ())) for m in members}
    ground = None

    def the_ground():
        nonlocal ground
        if ground is None:
            ground = list(ents() if callable(ents) else ents)
        return ground

    def graph(route):
        if near is not None:
            return near.graph(route, ents)
        return connectmod.graph(the_ground() + list(route), cat, _ports(flat))

    def of(m):
        return f" of {m}" if len(members) > 1 else ""
    g = graph(old)
    serve, trunked = set(mine) if seed else set(), False
    for m in ([] if seed else members):
        ends = _ends_of(flat, table, job, g, routed=False, net=m)
        s = _serving(g, m, *ends, mine)
        if not s:
            s = _trunk(g, m, ends, mine, {e.key: e.name for e in old})
            trunked = trunked or bool(s)
        serve |= s
    rep = connectmod.connect(g, cat, sub(g))
    leak = next((lk for lk in rep.leaks if lk.src in serve or lk.dst in serve), None)
    if leak is not None:
        return None, f"what stands of its route would SPILL: {leak.text}", None
    kept = [e for e in old if e.key in serve]
    kept += [e for e in old if _is_stub(e) and e.key not in serve and kept]   # a lane pin's join
    fed = set()
    if len(kept) != len(old):
        if kind == "plain":
            # what a driver still feeds though it reaches no consumer now (the belts up to a
            # hole): kept with the pieces past the hole (``_fragments``), below
            fwd, _bwd = _flows(g, net, *_ends_of(flat, table, job, g, routed=False))
            fed = set().union(*fwd.values()) if fwd else set()
        g = graph(kept)
    served = set()
    for m in ([] if seed else members):
        drivers, consumers = _ends_of(flat, table, job, g, net=m)
        fwd, _bwd = _flows(g, m, drivers, consumers)
        cons, keys = set(consumers), {e.key for e in kept}
        sd = [d for d in drivers if fwd[d] & cons] or [d for d in drivers if fwd[d] & keys]
        sc = [c for c in consumers if any(c in fwd[d] for d in drivers)]
        if not sd:
            return (None, f"nothing of its committed route joins a driver{of(m)} to a consumer "
                          "now", None)
        apart = [(d, c) for d in sd for c in sc if c not in fwd[d]]
        if apart:
            return None, f"its committed route leaves {apart[0][0]} -> {apart[0][1]} apart", None
        served |= set(sc)
    the_ground()
    joints = _net_joints(flat, table, members)
    used = set(mine)
    on_ground = None

    def held():
        """{tile: what stands on it} of the ground (everything but this net's own route)."""
        nonlocal on_ground
        if on_ground is None:
            on_ground = {t: e for e in ground for t in fkpmod.tiles_of(cat, e)}
        return on_ground

    def regoal(sjob, goals):
        """``sjob`` with its belt ends entered at ``goals`` (one per goal of it, in order): the
        job's own, and those of its parts (a pair's ends are read off its parts, a pair's ends
        of one net alone by the end: ``NetJob.alone``)."""
        to = {(tuple(a[0]), a[1]): (tuple(b[0]), b[1]) for a, b in zip(sjob.goals, goals)}

        def moved(j):
            return _replace(j, goals=[to.get((tuple(g[0]), g[1]), g) for g in j.goals],
                            alone={to.get(k, k): v for k, v in (j.alone or {}).items()})
        return _replace(moved(sjob), parts=tuple(moved(p) for p in sjob.parts))

    def search(sjob, st, extra=(), member=None, sides=True, lift=()):
        """One lane job over ``st`` on the ground and ``extra`` (carriers of the net that are
        no part of ``st``). -> (plan, report words, tree, notes, the job searched), or (None,
        why, ...)."""
        # 4.0.33 (wren's trunk taps, the swarm, 11-25): a belt end whose own tile behind holds
        # the standing route (the end is the corner belt beside the trunk) is entered from a
        # side: the end is then the tile beside its belt, flowing into it; the one a
        # splitter's half stands on already where an earlier build cut one in
        occupied = {t: (h, k) for t, h, k in st.belts}
        options = []
        for t, h in sjob.goals:
            got = occupied.get(tuple(t))
            other = held().get(tuple(t)) if got is None else None
            if other is not None:
                # the review of 5.0 (builder-growth[0]): the tile behind the end holds another
                # net's carrier. It is not this net's to lay on: the end is entered from a side
                # that is clear (a turn into its belt, as 4.3.0's patcher did), or one the net's
                # own belt enters it by already (a lane pair's second net, where the first went
                # in), or the tile stays blocked and the search says the end cannot be reached
                ss = _end_sides((t, h))
                there = [sd for sd in ss if occupied.get(sd[0], (None,))[0] == sd[1]]
                options.append(there[:1] or [sd for sd in ss if sd[0] not in occupied
                                             and sd[0] not in held()] or [(t, h)])
                continue
            if got is None or got[0] == h or not sides:
                options.append([(t, h)])
                continue
            ss = _end_sides((t, h))
            there = [sd for sd in ss if occupied.get(sd[0]) == (sd[1], "splitter")]
            options.append(there[:1] or [sd for sd in ss if sd[0] not in occupied] or [(t, h)])
        how = None
        nb = _near_box(sjob, box)
        for b in ([nb, box] if nb is not None and nb != box else [box]):
            lifted = {id(e) for e in lift}
            gents, gframes = _clipped([e for e in ground if id(e) not in lifted] + list(extra),
                                      frames, b)
            gterrain = _clipped((), terrain, b)[1] if terrain else terrain
            blocked = (_ground(cat, gents, gframes, js, net, gterrain, b)
                       | (set(avoid) - set(job.ends())))
            spans = _ug_spans(cat, gents)
            for straight in ((True, False) if job.straight else (False,)):
                best = None                # of the ends' sides, the cheapest tree
                for goals in itertools.islice(itertools.product(*options), 8):
                    j = sjob if list(goals) == list(sjob.goals) else regoal(sjob, goals)
                    free = {tuple(t) for t, _h in goals}
                    got, why = _lane_job(cat, j, (blocked - free) | (free & set(held())),
                                         spans, b, limit, straight=straight, standing=st,
                                         ents=gents, member=member, ctx=ctx)
                    how = how or why
                    if got is None and "no tree to go on from" in why:
                        return None, f"the lane search does not grow it ({why})", None, None, j
                    if got is not None and (best is None or j.grown.cost() < best[0]):
                        best = (j.grown.cost(), got, why, j, j.grown, list(j.notes))
                if best is not None:
                    return best[1], best[2], best[4], best[5], best[3]
        return None, f"the lane search does not join the new end to what stands ({how})", \
            None, None, sjob

    def place(plan, stands, tag, prefix_of, beside=()):
        """``plan`` against ``stands``: a carrier in its place is kept under its key (a leaf
        the new branch turns keeps its key and turns), the rest is new; a standing carrier the
        plan has not is the belt a splitter was cut into, or a tail. -> (kept, new, how many
        turned, the standing carriers the plan has not), or a str: why not."""
        stood = {(cat.kind(e.name), float(e.x), float(e.y)): e for e in stands}
        out, fresh, turned = [], [], 0
        for p in plan:
            ent = not isinstance(p, dict)
            name, x, y = (p.name, p.x, p.y) if ent else (p["name"], p["x"], p["y"])
            d = p.dir if ent else int(p["direction"])
            e = stood.pop((cat.kind(name), float(x), float(y)), None)
            if e is None:
                fresh.append(p)
                continue
            wants = p.attrs.get("net") if ent else None       # a wide net's belt, by its lanes
            attrs = dict(e.attrs, net=wants) if wants and wants != e.attrs.get("net") \
                and cat.kind(e.name) != "inserter" else e.attrs
            if cat.kind(e.name) == "inserter" or e.dir == d:
                out.append(e if attrs is e.attrs else
                           fkpmod.Entity(e.key, e.name, e.x, e.y, e.dir, dict(attrs)))
            else:
                out.append(fkpmod.Entity(e.key, e.name, e.x, e.y, d, dict(attrs)))
                turned += 1
        if fresh and isinstance(fresh[0], dict):
            laid = _carriers(job, fresh, net)
            for e in laid:
                e.attrs["net"] = tag(e)
        else:
            laid = list(fresh)
        laid = _settle_leaves(cat, laid, ground + out + list(beside), allow=joints)
        if laid is None:
            return "a new tapped belt's last tile points into another net's belt"
        by = {}
        for e in laid:
            by.setdefault(prefix_of(e), []).append(e)
        laid = []
        for prefix in sorted(by):
            got = _fresh_keys(by[prefix], net, used, prefix)
            used.update(e.key for e in got)
            laid += got
        return out, laid, turned, list(stood.values())

    def plain_tag(e):
        lanes = cat.has_entity(e.name) and cat.kind(e.name) in fkpmod.LANE_TYPES
        return net if lanes else fkpmod.hand_net(net)

    words, notes, turned, tail, how = [], [], 0, 0, ""
    stay = len(kept)
    # the review of 5.0 (empirical[1]): the nets that ride a plain net's belts. Where the net
    # cannot grow without carrying one to its new end (no branch point free of it, a hand off
    # its belt into a machine that takes its items), it is laid again whole, the rider judged
    # again after it (``_standing``), not held open
    riders = sorted({n for e in kept for n in fkpmod.net_names(e.attrs.get("net"))
                     if n not in members}) if kind != "pair" else []
    ridden = None if riders else kept
    if kind == "pair":
        # a net at a time, the second over what the first laid
        route = list(kept)
        for i, m in enumerate(members[:2]):
            st = _standing_of(cat, route, member=m, must_keep=seed)
            if st is None:
                return None, "a carrier of its route is none the lane search knows", kept
            inside = [e for e in route if m in (fkpmod.net_names(e.attrs.get("net")) or ())]
            others = [e for e in route if m not in (fkpmod.net_names(e.attrs.get("net")) or ())]
            sjob = lanejob.member_job(job, i)
            plan, how, tree, more, _j = search(job, st, others, member=i, sides=False)
            if plan is None:
                return None, how, kept
            both = {(s[0], s[1]) for s in tree.own() if ls.FOREIGN in tree.lanes.get(s, ())}
            for s, mv in tree.succ.items():          # a splitter is its feed's move
                if mv[0] == "split" and (s[0], s[1]) in both:
                    both |= set(steinermod.split_tiles(s, mv[1]))
            tapping = {tuple(t[0]) for t in tree.taps}

            def tiles(e):
                return fkpmod.tiles_of(cat, e)

            def tag(e, m=m, both=both, tapping=tapping):
                if cat.has_entity(e.name) and cat.kind(e.name) in fkpmod.LANE_TYPES:
                    return net if tiles(e) & both else m
                return fkpmod.hand_net(net) if tiles(e) & tapping else m

            def prefix_of(e, m=m, i=i):
                return "" if set(fkpmod.net_names(e.attrs.get("net"))) != {m} else "lr"[i]
            got = place(plan, inside, tag, prefix_of, others)
            if isinstance(got, str):
                return None, got, kept
            out, laid, t, gone = got
            turned += t
            under = {x for e in laid if e.name == "splitter" for x in tiles(e)}
            tail += sum(not tiles(e) <= under for e in gone)
            was = route
            route = out + others + laid
            side = ("left", "right")[i]
            words += _grow_words(flat, cat, sjob, tree, was, route, laid, lane=side)
            notes += more
        out = [e for e in route if e.key in mine]
        laid = [e for e in route if e.key not in mine]
    else:
        on_ground = held()
        runs = _end_runs(cat, job, members, on_ground)
        frags = _fragments(cat, job, [e for e in old if e not in kept],
                           {t for e in kept for t in fkpmod.tiles_of(cat, e)}, runs) \
            if kind == "plain" else []
        if seed and kind == "plain" and not frags:
            # SPEC S5: a seed with a hole in it (a held route the designer cut): what the
            # drivers feed is the tree, and each piece past the hole that leads to an end is
            # joined again, as a holed route of the router's own is (every piece of the seed
            # stays where it is; where some piece is no such fragment, as before)
            fwd0, _bwd0 = _flows(g, net, *_ends_of(flat, table, job, g, routed=False))
            fed0 = set().union(*fwd0.values()) if fwd0 else set()
            near_ = [e for e in old if e.key in fed0]
            rest = [e for e in old if e.key not in fed0]
            if near_ and rest:
                fr = _fragments(cat, job, rest,
                                {t for e in near_ for t in fkpmod.tiles_of(cat, e)}, runs)
                if {id(e) for f in fr for e in f[0]} == {id(e) for e in rest}:
                    kept, frags = near_, fr
                    stay = len(kept)
        off = terrain if isinstance(terrain, (set, frozenset)) else set(terrain or ())
        frags = [f for f in frags if f[1][0] not in on_ground and f[1][0] not in frames
                 and f[1][0] not in off and not (f[3] and f[3] <= served)]
        plan = None
        for pieces in ([frags, []] if frags else [[]]):
            sjob, extra, upto, bridge, through = job, [], [], [], set()
            if pieces:
                # the belts a driver still feeds up to the hole stand too: the tree's leaf
                # there is where the mend starts (a tail no leg uses is taken up after)
                past = {id(e) for f in pieces for e in f[0]}
                have = {id(e) for e in kept}
                upto = [e for e in old if id(e) not in have and id(e) not in past
                        and e.key in fed and _is_belt(cat, e)]
            # the belts a driver feeds through an end's own belt run (the route went on past a
            # unit's port belt it joined, as the search laid it: ``_end_runs``) join the tree
            # by that run: it stands in the tree for the search and is no carrier of the net.
            # So for a route with no hole (redgreen's gear net runs along the red row's feed
            # belt and on to two more rows: without the run the belts past it were no part of
            # the tree, and a new driver had the two rows laid a second branch each)
            fronts = {t for e in upto + (kept if kind == "plain" else [])
                      if _is_belt(cat, e) for t in fkpmod.tiles_of(cat, e)}
            # (the end that run is of is met where the tree stands: the search leaves it)
            for gl, run in runs.items():
                (x, y), h = list(run.items())[-1] if run else ((None, None), 0)
                if run and (x + _DX[h], y + _DY[h]) in fronts:
                    bridge += [on_ground[t] for t in run]
                    through.add(gl)
            st = _standing_of(cat, kept + upto + bridge, must_keep=seed, net=net)
            if st is None:
                return None, "a carrier of its route is none the lane search knows", kept
            st.behind = {gl: frozenset(run) for gl, run in runs.items()
                         if run and gl not in through}
            st.lent = frozenset(t for e in bridge for t in fkpmod.tiles_of(cat, e))
            if pieces or through:
                met = {gl for f in pieces for gl in f[2]} | through
                fed_taps = set().union(*(f[3] for f in pieces)) if pieces else set()
                sjob = _replace(job, goals=[gl for gl in job.goals
                                            if (tuple(gl[0]), gl[1]) not in met]
                                + [f[1] for f in pieces],
                                taps=[t for t in job.taps if t[0] not in fed_taps])
                extra = [e for f in pieces for e in f[0]]
            wjob = sjob
            plan, how, tree, more, sjob = search(sjob, st, extra, lift=bridge)
            if plan is not None:
                break
        if plan is None:
            # a route that rides another net's belt (no tree of its own to go on from) is laid
            # again whole too
            if "no tree to go on from" in how:
                return None, how, None
            if riders:
                return None, (f"{how}; a new branch off it would carry "
                              f"{', '.join(riders)}, which ride"
                              f"{'s' if len(riders) == 1 else ''} it"), None
            return None, how, kept
        got = place(plan, kept + upto + bridge, plain_tag, lambda e: "")
        if isinstance(got, str):
            return None, got, kept
        out, laid, turned, gone = got
        lent = {e.key for e in bridge}
        out = [e for e in out if e.key not in lent]
        gone = [e for e in gone if e.key not in lent]
        out += extra
        stay += len(extra) + len(upto)
        # a kept carrier the plan has not: the belt a splitter was cut into, or a tail past
        # the last tile anything uses now (a trunk whose ends moved: ``_no_tails``); the judge
        # below says whether every end is still joined without it
        under = {t for e in laid if e.name == "splitter" for t in fkpmod.tiles_of(cat, e)}
        tail = sum(not fkpmod.tiles_of(cat, e) <= under for e in gone)
        words = _grow_words(flat, cat, wjob, tree, kept + upto + extra, out + laid, laid)
        if extra:
            words.append(f"{len(pieces)} piece{'s' if len(pieces) != 1 else ''} of the route past "
                         f"a hole joined again ({len(extra)} carriers)")
        notes = more
    seen = {t for e in out for t in fkpmod.tiles_of(cat, e)}
    for e in laid:
        ts = fkpmod.tiles_of(cat, e)
        if ts & seen:
            return None, f"the growth lays two pieces on one tile ({e.name} at {e.x},{e.y})", kept
        seen |= ts
    route = out + laid
    if seed and (turned or {e.key for e in out} != mine):
        return None, "the lane search would turn or replace a carrier of the seed", kept
    g2 = graph(route)
    rep = connectmod.connect(g2, cat, sub(g2))
    rkeys = {e.key for e in route}
    leak = next((lk for lk in rep.leaks if lk.src in rkeys or lk.dst in rkeys), None)
    if leak is not None:
        return None, f"the growth would SPILL: {leak.text}", ridden
    serving = set()
    for m in members:
        r = rep.nets.get(m)
        drivers, consumers = _ends_of(flat, table, job, g2, net=m)
        apart = [(d, c) for d, c in (r.unreached if r else ()) if d in drivers and c in consumers]
        if apart:
            return None, f"the growth leaves {apart[0][0]} -> {apart[0][1]} apart", kept
        alone = [k for k in (r.unpaired if r else ()) if k in rkeys]
        if alone:
            return None, f"the game would pair no exit with {', '.join(alone[:4])}", kept
        if trunked or seed:
            serving |= _serving(g2, m, drivers, consumers, rkeys)
    # the review of 5.0 (dispatch-store[1]): a seed steers the route, so the route passes
    # through it. A growth that joins the ends past it (the seed a stub nothing feeds) is none
    # for a net on one belt, which is laid through the seed piece by piece (``_route_seeded``);
    # a net of another kind has no such way, and its line says the seed is fed by nothing (a
    # lane pair's trunk seeded at its first belt: the drivers side-load onto the next). A
    # seed's first belts may stand upstream of where the drivers join it (seeded from its
    # third belt): that is a route through it
    unfed = seed and not any(e.key in serving for e in old if _is_belt(cat, e))
    if unfed and not (job.parts or job.wide or job.pin):
        return None, "the lane search would join the ends past the seed, on no driver's way", \
            kept
    if trunked:         # the trunk's tail past the new branches went to where the ends stood
        tail += sum(e.key not in serving and not _is_stub(e) for e in out)
        out = [e for e in out if e.key in serving or _is_stub(e)]
        route = out + laid
    # what the lane job said of the ends it left short of hands, and of the tiles it took
    # (step 2.3, "lay what fits and say so": a growth says it as a net routed whole does)
    words += notes
    gone = len(old) - stay + tail
    if gone:
        words.append(f"{gone} carrier{'s' if gone != 1 else ''} taken up (no end of the net "
                     f"needs {'them' if gone != 1 else 'it'} now)")
    if unfed:
        words.append("the seed is on no driver's way: they join the route past it")
    if seed:
        return route, (f"through your seed, {len(old)} carriers; {len(laid)} carriers by the "
                       f"lane search over it" + "".join(f"; {w}" for w in words)), None
    text = (f"{job.drivers()} -> {job.consumers()}, " + ("; ".join(words) or "nothing new")
            + f"; {len(out) - turned} of {len(old)} carriers kept"
            + (f", {turned} turned" if turned else ""))
    return route, text, None


def _grow_words(flat, cat, job, tree, kept, route, laid, lane=None):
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
    nets_of = {e.key: e.attrs.get("net") for e in route}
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
                words.append(f"{goal_role(i)}: a splitter in place of "
                             f"{was.get((c[0], c[1])) or now.get((c[0], c[1]), '?')}"
                             f", {laid_words(d, 1, n)}")
            elif how[0] == "leaf":
                s = how[1]
                words.append(f"{goal_role(i)}: {was.get((s[0], s[1])) or now.get((s[0], s[1]), '?')} "
                             f"extended, {laid_words(d, 0, n)}")
            elif how[0] == "out":
                o = steinermod.split_tiles(how[1], tree.succ[how[1]][1])[how[2]]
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
                if lane and way[0] == "s" and "|" in (nets_of.get(onto) or ""):
                    way += f" the {lane} lane of"    # one net of a lane pair onto the pair's belt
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
    end stands as it is; any other is grown (``_grow_net``), or routed again when it can't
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
        # 3.1.5: a lane pin's stub (``_is_stub``) serves no end by design, and the growth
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
    patched, again, held, laid = {}, {}, {}, {}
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
            # 5.0 step 3: the net grows by its own lane job over what stands (the finish, W9:
            # every kind of lane job; nothing else patches a route)
            got, how, hold = _grow_net(flat, cat, table, js[net], old, ground, fnet, js, bnet,
                                       limit, terrain, avoid, near, ctx=ctx)
            if got is not None:
                GROWN["grown"] += 1
            else:
                GROWN["failed"].append((net, how))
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
        laid[net] = got
    # review, rides after a re-lay (never-mix[2], empirical[0]): a net judged whole above may
    # have been whole on carriers of a net laid again since (a rider on its host's belt and
    # hand). Each that stands or was patched is judged again on the ground as it is now; one
    # left apart is laid again too, with the nets it lost named
    gone = {n: patch[n] for n in again}
    while gone:
        g = connectmod.graph(new, cat, _ports(flat))
        rep = connectmod.connect(g, cat, table)
        lost = {}
        for net in [*standing, *patched]:
            if js[net].fluid or js[net].skip:
                continue
            apart = []
            for m in fkpmod.net_names(net):
                drivers, consumers = _ends_of(flat, table, js[net], g, net=m)
                r = rep.nets.get(m)
                apart += [(d, c) for d, c in (r.unreached if r else ())
                          if d in drivers and c in consumers]
            if apart:
                hosts = sorted(h for h, ents in gone.items()
                               if any(set(fkpmod.net_names(net)) & set(fkpmod.net_names(
                                   e.attrs.get("net"))) for e in ents)) or sorted(gone)
                lost[net] = (f"its committed route does not join {apart[0][0]} -> {apart[0][1]} "
                             f"once {', '.join(hosts)} {'is' if len(hosts) == 1 else 'are'} laid "
                             f"again (it rode {hosts[0] + chr(39) + 's' if len(hosts) == 1 else 'their'}"
                             f" carriers)")
        gone = {}
        for net, why in sorted(lost.items()):
            ents = laid.pop(net, None) or patch[net]
            for e in ents:
                new.entities.pop(e.key, None)
            if net in standing:
                standing.remove(net)
            patched.pop(net, None)
            again[net] = why
            gone[net] = ents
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
_NET_PART_NAMES = ("name", "items", "starts", "goals", "taps", "sources", "reserved",
                   "skip", "fluid", "straight", "wide", "pin", "parts", "seed")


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
                      j.skip, j.fluid, j.straight, j.wide, j.pin,
                      len(j.parts),
                      # 3.1: a seed (fk seed) is an input of the net: it is in the key
                      sorted((key_of(e.key), e.name) + tf.point(e.x, e.y) + (tf.d16(e.dir)
                                                                              if e.dir is not None
                                                                              else -1,)
                             for e in (seeds or {}).get(n, ())))))
    # 3.9.5: how many inserters each machine-to-machine link is laid with is an input of the
    # routes. Only a link of more than one is named; one whose links grow (or shrink) is laid
    # again
    sizing, options = [], []
    for n in sorted(mine, key=lambda m: rel[m]):
        j = js[n]
        links = sorted((key_of(s), key_of(t), _link_k(n, s, t, ctx=ctx)) for s, _r in j.sources
                       for t, _r2 in j.taps if _link_k(n, s, t, ctx=ctx) > 1)
        if links:
            sizing.append((rel[n], links))
        # 5.0 step 2.3: the lane search lays a machine end's hands from its option list, which
        # comes of its flow (20/s and 30/s lay 8 and 11 hands). Only an end of more than one
        # hand is named. (The finish, W16: the old engines' count per machine, capped at six,
        # is no part of the key any more.)
        ends = sorted((key_of(k),) + part for side, row in (("in", j.taps), ("out", j.sources))
                      for k, r in row
                      for part in [_options_part(cat, n, k, side, r, ctx=ctx)] if part is not None)
        if ends:
            options.append((rel[n], ends))
    if sizing:
        parts.append(("sizing", sizing))
    if options:
        parts.append(("hand options", options))
    # the finish's target 2: a through belt kept apart from its cell's drops is laid by what
    # comes in by it (``lanejob.thru_of``); named only where it is, so every other unit keys
    # as before
    from . import lanejob
    through = [(rel[n], round(t, 6)) for n in sorted(mine, key=lambda m: rel[m])
               for t in [lanejob.thru_of(cat, js[n], ctx)] if t]
    if through:
        parts.append(("through", through))
    # 5.0 step 2.3: the options stage's settings are an input of every hand laid; the defaults
    # are not named, so a unit routed under them keys as before. Step 7: they are the ladders
    # that reach the unit (``RouteCtx.key_part``)
    ladders = ctx.key_part(u)
    if ladders:
        parts.append(("ladders", ladders))
    # review (store and keys): the climb's judge reads the rate model's asks of the unit's
    # machines (``flowcut.judge_unit``), which the parts above leave out where an end takes
    # one hand: two units asked differently are laid differently
    asks = _asks_part(u, ctx=ctx, cat=cat)
    if asks:
        parts.append(("asks", asks))
    # the review of 5.0, empirical[6]: what the unit's machines take above their asks orders
    # the taps on a net (``lanesearch._first_ends``), and is read from the whole design
    pre = u + "/"
    more = tuple(sorted((k[len(pre):], _renamed(n, u, "") or n,
                         "inf" if v == INF_RATE else round(v, 3))
                        for (n, k), v in (getattr(ctx, "over", None) or {}).items()
                        if k.startswith(pre)))
    if more:
        parts.append(("takes more", more))
    return parts


def _asks_part(u, *, ctx, cat=None):
    """What the compile key says of the rate model's asks (``RouteCtx.model``) of unit ``u``:
    the utilisation of each machine in it (what the climb's judge asks of a machine is its
    need or make at it, ``flowcut.design_asks``) and the share of each sink in it, to 3 places.
    What the model sends through the unit's ports is left out: it is decided outside the unit,
    and twins fed unevenly by one outer net stay twins. () with no model."""
    model = ctx.model
    if model is None:
        return ()
    pre = u + "/"
    util = tuple(sorted((k[len(pre):], round(v, 3)) for k, v in model.util.items()
                        if k.startswith(pre)))
    sinks = tuple(sorted((k[len(pre):], _renamed(n, u, "") or n, i, round(v, 3))
                         for (k, n, i), v in (model.sink_share or {}).items()
                         if k.startswith(pre)))
    # the ask table's figure through each of the unit's own ports, in lanes of the slowest
    # belt (a stack's cells pass one belt through each other: the cell at the foot is asked
    # every cell's flow on it and the one at the head its own, and the cell whose lane is
    # asked more than it carries is climbed where its twin at the head is not). Counted in
    # lanes, so twins fed unevenly by one outer net stay twins while one lane carries each
    flows = getattr(model, "_port_flows", None)
    through = ()
    if flows is not None and getattr(model, "_rows", None) is not None:
        cap = getattr(ctx, "lane_cap", None) or 7.5
        through = tuple(sorted(
            (k[len(pre):], i, math.ceil(v / cap - 1e-9))
            for (k, i), v in flows[1].items()
            if k.startswith(pre) and "/" not in k[len(pre):] and v and v < INF_RATE
            and v > cap * (1 + 1e-9) and not (cat is not None and cat.is_fluid(i))))
    if through:
        return (util, sinks, through)
    return (util, sinks) if util or sinks else ()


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


def _fits(cat, got, ground, frame, blocked, terrain):
    """True when the moved routes ``got`` ({net: carriers}) stand in ``frame`` on free tiles: no
    entity of ``ground`` there, no terrain, no blocked frame."""
    x0, y0, x1, y1, _tiles = frame
    occ = set()
    for e in _near(ground, x0 - 3, y0 - 3, x1 + 3, y1 + 3):
        if x0 - 3 <= e.x < x1 + 3 and y0 - 3 <= e.y < y1 + 3:
            occ |= fkpmod.tiles_of(cat, e)
    for ents in got.values():
        for e in ents:
            for t in fkpmod.tiles_of(cat, e):
                if not (x0 <= t[0] < x1 and y0 <= t[1] < y1) or t in occ or t in terrain \
                        or t in blocked:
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


def _store_save(store, ckey, module, u, frame, routes, rot=0, inputs=None, climb=None):
    """Write sealed unit ``u``'s routes ({net: carriers}) to the compile store
    (``compiled.Store``), relative to its frame (unturned), under ``module`` and its key, with
    ``climb`` ({"shorts": ``_shorts_moved``'s rows, "how": {net: ``_ladder_tail``}}). -> 1 when written, 0 when the key was there already or the store
    can't be written."""
    nets = _unit_rel(routes, u, frame, rot)
    if nets is None:
        return 0
    return store.save(module, ckey, u, nets, inputs, climb)


def _moved_name(name, src, dst):
    """A name of unit ``src``'s (a net, a lane pair, a carrier's key ``~net/b3``) as the same
    of unit ``dst`` (either may be ``_REL``, the store's name for the unit it is read into).
    Any other text is left as it is."""
    if not isinstance(name, str):
        return name

    def one(part):
        tilde = "~" if part.startswith("~") else ""
        bare = part[len(tilde):]
        if not bare.startswith(src + "/"):
            return part
        return tilde + dst + "/" + bare[len(src) + 1:]
    return re.sub(r"[^|+]+", lambda m: one(m.group(0)), name)


#: the unit a compile store entry's climb names its nets and carriers under (``_shorts_moved``)
_REL = "@"


def _moved_row(row, src, dst):
    """A short row (``flowcut.Short.row``) of unit ``src``'s as unit ``dst``'s: every name in
    it moved (``_moved_name``); a position stays as the unit it came from laid it."""
    if isinstance(row, dict):
        return {k: _moved_row(v, src, dst) for k, v in row.items()}
    if isinstance(row, (list, tuple)):
        return [_moved_row(v, src, dst) for v in row]
    return _moved_name(row, src, dst)


#: the fields of a ``flowcut.Short`` a unit's climb leaves that the compile store keeps
_SHORT_KEPT = ("net", "item", "asked", "got", "reason", "by", "rung", "would", "follows",
               "via", "port", "row", "why")


def _shorts_moved(shorts, src, dst):
    """Unit ``src``'s short rows (``flowcut.Short``, or the store's dicts of them) as unit
    ``dst``'s (``_REL`` for either: the store's dicts): what a twin or a store entry takes over
    with the routes. The element that binds (``CutEl``) is the source's own and is not
    moved."""
    from . import flowcut as flowcutmod
    out = []
    for s in shorts:
        d = s if isinstance(s, dict) else {k: getattr(s, k) for k in _SHORT_KEPT}
        d = {k: d.get(k) for k in _SHORT_KEPT}
        for k in ("net", "via", "port"):
            d[k] = _moved_name(d[k], src, dst)
        d["row"] = _moved_row(d["row"], src, dst) if d["row"] is not None else None
        d["follows"] = bool(d["follows"])
        out.append(d if dst == _REL else flowcutmod.Short(**d, unit=dst))
    return out


def _ladder_tail(how):
    """The ladder's words on a net's line (``how``): from "; ladder " on, or ""."""
    at = str(how or "").find("; ladder ")
    return str(how)[at:] if at >= 0 else ""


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
                 blocked=(), hand=None, patch=None, ug=None, group_budget=None,
                 first=(), skip=(), memo=None, again=(), on_net=None,
                 on_reach=None, seeds=None, retry="changed", pipe=None, store=None,
                 keep=(), stale=None, regions=(), pinned_hand=None, hand_size=None,
                 costs=None, standing=None, manual=(), ladders=None, asks=None,
                 only=None) -> Routed:
    """``_route_layout`` with direct insertion by ``hand`` (a short inserter) instead of the
    fast one; long-handed ones still go where only they reach. ``pinned_hand`` (3.9.5): the
    design pinned ``hand`` (``route --hand inserter``, which the ``hands`` step never raises), so
    each link's inserters are counted in it; False when ``hand`` is only the lowest rung of
    ``--hand any`` (``hands`` raises it), so they are counted in the best rung; None (a caller
    that doesn't say): pinned when ``hand`` is given and is not the fast inserter. ``hand_size``
    (3.9.6): the force's (hand, bulk hand) the links are counted at; default (1, 1). ``ug``: the fastest belt tier a
    ribbon's tunnels may have (yellow, red, blue, turbo; default yellow): a ribbon reaches as far
    as it, and lays each tunnel with the slowest tier that reaches it (2.1 ribbon tunnels).
    (The finish, W14: ``m2m`` is gone. A net whose flow is above what its belt carries is
    widened by the ladder's width rung where the designer turns it on, ``ladders``, and gets a
    ``MAXFLOW`` line; ``fkcore.m2m``.)

    3.0, the build script's routing policy: ``group_budget`` (FLUID_BUDGET: the seconds a
    failed fluid net's passes in other orders get; the finish, W10: the belts have no group
    try any more, a unit's belt nets negotiate, ``fkcore.unitroute``), ``first``: net names or patterns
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

    ``asks`` (SPEC A3): the factory's ask table (``steps.asks``' result) the nets are sized to;
    None: made here from ``flat`` (the same function, so the same table). ``only`` (SPEC B9):
    None, every net with no carriers in ``lay`` is routed; ``("net", names or patterns)`` or
    ``("unit", path)`` ("" the nets outside every sealed module): only those are, and every
    other net with no carriers is left as it is (``Routed.left``, a ``left`` line, no
    failure). ``route_unit`` and ``route_net`` are this call with ``only`` set.

    The settings of the call are one ``ladder.RouteCtx`` (``route_ctx``), made here and handed
    down to every search; no module global is set, so nothing is put back on return."""
    over = parse_costs(costs)
    if ladders is None:
        # W15: the ladders the source writes (a net's width, lane and accept words, the
        # `ladder` lines); a caller with a build script or net files resolves its own
        # (``rungs.resolve``, as ``flow`` does)
        from . import rungs as rungsmod
        ladders = rungsmod.resolve(flat)
    policy = dict(group_budget=group_budget, first=tuple(first or ()),
                  skip=tuple(skip or ()), memo=memo or {}, fresh=tuple(again or ()),
                  on_net=on_net, on_reach=on_reach, seeds=dict(seeds or {}), retry=retry,
                  keep=frozenset(keep or ()), stale=dict(stale or {}),
                  regions=tuple(regions or ()), manual=tuple(manual or ()), asks=asks,
                  only=only)
    ctx = route_ctx(cat, hand=hand, pinned_hand=pinned_hand, hand_size=hand_size, ug=ug,
                    costs=over, ladders=ladders, pipe=pipe, standing=standing)
    res = _route_layout(flat, lay, cat, bounds, margin, retries, limit, blocked, patch,
                        store=store, **policy, ctx=ctx)
    res.sizing = {"need": dict(ctx.need), "hand": ctx.hand_rate}
    return res


def route_unit(flat, lay, cat, unit, **settings) -> Routed:
    """SPEC B9: the router called for one unit. ``unit``: a sealed module's path, or "" for
    the nets outside every sealed module. Its nets with no carriers in ``lay`` are routed as
    ``route_layout`` routes them in a whole build (its ribbons and seeds first, its other
    belt nets negotiated together, the climb, then its pipes; for "" the fluid nets outside
    every unit last); every route that stands in ``lay`` is ground, and a host where the
    whole build would offer it; every other net with nothing laid is left
    (``Routed.left``). ``settings``: ``route_layout``'s keywords (``asks``: the ask table).
    A whole build is this call for each unit in turn, innermost first, each on the layout
    the one before returned (``unit_order``)."""
    return route_layout(flat, lay, cat, only=("unit", unit), **settings)


def route_net(flat, lay, cat, net, **settings) -> Routed:
    """SPEC B9: the router called for one net (a name, or names and patterns), on the
    ground as it stands in ``lay``: no other net with nothing laid is searched with it, so it
    negotiates with none. ``settings``: ``route_layout``'s keywords."""
    return route_layout(flat, lay, cat, only=("net", net), **settings)


def unit_order(flat, lay):
    """The compile units of a factory in the order a whole build routes them: the sealed
    modules placed in ``lay`` innermost first, then "" (the nets outside every one)."""
    units = [p for p, rec in lay.insts.items()
             if rec.kind not in ("Literal", "Bus") and p in flat.insts and p in flat.sealed]
    return sorted(units, key=lambda u: (-(u.count("/") + 1), u)) + [""]


def route_ctx(cat, hand=None, pinned_hand=None, hand_size=None, ug=None, costs=None,
              ladders=None, pipe=None, standing=None) -> RouteCtx:
    """The settings one ``route_layout`` runs with (``fkcore.ladder.RouteCtx``), from its
    arguments: ``hand``, ``pinned_hand``, ``hand_size``, ``ug`` and ``costs`` as
    ``route_layout`` documents them; ``ladders``: {"" | module path | net: Ladder} over the
    defaults; ``pipe`` and ``standing``: the fluid router's (the names it lays, the standing
    carriers that are no entity). The sizing (``need``, ``hand_rate``) and the inserter vectors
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
        ctx.lane_costs.update(carry_name=name, carry_rate=ctx.costs["carry_rate"])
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


def _route_layout(flat, lay, cat, bounds=None, margin=4, retries=None, limit=60000,
                  blocked=(), patch=None, group_budget=None, first=(),
                  skip=(), memo=None, fresh=(), on_net=None, on_reach=None,
                  seeds=None, retry="changed", store=None, keep=frozenset(),
                  stale=None, regions=(), manual=(), asks=None, only=None, *, ctx) -> Routed:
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
    innermost first, then the rest. A unit's ribbons and seeded nets are laid first; its other
    nets are negotiated (``fkcore.unitroute``; ``Ladder.ground`` "off": not), and each
    negotiated route is laid when its net comes up, if it still fits. A sealed
    module routed whole is compiled: a twin of it later in the build, or in a later build
    through ``store`` (a folder), takes its routes moved to the twin's frame.

    ``bounds`` (x0, y0, x1, y1) limits the search; default: the factory frame plus ``margin``
    tiles east and south (the frame starts at 0, 0). ``blocked``: ground no carrier may use,
    in the factory frame (terrain: water, cliffs). ``patch``: {net: its committed carriers} for
    nets none of whose ends moved (``route --only stale``): each stands as it is, is patched,
    or is routed again (``_standing``), before the nets with nothing laid are routed.

    3.0: each net is laid once, in order, and keeps what it laid; a net that fails gets one
    promoting search of its own. ``retries`` is not used any more
    (kept for callers)."""
    # the design's sizing and the force's inserter vectors: set once, before any search (the
    # context is this build's own, made by ``route_layout``)
    ctx.arms = armsmod.of()
    from . import rates as ratesmod
    # (the design's rate model first: the sizing's unbounded solve is laid over it, and kept
    # with it, ``routed.sizing_model``. Each step solved the design again, and the sizing
    # model's cache, keyed by the model, missed every time: six solves of the rate model a
    # build where two are its whole answer, 30 of z2_35's 34 s; review, empirical[5])
    ctx.model = ratesmod.solve(flat)
    # SPEC A3: the one ask table. The sizing reads it, and so do the climb's judge, the tap
    # order and the through belts, in the shape of a rate model (``_table_model``)
    from . import steps as stepsmod
    if asks is None:
        asks = stepsmod.asks(flat, cat, ctx.model)
    ctx.need, ctx.hand_rate = _sizing(flat, cat, ctx=ctx, asks=asks)
    ctx.model = _table_model(flat, cat, asks, ctx.model)
    ctx.over = _over_asks(flat, cat, ctx.model)
    ctx.thru = _thru(flat, cat, ctx.model)
    js = jobs(flat, lay, cat, ctx=ctx)
    flat._port_edges = port_edges(flat, lay, cat)   # 2.0.48: a port is an edge of its frame
    for name, job in js.items():                      # 2.0.49: a stack cell's nets go straight first
        job.straight = any(name.startswith(f"{p}/") and name.count("/") > p.count("/") + 1
                           for p in getattr(flat, "stacks", {}))
        # 5.0 (D4): `net NAME straight:` in the source, a constraint the search honours
        if any(getattr(flat.nets.get(m), "straight", False)
               for m in fkpmod.net_names(name) or [name]):
            job.straight = STRAIGHT_NET
        job.even = any(getattr(flat.nets.get(m), "mode", None) == "balance"
                       for m in fkpmod.net_names(name) or [name])
    terrain = frozenset(tuple(t) for t in blocked)
    region_of = _region_ground(flat, js, regions)
    have = {e.owner[1:] for e in lay.entities.values() if e.owner.startswith("~")}
    patch = {n: ents for n, ents in (patch or {}).items() if n in js and n not in have}
    todo = [n for n in js if n not in have and n not in patch and js[n].skip is None
            and not js[n].fluid]
    # SPEC U1: a sealed unit's hull is what this route lays of it (``settle_hull``, as each unit
    # lands), read by every frame reader of this Flat from here on; until a unit lands, its
    # claim. out/frames.json is written afterwards as a record and not read
    hres = hullmod.bind(flat)
    hres.built = {}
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
        standing, patched, again, held = _standing(flat, base, cat, js, patch, frames, box, limit,
                                                   terrain, set(), net_frames, hold=retry != "always",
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
    # SPEC B9: a call for one unit or one net (``only``) leaves every other net with nothing
    # laid as it is: not searched, not failed. A unit with a net left is not compiled (its
    # key and its store entry are the whole unit's)
    left = set()
    if only is not None:
        how_only, which = only
        if how_only == "unit":
            def asked(n):
                return _unit(n, sealed) == which
        else:
            which = (which,) if isinstance(which, str) else tuple(which)

            def asked(n):
                return _named(n, which) or any(_named(m, which) for m in fkpmod.net_names(n))
        left = {n for n in js if n not in have and n not in abut and js[n].skip is None
                and n not in manual and not asked(n)}
        todo = [n for n in todo if n not in left]
    partial = {_unit(n, sealed) for n in left}
    # 3.1.4: a sealed unit's fluid nets are laid with the unit, in its frame, as its belts are
    # (PLAN-3.0 §4's "not done": every fluid net went to one whole-world pass after the belts,
    # keyed and stored by no unit, so a module of pipes never compiled and the pass took the
    # build's minutes); the fluid nets outside every sealed module still go to the pass after
    fluid_units = {}
    direct_fluid = set()             # the fluid pass-throughs whose boxes join directly
    fluid_abut = _fluid_plugin()
    for n in sorted(js, key=fkpmod.natural_key):
        if js[n].fluid and n not in have and n not in kept and js[n].skip is None \
                and n not in left:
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
    # 2.1: ribbons (a net each, a bundle, a wide net) are routed as one, first: they need the
    # widest ways. A ribbon is routed whole only when every net of it is laid this run.
    from . import ribbons as ribmod
    seeds = seeds or {}
    pending = set(todo) | {n for n in js if n not in have and n not in patch and n not in abut
                           and not js[n].fluid and n not in left}
    # SPEC S4: a seeded net is grown from its seed (``_route_seeded``, a wide net too), never
    # laid whole as a ribbon over it
    pending -= {n for n in pending if seeds.get(n)}
    ribs = ribmod.plan(flat, cat, js, pending)
    ribs = {k: r for k, r in ribs.items() if any(n in todo for n in r.nets)}
    rib_of = {n: k for k, r in ribs.items() for n in r.nets}
    rib_seen = {}
    # the finish, W10: the belts' group try is gone (a unit's nets negotiate); what is left of
    # ``group_budget`` is the fluid pass's seconds for a failed net's other orders
    budget = FLUID_BUDGET if group_budget is None else float(group_budget)
    memo = {} if retry == "always" else (memo or {})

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

    def avoid(net):
        """The footprints ``route --avoid/--within`` give ``net`` (a net, or a ribbon's key;
        ``region_of``). The finish, W10: no tile is claimed beforehand for another net's
        machine-to-machine hand (``_direct_claims`` is gone): the tile a hand stands on is
        ground the unit's nets negotiate for (``fkcore.unitroute``)."""
        got = set()
        for m in (ribs[net].nets if net in ribs else (net,)):
            got |= region_of(m)
        return got

    # -- the routing state every unit adds to ------------------------------------------------------
    ents = list(base.entities.values())          # the ground: the layout and every carrier laid
    added, failed, how, swaps, rlines = {}, {}, {}, [], {}
    # Rory 11-11: driver machine -> the nets it drives (whose hands a net may ride on), and
    # net -> the nets whose hands it rode on (``lay_net``)
    by_source, riders = {}, _Dressing()
    world_box = []                  # ``unitroute.World`` of this build, made when first asked
    unit_nets = {}                  # compile unit -> its nets (whose carriers may be hosts)
    for n in js:
        unit_nets.setdefault(_unit(n, sealed), set()).add(n)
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

    # -- the negotiation (``fkcore.unitroute``) proposes a unit's routes; ``lay_net`` lays a
    # proposed route when it still fits the ground, so holds, the memo and the group try apply
    # to negotiated nets as to any. ``strangers``: the carriers laid in the unit after its
    # negotiation that were no part of it (a net it failed, a rider), which a proposed route
    # is checked against (``unitroute.fits``).
    proposed, strangers = {}, []

    # -- 3.0: each net once, in order, keeping what it lays -----------------------------------------
    def unsearched(net, why):
        why = why.split("; not searched again:")[0]          # the net file's why has it already
        when = ("the route step's --retry-failed never" if retry == "never"
                else "it failed on this same ground last build")
        return f"{why}; not searched again: {when} (route --again {net} tries it)"
    fresh = tuple(fresh) + tuple(seeds)     # a seeded net is searched, whatever it did last
    remembered, last_key, known = {}, {}, {}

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
        return _ground_key(cat, js[net], ents, bnet, terrain, avoid(net),
                           (limit,) + _search_part(net, ctx=ctx), ctx=ctx)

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
                                     seeds[net], allow=joints, flat=flat, ctx=ctx)
            if got is None:
                failed[net] = f"through your seed: {why}"
                return ents
            failed.pop(net, None)
            added[net], how[net] = got, why
            return ents + got
        offer = None if promo else proposed.pop(net, None)
        job, ride = js[net], None
        if offer is not None and not shares(net) and ridable(net, ents):
            # sharing off (``Ladder.share``): as before the finish's W11, the negotiation
            # knows no shared hand, and a net with one to ride (Rory 11-11: one hand per
            # machine pair, whatever the setting) is searched at its turn with it offered
            offer = None
        if offer is not None:
            taken = {t for e in ents for t in fkpmod.tiles_of(cat, e)}
            if any(fkpmod.tiles_of(cat, e) & taken for e in offer[0]) \
                    or not unitroute.fits(cat, offer[0], strangers, job.ends()) \
                    or not stands(offer[2], ents):
                offer = None                  # the ground changed under it: searched as any net
        if offer is not None:
            got, why, ride = offer
        elif promo:
            got, why = None, failed.get(net)
        else:
            # (a net searched outside the negotiation pays the pre-price of the ring tiles
            # the unit's nets with nothing laid yet ask for, ``ring_prior``; it rides what
            # stands as a negotiated net does, ``search``)
            got, why, ride = search(net, ents, ring_prior(net, ()) or None, laying=True)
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
        if proposed and offer is None:
            strangers.extend(got)             # laid beside the negotiated routes, no part of them
        # the carriers this net rides carry it too (the finish, W11; Rory 11-11 for the hand
        # two nets share): a host belt's ``net=`` names it on the lane it rides, a shared
        # hand's names both nets as a pair's hands do, so connect and the judge see it served
        # there. Copies in place of the carriers (in the owner's carriers and on the ground)
        if ride:
            ents = dressed(riders.put(net, ride, {e.key: e for e in ents}.get), ents)
        return ents + got

    def dressed(new_of, ents):
        """``ents`` with the carriers of ``new_of`` ({key: the carrier as it reads now},
        ``_Dressing.put`` / ``take``) in place, and the same in their owners' carriers."""
        for owner in {unitroute.route_net_of(k) for k in new_of}:
            if owner in added:
                added[owner] = riders.swap(added[owner], new_of)
            elif owner in standing_of:
                # a route that stands (route --only stale): the rider of the build that laid
                # it has no carrier of its own to keep, so it rides again
                standing_of[owner][:] = riders.swap(standing_of[owner], new_of)
                for e in standing_of[owner]:
                    if e.key in new_of:
                        base.entities[e.key] = e
        return riders.swap(ents, new_of)

    def stands(ride, ents):
        """True when every carrier a proposed route rides (``ride``) stands on ``ents`` as it
        did when the route was searched (its host was laid as the negotiation left it)."""
        if not ride:
            return True
        by_key = {e.key: e for e in ents}
        for key, was in ride.need.items():
            e = by_key.get(key)
            if e is None or (e.name, e.x, e.y, e.dir) != was:
                return False
        return True

    def ridable(net, on):
        """``unitroute.hands_of`` over the nets of ``net``'s unit with carriers on the ground
        ``on`` that share a driver machine with it (Rory 11-11): a hand of theirs into a
        consumer of ``net`` carries ``net`` too. A wide net or a pin lays hands of
        its own; a lane pair rides by its machine drivers and consumers
        (``lanejob.links``)."""
        job = js[net]
        if not job.sources or not job.taps or job.wide or job.pin or job.straight:
            return {}
        u = _unit(net, sealed)
        others = {o for sk, _r in job.sources for o in by_source.get(sk, ())
                  if o != net and o not in rib_of and _unit(o, sealed) == u}
        if not others:
            return {}
        laid_by = {}
        for e in on:
            o = unitroute.route_net_of(e.key)
            if o in others:
                laid_by.setdefault(o, []).append(e)
        items = [i for m in fkpmod.net_names(net) if m in flat.nets for i in flat.nets[m].items]
        return unitroute.hands_of(cat, dict(job.sources), dict(job.taps), laid_by, items) \
            if laid_by else {}

    def shares(net):
        """Whether ``net`` may ride what stands (``Ladder.share``; "off": every net lays
        carriers of its own, as before the finish's W11)."""
        return ctx.ladder_of(net).share.mode != "off" and net not in ribs \
            and net not in seeds

    def rider(net):
        """A net whose search takes hosts: sharing on, a plain belt net (a pair, a wide net,
        a pin and a pipe ride nothing yet)."""
        from . import lanejob
        job = js[net]
        return shares(net) and not job.fluid and lanejob.kind(job) == "plain"

    def unit_view(net, on):
        """The ``unitroute.HostView`` of the ground ``on`` in ``net``'s unit, or None (nothing
        on its frame to ride)."""
        if not world_box:
            world_box.append(unitroute.World(cat, flat, js, lambda n: _net_flow(n, ctx=ctx)))
        _fnet, bnet = net_frames(net)
        # SPEC H3: a net with sharing off is ridden by none either (its carriers are its own)
        hosts = [n for n in unit_nets.get(_unit(net, sealed), ())
                 if ctx.ladder_of(n).share.mode != "off"]
        view = unitroute.HostView(world_box[0], on, bnet, hosts)
        return view if view.ok else None

    def host_view(net, on):
        """``unit_view`` for a search of ``net``, or None where it takes no hosts."""
        return unit_view(net, on) if rider(net) else None

    ctx_ = ctx

    def search(net, on, soft, view=False, laying=False, cx=None, alone=False):
        """``net`` searched on the ground ``on`` (``soft``: the round's prices): -> (carriers
        or None, how or why, its ``unitroute.Ride`` or None). The finish, W11: with what
        stands on ``on`` as hosts (``view``: the ground's ``HostView`` where the caller has
        one), and the hands of other nets it may share (``ridable``; with sharing off only
        where the net is laid, ``laying``). A route that rode is
        judged on the lane trace before it is kept (``HostView.mixes``); one that would mix,
        and a search that found no route with hosts, is searched again with none.
        ``cx`` (the finish, W13): the context of a climb's search (``RouteCtx.climbing``,
        ``asking``) in place of the build's; ``alone``: it rides nothing and shares no
        hand."""
        fnet, bnet = net_frames(net)
        job, av = js[net], avoid(net)
        hands = ridable(net, on) if (shares(net) or laying) and not alone else {}
        if alone:
            view = None
        ctx = cx or ctx_
        if hands:
            job = _replace(job, shared={p: o for p, (o, _k) in hands.items()})
        if view is False:
            view = host_view(net, on)
        if view is not None and view(net) is None:
            view = None
        got = why = ride = None
        if view is not None:
            got, why = _route_one(cat, job, on, fnet, js, bnet, limit, terrain, av, allow=joints,
                                  soft=soft, ctx=ctx.hosted(view))
            ride = getattr(job, "ride", None)
            if got is not None and ride and view.mixes(net, got):
                got = None
            if got is None:
                view = ride = None
        if got is None and view is None:
            got, why = _route_one(cat, job, on, fnet, js, bnet, limit, terrain, av, allow=joints,
                                  soft=soft, ctx=ctx)
        if job is not js[net]:
            js[net].short, js[net].notes = job.short, job.notes
            js[net].gap = getattr(job, "gap", 0.0)
        if got is None:
            return None, why, None
        rode = [hands[p] for p in getattr(job, "rode", ()) if p in hands]
        if rode or ride:
            ride = unitroute.Ride([(t, ln) for t, ln in ride.belts] if ride else (),
                                  ride.lent if ride else (), rode,
                                  key_at=ride.keys if ride else None)
            by_key = {e.key: e for e in on}
            ride.need = {k: (e.name, e.x, e.y, e.dir) for k in ride.carriers()
                         if (e := by_key.get(k)) is not None}
        return got, why, ride or None

    # -- the finish, W10: the static pre-price of the machines' ring tiles -----------------------
    machines_of, rect_of, name_of = {}, {}, {}
    for key, rows in nets_on.items():
        for n, side in rows:
            machines_of.setdefault(n, []).append((key, side))
    for n, j in js.items():
        for key, rect in list(j.taps) + list(j.sources):
            rect_of.setdefault(key, tuple(rect))
        for m in fkpmod.net_names(n):
            name_of.setdefault(m, n)
    ring_cache, ask_cache, link_cache, asking = {}, {}, {}, []

    def occ_near(x0, y0, x1, y1):
        occ = set()
        for e in gidx.near(x0 - 3, y0 - 3, x1 + 3, y1 + 3):
            occ |= fkpmod.tiles_of(cat, e)
        return occ

    def links_of(k):
        """{(driver machine, consumer machine): (the free tiles a machine-to-machine hand of
        net ``k`` could stand on, the hands it asks)} for the pairs the lane search would link
        (``lanesearch._direct_links``: every machine driver a hand may take from and every
        consumer machine, where a hand reaches from one into the other), on the ground as the
        unit found it."""
        if k not in link_cache:
            from . import lanesearch as ls
            out, job = {}, js[k]
            # (a lane pair's hands are ``lanejob.links``' and a wide net or a pin
            # lays hands of its own: no link is pre-priced for them)
            if not (job.wide or job.pin or job.straight or _pair(k)):
                for sk, srect in job.sources:
                    if not _hand_from(job, sk):
                        continue
                    for tk, trect in job.taps:
                        box_ = (min(srect[0], trect[0]), min(srect[1], trect[1]),
                                max(srect[2], trect[2]), max(srect[3], trect[3]))
                        if box_[2] - box_[0] > 12 or box_[3] - box_[1] > 12:
                            continue
                        occ = occ_near(*box_)
                        tiles = sorted({mv[0] for mv in ls.hand_moves(
                            srect, trect, lambda q: q not in occ, ctx.hands[-1], ctx.arms)})
                        if tiles:
                            out[(sk, tk)] = (tiles, _link_k(k, sk, tk, ctx=ctx))
            link_cache[k] = out
        return link_cache[k]

    def stuck(net):
        """A net that is machine-to-machine hands and nothing else (no belt end, every driver
        and consumer pair within a hand's reach): it cannot move, so where the rounds do not
        settle it is laid before the nets that can."""
        job = js[net]
        if job.starts or job.goals or not job.sources or not job.taps:
            return False
        got = links_of(net)
        return all((sk, tk) in got for sk, _r in job.sources for tk, _r2 in job.taps)

    def ring_of(key):
        """(the free near tiles, the free far tiles) of machine ``key``'s rings on the ground as
        the unit found it."""
        if key not in ring_cache:
            from . import lanesearch as ls
            rect = rect_of[key]
            near = {q for q, _g in ls._ring(rect, 1)}
            far = {q for q, _g in ls._ring(rect, 2)} - near
            occ = occ_near(*rect)
            ring_cache[key] = (sorted(near - occ), sorted(far - occ))
        return ring_cache[key]

    def asks_of(other, key, side):
        """(near hands, far hands) net ``other``'s cheapest hand option stands on at machine
        ``key`` (one near hand where no set meets its flow)."""
        if (other, key, side) not in ask_cache:
            opts = _end_options(cat, other, key, side, rect_of[key], ctx=ctx)[0]
            if ctx.ladder_of(other).hands.far.mode == "last":
                # that net's search lays short hands first: its cheapest set of short hands
                opts = [o for o in opts if not o.far()] or opts
            ask_cache[(other, key, side)] = (opts[0].near(), opts[0].far()) if opts else (1, 0)
        return ask_cache[(other, key, side)]

    def ring_prior(net, routes):
        """{tile: price} for ``net``: the pre-price of the ring tiles of every machine a net of
        the unit with nothing laid yet (not in ``routes``, not laid this run, not standing) asks
        hands at (``unitroute.ring_price``). It stands in for those nets' routes until they
        have one: where the claim pre-pass kept a machine-to-machine hand's tile and the
        reserve counted a machine's free tiles, a belt that runs along a machine others still
        need pays for it, and takes it where that is still the cheapest way."""
        own = set(fkpmod.net_names(net)) | {net}
        per, rings = {}, []
        for o in asking:
            k = name_of.get(o, o)
            if o in own or k in own or k in routes or k in added or k in standing_of \
                    or o in standing_of or k in failed:
                continue
            # a machine-to-machine hand has only the tiles between its two machines: those
            # are what it asks, not a tile somewhere on either ring
            links = links_of(k) if k in js else {}
            rings += [links[p] for p in sorted(links)]
            linked = {m for p in links for m in p}
            job = js.get(k)
            for key, side in machines_of.get(o, ()):
                if key not in rect_of:
                    continue
                if key in linked and job is not None and all(
                        p in links for p in ([(key, tk) for tk, _r in job.taps] if side == "out"
                                             else [(sk, key) for sk, _r in job.sources])) \
                        and not job.starts and not job.goals:
                    continue
                a = asks_of(o, key, side)
                d = per.setdefault(key, [0, 0])
                d[0] += a[0]
                d[1] += a[1]
        for key in sorted(per):
            near, far = ring_of(key)
            rings += [(near, per[key][0]), (far, per[key][1])]
        return unitroute.ring_price(rings)

    def lay_lead(lead):
        """The unit's ribbons and seeded nets, in order, on hard ground before its negotiation:
        they are ground to the nets that negotiate, never moved."""
        nonlocal ents
        for k, net in enumerate(lead):
            t0 = time.monotonic()
            ents = lay_net(net, ents, k, lead, "pass 1")
            landed(net, time.monotonic() - t0)

    def negotiate_unit(plain, hard, extra=None, cxs=None, alone=False):
        """``plain`` (the unit's nets that negotiate, in their fixed order) negotiated on
        ``hard``: -> the ``unitroute.UnitState``. Each is searched as ``lay_net`` searches it,
        but for the shared hand; the ring tiles the nets with no route yet ask for are
        pre-priced (``ring_prior``). The finish, W13 (the ladder's rung 4, ``climb_unit``):
        ``extra(net) -> {tile: price}`` is laid over that pre-price in every round, ``cxs``
        {net: the context its searches run with}, ``alone``: no net rides."""

        views, said, found, hard_near = {}, {}, {}, {}
        cxs = cxs or {}
        # the hard ground as far as a search of the unit reads it: its nets' boxes and twice
        # the clip round them (``_route_in`` clips to its box and ``_CLIP``; ``_serving_only``
        # to the laid carriers and ``_CLIP``, then ``_CLIP`` again). Every ground of the
        # negotiation was the whole layout before, each search clipping it again
        # (negotiation[2]). The state's own copy is the one its searches are handed
        boxes = [net_frames(n)[1] for n in plain]
        if boxes:
            m = 2 * _CLIP + 2
            a0, b0 = min(b[0] for b in boxes) - m, min(b[1] for b in boxes) - m
            a1, b1 = max(b[2] for b in boxes) + m, max(b[3] for b in boxes) + m
            hard = [e for e in hard if a0 <= e.x < a1 and b0 <= e.y < b1]
        state0 = unitroute.UnitState(cat, hard)
        hard = state0.hard

        def ground_key(on):
            """The ground ``on`` named for the caches: "hard", the routes of a
            ``unitroute.Ground`` (``Ground.key``), or None (a ground no cache knows)."""
            if on is hard:
                return "hard"
            return getattr(on, "key", None)

        def prior(net, routes):
            got = dict(ring_prior(net, routes) or {})
            for t, c in (extra(net) if extra is not None else {}).items():
                got[t] = got.get(t, 0.0) + c
            return got

        def view_of(net, on):
            """``host_view(net, on)``, one lane trace a ground: the hard ground's for all its
            rounds, and one for every other ground the negotiation asks about (the others'
            routes as they stand: the same carriers again after a try that was put back,
            ``unitroute.give_way``, and in the pass after a pass that moved nothing near)."""
            if not rider(net) or alone:
                return None
            key = ground_key(on)
            if key is None:
                return unit_view(net, on)
            if key not in views:
                parts = getattr(on, "parts", None)
                if parts is not None:
                    # the view holds only what stands on the frame: the hard ground's part
                    # of it is read once a frame, not once a ground (negotiation[2])
                    bnet = net_frames(net)[1]
                    if bnet not in hard_near:
                        hard_near[bnet] = unitroute.HostView.inside(hard, bnet)
                    on = hard_near[bnet] + [e for _n, laid in parts for e in laid]
                # (the routes the key names kept with it: their ids stay theirs)
                views[key] = (parts, unit_view(net, on))
            return views[key][1]

        def route(net, on, soft):
            # (a search over soft ground rides only what no net of the unit can move, the
            # hard ground's belts and hands; a search on the other nets' routes rides those)
            job = js[net]
            gkey = ground_key(on)
            key = None if gkey is None else (net, gkey, _soft_key(soft))
            if key in found:
                # the same net on the same ground at the same prices: the search's answer
                # again (review, empirical[5]: the rounds, settle, tighten and the tries put
                # back ask it again), as a new route of the same carriers
                _parts, got, why, ride, job.short, job.notes, job.gap = found[key]
                job.short, job.notes = list(job.short), list(job.notes)
                got = list(got) if got is not None else None
                ride = _ride_copy(ride)
            else:
                got, why, ride = search(net, on, soft, view_of(net, on), cx=cxs.get(net),
                                        alone=alone)
                if got is not None and (job.wide or job.pin or _pair(net)):
                    got = _serving_only(flat, cat, job, on, got)
                if key is not None:
                    found[key] = (getattr(on, "parts", None), got, why, _ride_copy(ride),
                                  list(job.short), list(job.notes), getattr(job, "gap", 0.0))
            if got is not None:
                # what this search left the net short of, for the route that is kept: a
                # later search of the net (one the negotiation does not keep) writes over it
                said[id(got)] = (got, job.short, job.notes, getattr(job, "gap", 0.0))
            return got, why, ride

        def can_ride(net, on):
            if not shares(net) or alone:
                return False
            view = view_of(net, on)
            return (view is not None and view(net) is not None) or bool(ridable(net, on))

        def clean(net, got, on):
            # (a remembered ride judged again on the ground of now, as ``search`` judges a
            # ride it has just found)
            view = view_of(net, on)
            return view is None or view(net) is None or not view.mixes(net, got)

        def progress(rnd, k, todo, net, which):
            _progress(rnd, k, todo, net, which=which)
        state = unitroute.negotiate(
            state0, plain, route, lambda n: js[n].ends(),
            lambda n: ctx.ladder_of(n).ground.weight, progress, prior=prior,
            # (a net searched with belt legs beside its hands, ``Delta.legs``, can move)
            stuck=lambda n: stuck(n) and not (n in cxs and cxs[n].delta is not None
                                              and cxs[n].delta.legs),
            short_of=lambda n: _lack(js[n]),
            can_ride=can_ride if not alone and any(shares(n) for n in plain) else None,
            clean=clean if not alone else None)
        for n, laid in state.routes.items():
            if id(laid) in said:
                _got, js[n].short, js[n].notes, js[n].gap = said[id(laid)]
        return state

    # -- the finish, W13: the ladder (``fkcore.ladder.climb``), per unit, after its nets are laid --
    unit_shorts, climb_log, climb_notes = {}, [], []
    climb_time = [0.0, 0.0]                 # the climbs' seconds, the judges' among them
    table_box = []

    def climb_unit(u, laid_now, negotiated):
        """Climb unit ``u`` (design section 2.3): the unit judge says which of its nets are
        short and what binds each (``flowcut.judge_unit``, ``cut``); the rung that could widen
        that element lays the net again, or grows it, with the rung's delta
        (``lanejob.Delta``), and the try is kept only where the judge's rate for the net rises
        and no other net falls below its ask. ``laid_now``: the unit's belt nets laid this run;
        ``negotiated``: the ones that negotiated (rung 4 may negotiate them again). The rows
        left short are ``unit_shorts[u]`` (``flowcut.Short`` with the ladder's reason).

        What a try may touch: a net searched this run in this unit that rides nothing and
        that nothing rides; never a ribbon, a seeded net, a held net or a many-to-many net. A
        row whose net rides or is ridden, or is kept as laid, is not climbed (``frozen``), and
        its line says so. A unit over ``CLIMB_MAX``
        entities is not judged (its level is a ``flat`` finding), nor one where a net
        promoted another's belt."""
        import json
        from . import flowcut, lanejob
        from . import ladder as laddermod
        from . import lanes as lanesmod
        from . import lanesearch as ls
        from . import rates as ratesmod
        lad_u = ctx.ladder_of(u or None)
        mine = [n for n in laid_now if n in added and not js[n].fluid]
        if lad_u.effort <= 0 or not mine:
            return
        mine_set, neg_set = set(mine), set(negotiated)
        if u:
            size = len(near_ground(u)) + sum(len(added[n]) for n in mine)
        else:
            pre = tuple(p + "/" for p in sealed)
            size = sum(1 for e in ents if not e.key.lstrip("~").startswith(pre))
        if size > CLIMB_MAX:
            climb_notes.append(f"ladder    {u or 'the top level'}: not judged ({size} entities, "
                               f"over the {CLIMB_MAX} a unit is climbed at: a level to split)")
            return
        hsize, bsize = ctx.hand_size
        own = [n for n in js if _unit(n, sealed) == u]

        # where the options chose no hand names (no pinned hand, no type setting), a short
        # hand of a route is laid under the route's own name for the hands step to set
        # (``_own_names``): the judge reads it as the hand that step sets, the sizing's
        set_as = None if _own_names(u or None, ctx=ctx) else _sizing_hand(cat, ctx=ctx)

        def as_set(e):
            if set_as and e.name != set_as and cat.has_entity(e.name) \
                    and cat.kind(e.name) == "inserter" and _REACH.get(e.name, 1) == 1:
                return fkpmod.Entity(e.key, set_as, e.x, e.y, e.dir, e.attrs)
            return e

        def judge():
            t0 = time.perf_counter()
            try:
                j = judge_()
                j.roots()                   # classified here: the judge's whole cost
                return j
            finally:
                climb_time[1] += time.perf_counter() - t0

        def judge_():
            over = [as_set(e) for n in own for e in added.get(n, ())]
            return flowcut.judge_unit(flat, base, cat, over, u, ctx, model=ctx.model,
                                      failed={n: w for n, w in failed.items() if n in own},
                                      bounds=None if u else bounds, margin=margin,
                                      hand=hsize, bulk_hand=bsize)

        def table():
            if not table_box:
                table_box.append(connectmod.endpoints(flat))
            return table_box[0]

        def snap():
            return (ents, dict(added), dict(how), dict(failed),
                    {n: (js[n].short, js[n].notes, getattr(js[n], "gap", 0.0)) for n in mine},
                    (dict(riders.rides), dict(riders.orig),
                     {k: dict(v) for k, v in riders.by.items()}))

        def restore(was):
            nonlocal ents
            ents = was[0]
            for d, old in ((added, was[1]), (how, was[2]), (failed, was[3])):
                d.clear()
                d.update(old)
            for n, (short_, notes_, gap_) in was[4].items():
                js[n].short, js[n].notes, js[n].gap = short_, notes_, gap_
            riders.rides, riders.orig = dict(was[5][0]), dict(was[5][1])
            riders.by = {k: dict(v) for k, v in was[5][2].items()}

        def sig(carriers):
            return sorted((e.name, e.x, e.y, e.dir, str(e.attrs.get("config", "")))
                          for e in carriers)

        def ridden(net):
            return any(k.startswith(f"~{net}/") for k in riders.by)

        def fixed(net):
            """Why a climb leaves ``net`` as it is, or ""."""
            if net is None or net not in added or net not in mine_set:
                return f"{net or 'the carrier'} was not laid in this unit this run"
            job = js[net]
            if net in rib_of or net in seeds:
                return f"{net} is a ribbon or a seeded net"
            if str(how.get(net, "")).startswith(("held", "laid as ")):
                return f"{net} stands as it was laid before"
            if net in riders.rides:
                return f"{net} rides {', '.join(sorted(riders.rides[net].hosts))}"
            if ridden(net):
                return f"other nets ride {net}'s carriers"
            return ""

        def hand_ends(e):
            if not cat.has_entity(e.name) or cat.kind(e.name) != "inserter":
                return None
            return armsmod.tiles(e.name, e.dir, e.attrs, sorted(fkpmod.tiles_of(cat, e))[0])

        def inside(t, rect):
            return rect[0] <= t[0] < rect[2] and rect[1] <= t[1] < rect[3]

        def hold_of(net, e):
            """[(machine key, side)] the hand ``e`` of ``net`` serves: a consumer it drops
            into ("in"), a driver it picks from ("out"); both for a hand between two."""
            got = hand_ends(e)
            if got is None:
                return []
            pick, drop = got
            job = js[net]
            return [(k, "out") for k, r in job.sources if inside(pick, r)] + \
                [(k, "in") for k, r in job.taps if inside(drop, r)]

        def hands_at(net, key, side):
            """The hands of ``net`` at machine ``key``'s ``side``, as laid now."""
            rect, out = rect_of[key], []
            for e in added.get(net, ()):
                got = hand_ends(e)
                if got is not None and inside(got[1] if side == "in" else got[0], rect):
                    out.append(e)
            return out

        def cap_at(net, key, side):
            return sum(lanesmod.inserter_rate(as_set(e).name, hsize, bsize,
                                              onto_belt=side == "out", cat=cat) or 0.0
                       for e in hands_at(net, key, side))

        def lay(net, got, why, ground, ride=None):
            nonlocal ents
            added[net], how[net] = got, why
            failed.pop(net, None)
            ents = ground
            if ride:
                ents = dressed(riders.put(net, ride, {e.key: e for e in ents}.get), ents)
            ents = ents + got

        def again(net, delta, cx=None, check=None):
            """``net`` taken up and searched again on the ground as it stands, with ``delta``:
            -> the undo, or why nothing new was laid."""
            was = snap()
            keys = {e.key for e in added[net]}
            ground = [e for e in ents if e.key not in keys]
            if net in riders.rides:
                ground = dressed(riders.take(net), ground)
            old = added.pop(net)
            got, why, ride = search(net, ground, None, laying=True,
                                    cx=(cx or ctx).climbing(delta))
            if got is not None and (js[net].wide or js[net].pin or _pair(net)):
                got = _serving_only(flat, cat, js[net], ground, got)
            if got is None:
                restore(was)
                return f"no route ({str(why)[:160]})"
            if sig(got) == sig(old):
                restore(was)
                return "the search lays the same route"
            lay(net, got, why, ground, ride)
            bad = check() if check is not None else None
            if bad:
                restore(was)
                return bad
            return lambda: restore(was)

        def grow(net, delta, cx=None, check=None):
            """``net`` grown over its own route as it stands (``_grow_net``) with ``delta``:
            -> the undo, or why nothing new was laid."""
            was = snap()
            old = added[net]
            keys = {e.key for e in old}
            ground = [e for e in ents if e.key not in keys]
            fnet, bnet = net_frames(net)
            try:
                got, why, _held = _grow_net(flat, cat, table(), js[net], old, ground, fnet, js,
                                            bnet, limit, terrain, avoid(net), None,
                                            ctx=(cx or ctx).climbing(delta))
            except Exception as exc:        # noqa: BLE001 - a growth that breaks is no growth
                got, why = None, f"{type(exc).__name__}: {exc}"
            if got is None:
                restore(was)
                return f"not grown ({str(why)[:160]})"
            if sig(got) == sig(old):
                restore(was)
                return "the growth lays nothing new"
            words = str(why).split(", ", 1)[-1]
            lay(net, got, f"{str(was[2].get(net, '')).split('; ladder', 1)[0]}; ladder: grown, "
                f"{words}", ground)
            bad = check() if check is not None else None
            if bad:
                restore(was)
                return bad
            return lambda: restore(was)

        def prio(net, key, side):
            """Output priority ``side`` on splitter ``key`` of ``net``: -> the undo, or why
            not."""
            nonlocal ents
            e = next((x for x in added.get(net, ()) if x.key == key), None)
            if e is None or key in riders.orig:
                return "the splitter carries a rider, or is gone"
            try:
                cfg = json.loads(e.attrs.get("config") or "{}")
            except ValueError:
                cfg = {}
            if not isinstance(cfg, dict) or cfg.get("output_priority") == side:
                return "it has that priority"
            was = snap()
            e2 = fkpmod.Entity(e.key, e.name, e.x, e.y, e.dir,
                               dict(e.attrs, config=json.dumps(dict(cfg, output_priority=side),
                                                               sort_keys=True)))
            added[net] = riders.swap(added[net], {key: e2})
            ents = riders.swap(ents, {key: e2})
            return lambda: restore(was)

        def renegotiate(owner, holders, tiles, cx, check, legs=False):
            """Rung 4: ``owner`` and the nets that stand on its hold's ring tiles
            (``holders``) taken up and negotiated again, those tiles priced for the holders:
            -> the undo, or why nothing came of it."""
            nonlocal ents
            was = snap()
            nets = [owner] + list(holders)
            keys = {e.key for n in nets for e in added[n]}
            ground = [e for e in ents if e.key not in keys]
            old = {n: added.pop(n) for n in nets}
            price = {t: CLIMB_RING_PRICE for t in tiles}
            state = negotiate_unit(nets, ground,
                                   extra=lambda n: {} if n == owner else price,
                                   cxs={owner: cx.climbing(lanejob.Delta(far_last=False,
                                                                         legs=legs))},
                                   alone=True)
            lost = [n for n in nets if n not in state.routes]
            if lost:
                restore(was)
                return f"{', '.join(lost)} found no route in the negotiation"
            if all(sig(state.routes[n]) == sig(old[n]) for n in nets):
                restore(was)
                return "the negotiation lays the same routes"
            ents = ground
            for n in nets:
                lay(n, state.routes[n], state.how.get(n, ""), ents)
            bad = check() if check is not None else None
            if bad:
                restore(was)
                return bad
            return lambda: restore(was)

        widened = {}

        def widen(net, mode, told):
            """Rung 5 (the finish, W14): ``net`` widened where it stands: runs added by the
            lane search from the source side of what binds to its sink side while its own
            measure rises (``fkcore.m2m.augment``). ``mode``: the width choice's (a number:
            the most lanes across its narrowest cut, as the ``width`` word counts them: 1 or 2
            is one belt, 4 two belts; ``m2m.augment`` takes belts). ``told``: a dict for what
            was laid.
            -> the undo, or why nothing was laid."""
            from . import m2m as m2mmod
            job, fn = js[net], flat.nets.get(net)
            if fn is None or not job.drivers() or not job.consumers():
                return f"{net} has no driver or no consumer placed"
            old = added[net]
            if widened.get(net) == sig(old):
                # the loop ran until no run raised its measure: the same carriers again
                # would be searched the same way
                return "it was widened as far as its runs raise its flow"
            spec = m2mmod.spec_of(flat, cat, fn, job, _lane_cap(cat))
            was = snap()
            keys = {e.key for e in old}
            ground = [e for e in ents if e.key not in keys]
            fnet, bnet = net_frames(net)
            g_ents, g_frames = _clipped(ground, fnet, bnet)
            g_terrain = _clipped((), terrain, bnet)[1] if terrain else ()
            blocked_ = _ground(cat, g_ents, g_frames, js, net, g_terrain, bnet) \
                | (set(avoid(net)) - set(job.ends()))
            spans0 = _ug_spans(cat, g_ents)

            def grid_of(mine_):
                tiles = {t for e in mine_ for t in fkpmod.tiles_of(cat, e)}
                own_spans = _ug_spans(cat, mine_)
                return _Bounded(blocked_ | tiles | set(_belt_fronts(cat, mine_)), bnet,
                                {a: set(spans0[a]) | own_spans[a] for a in (0, 1)}, ctx=ctx)

            mkeys = {k for k, _r in list(job.sources) + list(job.taps)}
            measure = m2mmod.Measure(cat, spec, [e for e in ground if e.key in mkeys],
                                     [k for k, _r in job.sources], [k for k, _r in job.taps])
            got, text, info = m2mmod.augment(
                cat, net, old, measure, grid_of, dict(job.sources), dict(job.taps),
                tuple(ctx.hands[0]), ctx.lane_costs, limit,
                belts=(max(1, (mode + 1) // 2) if isinstance(mode, int)
                       and not isinstance(mode, bool) else None),
                clear=_belt_tiles(cat, g_ents))
            told.update(info)
            if not info["runs"]:
                widened[net] = sig(old)
                return f"no run added ({text})"
            widened[net] = sig(got)
            lay(net, got, f"{str(was[2].get(net, '')).split('; ladder', 1)[0]}; ladder: "
                f"{text}", ground)
            return lambda: restore(was)

        def faster(J, net, mode, told):
            """Rung 6 (the finish, W14): the belts, undergrounds and splitters of ``net`` the
            design asks more of than their tier carries get the slowest tier that carries it
            (``fkcore.tiers.ask``, the tiers step's own rule, from the judge's required
            flows). ``mode``: the tier choice's (a tier name: the fastest allowed).
            -> the undo, or why nothing changed."""
            nonlocal ents
            from . import tiers as tiersmod
            allow = tiersmod.TIERS
            if mode in tiersmod.TIERS:
                allow = tiersmod.TIERS[:tiersmod.TIERS.index(mode) + 1]
            elif isinstance(mode, str) and tiersmod.tier_of(mode):
                # a belt's name (the ``.fk`` words, W15): its tier is the fastest allowed
                allow = tiersmod.TIERS[:tiersmod.tier_of(mode)[1] + 1]
            mine_ = {e.key: e for e in added[net]}
            names = tiersmod.ask(J.rr.lg, J.rr.need or {}, cat, mine_, allow, J.rr.need_edge)
            if not names:
                return (f"no carrier of {net} is asked more than its tier carries, or no "
                        "faster tier is allowed")
            was = snap()
            swap = {k: fkpmod.Entity(e.key, names[k], e.x, e.y, e.dir, dict(e.attrs))
                    for k, e in mine_.items() if k in names}
            told["tier"] = max(tiersmod.tier_of(n)[1] for n in names.values())
            told["n"] = len(swap)
            added[net] = riders.swap(added[net], swap)
            ents = riders.swap(ents, swap)
            how[net] = (f"{str(how.get(net, '')).split('; ladder: tier', 1)[0]}; ladder: tier "
                        f"{tiersmod.TIERS[told['tier']]} on {len(swap)} carriers")
            return lambda: restore(was)

        def held(J, el):
            """The hold a hand element stands for and what its hands lack: the hold the hand
            is at where that one is short of hands, else the first hold of its net that is
            (the cut names the first hand at capacity on the way; the hold that starves it
            may be the net's other end): -> (owner, hold, key, side, asked, laid, the context
            with the ask raised, check), or a str: why no rung acts there."""
            owner = unitroute.route_net_of(el.node[0])
            bad = fixed(owner)
            if bad:
                return bad
            if len(fkpmod.net_names(owner) or [owner]) > 1:
                return f"{owner} is a lane pair: its hands are sized by both nets (not climbed)"
            e = next((x for x in added[owner] if x.key == el.node[0]), None)
            first = hold_of(owner, e) if e is not None else []
            if not first:
                return f"{el.node[0]} stands at no machine of {owner}"
            job = js[owner]
            holds = [first] + [[h] for h in [(k, "out") for k, _r in job.sources]
                               + [(k, "in") for k, _r in job.taps] if h not in first]
            said, short, need = [], [], {}
            for hold in holds:
                key, side = hold[-1]
                hs = hands_at(owner, key, side)
                asked = sum(J.rr.asked((h.key, "")) for h in hs)
                if not hs or not asked < INF_RATE:
                    asked = ctx.need.get((owner, key, side), 0.0)
                laid = cap_at(owner, key, side)
                if not asked < INF_RATE or asked <= laid * (1 + 1e-6) + 1e-9:
                    said.append(f"{key}'s {len(hs)} hands of {owner} carry {laid:.2f}/s and "
                                f"the design asks {asked:.2f}/s of them")
                    continue
                short.append((hold, key, side, asked, laid))
                need.update({(owner, k, sd): asked for k, sd in hold})
            if not short:
                return "; ".join(said[:3]) + ": one more hand would carry nothing more"
            # every hold of the net that is short of hands is asked at once (a net with one
            # hand too few at each end gains nothing from the one end alone)
            hold, key, side, asked, laid = short[0]

            def check():
                for _h, k, sd, ask, was in short:
                    if cap_at(owner, k, sd) > was + 1e-6:
                        return None
                return "no more hands fit at " + ", ".join(
                    f"{k} ({cap_at(owner, k, sd):.2f}/s laid, {ask:.2f} asked)"
                    for _h, k, sd, ask, _w in short)
            return owner, hold, key, side, asked, laid, ctx.asking(need), check

        def acts(J, s, el, rung):
            Try, Delta = laddermod.Try, lanejob.Delta
            owner = unitroute.route_net_of(el.node[0])
            if rung == 1:
                got = held(J, el)
                if isinstance(got, str):
                    return got
                owner, hold, key, side, asked, laid, cx, check = got
                what = f"{key} asks {asked:.2f}/s of its hands ({laid:.2f} laid): "
                tries = [Try(owner, what + "laid again for what the judge asks of every hold, "
                             "both rows of hands priced",
                             lambda: again(owner, Delta(far_last=False), cx, check=check)),
                         Try(owner, what + "grown over what stands",
                             lambda: grow(owner, Delta(far_last=False), cx, check))]
                if len(hold) == 2:
                    # a hand between two machines: no more fit on the face they share; the
                    # rest goes by a belt leg between their other sides (``LaneJob.legs``)
                    def with_leg():
                        got = again(owner, Delta(far_last=False, legs=True), cx, check=check)
                        return ("no belt leg routes beside them on the ground as it stands"
                                if got == "the search lays the same route" else got)
                    tries.insert(1, Try(owner, f"laid again with a belt leg from "
                                        f"{hold[0][0]} to {key} beside the hands between them",
                                        with_leg))
                if len(hold) == 1:
                    opts = _end_options(cat, owner, key, side, rect_of[key], ctx=cx)[0]
                    for o in opts[:CLIMB_FORCED]:
                        tries.append(Try(owner, f"laid again with {_hands_text(o.hands)} forced "
                                         f"at {key}",
                                         lambda o=o: again(owner, Delta(forced={key: o},
                                                                        far_last=False),
                                                           cx, check=check)))
                return tries
            if rung == 2:
                bad = fixed(owner)
                if bad:
                    return bad
                return [Try(owner, "laid again with every driver's drops kept off a lane "
                            "with no room", lambda: again(owner, Delta(spread=True)))]
            if rung == 3:
                tries = []
                bad = fixed(owner)
                if el.kind == "hand" and not bad:
                    got = held(J, el)
                    if not isinstance(got, str) and len(got[1]) == 1:
                        owner, hold, key, side, asked, laid, cx, check = got
                        tries.append(Try(owner, f"a splitter's branch to more hands at {key}, "
                                         "judged by the unit",
                                         lambda: grow(owner, Delta(branch=True, far_last=False),
                                                      cx, check)))
                spl = [e for e in added.get(owner, ()) if cat.has_entity(e.name)
                       and cat.kind(e.name) == "splitter" and e.key not in riders.orig]
                if el.kind == "splitter":
                    spl = [e for e in spl if e.key == el.node[0]]
                elif el.tile:
                    spl.sort(key=lambda e: (abs(e.x - el.tile[0]) + abs(e.y - el.tile[1]), e.key))
                for e in spl[:1]:
                    for side_ in ("left", "right"):
                        tries.append(Try(owner, f"output priority {side_} on {e.key}",
                                         lambda k=e.key, sd=side_: prio(owner, k, sd)))
                if el.kind == "splitter" and not bad:
                    tries.append(Try(owner, "laid again with no splitter (its consumers in a "
                                     "row)", lambda: again(owner, Delta(branch=False))))
                return tries or (bad or f"{owner} has no splitter and no hold short of hands "
                                 "to branch to")
            if rung == 4:
                got = held(J, el)
                if isinstance(got, str):
                    return got
                owner, hold, key, side, asked, laid, cx, check = got
                if owner not in neg_set:
                    return f"{owner} did not negotiate (ground off, or laid first)"
                ring = {q for r_ in (1, 2) for q, _g in ls._ring(rect_of[key], r_)}
                linked = len(hold) == 2
                if linked:
                    # a hand between two machines: the belt leg for the rest runs along both
                    ring |= {q for k_, _sd in hold for r_ in (1, 2)
                             for q, _g in ls._ring(rect_of[k_], r_)}
                holders = sorted({unitroute.route_net_of(e.key) for e in ents
                                  if e.key.startswith("~") and fkpmod.tiles_of(cat, e) & ring}
                                 - {owner, None})
                holders = [h for h in holders if h in neg_set and not fixed(h)]
                if not holders:
                    return (f"no other net of the unit that negotiated stands on {key}'s "
                            "ring tiles")
                return [Try(owner, f"{key}'s ring tiles priced for {', '.join(holders)}; they "
                            f"and {owner} negotiate again"
                            + (f", {owner} with a belt leg from {hold[0][0]} beside the hands "
                               "between the two" if linked else ""),
                            lambda: renegotiate(owner, holders, ring, cx, check, legs=linked))]
            if rung in (5, 6):
                bad = fixed(owner)
                if not bad and (owner not in flat.nets
                                or len(fkpmod.net_names(owner) or [owner]) > 1):
                    bad = f"{owner} is a lane pair (not widened)"
                if bad:
                    return bad
                lad = ctx.ladder_of(owner)
                told = {}
                if rung == 5:
                    return [Try(owner, "a second belt: runs added from the source side of "
                                "what binds to its sink side",
                                lambda: widen(owner, lad.width.mode, told),
                                # in lanes, as the ``width`` word counts them (4: two belts)
                                lambda: "width "
                                f"{2 * max(2, math.ceil(told.get('belts', 0) - 1e-6))}")]
                from . import tiers as tiersmod
                return [Try(owner, "a faster tier on the carriers the design asks more of "
                            "than they carry", lambda: faster(J, owner, lad.tier.mode, told),
                            lambda: f"tier {tiersmod.TIERS[told.get('tier', 0)]}")]
            return f"no move for rung {rung}"

        def keep(net, rung, what):
            how[net] = (f"{str(how.get(net, '')).split('; ladder rung', 1)[0]}; ladder rung "
                        f"{rung}: {what}")

        def frozen(s, el):
            """(reason, why) for a row the climb leaves as it stands (Rory 12-07: caveats
            stated, not built): the net of the element that binds (the one a climb would lay
            again) rides another net's belt or is ridden; or it is kept as laid (pinned, held:
            the designer's to lay again). None: climb it."""
            n = unitroute.route_net_of(el.node[0])
            if n is not None:
                if n in riders.rides:
                    return "router", (f"{n} rides {', '.join(sorted(riders.rides[n].hosts))}'s "
                                      "belt: a net that rides another net's belt is not "
                                      "climbed")
                if ridden(n):
                    return "router", (f"other nets ride {n}'s belt: a net that is ridden is not "
                                      "climbed")
                if n in kept or str(how.get(n, "")).startswith(("held", "laid as ")):
                    return "design", (f"{n} is kept as laid: not re-sized in place (fk build "
                                      f"--reroute {n} lays it again)")
            return None

        start = snap()
        try:
            _j, shorts, _kept = laddermod.climb(judge, acts, ctx.ladder_of, lad_u.effort, keep,
                                                climb_log, would=lad_u.would, frozen=frozen)
        except Exception as exc:            # noqa: BLE001 - the unit stands as it was routed
            restore(start)
            climb_notes.append(f"ladder    {u or 'the top level'}: not climbed "
                               f"({type(exc).__name__}: {str(exc)[:160]})")
            return
        unit_shorts[u] = shorts

    def route_once(order, unit, done=()):
        """3.0: lay compile unit ``unit``'s ``order`` (net names and ribbon keys) once each, in
        order (``done``: the ones laid already, ``lay_lead``); a net that failed gets one
        promoting search (the finish, W10: the group try, the failed net laid again with the
        nets in its way in new orders on a clock, is gone: the nets of a unit negotiate for
        the ground before any is laid). -> passes (1 or 2)."""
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
            if net in done:
                continue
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
        if js[n].skip is not None or n in have or n in manual or n in abut or n in left:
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
    def unit_rank(u):
        return (-(u.count("/") + 1) if u else 1, u)
    units = sorted(set(unit_keys) | set(own_all), key=unit_rank)
    gidx = _Buckets(ents)            # 2.1.33: the ground by place, for the per-unit reads
    order, passes = [], 1
    # 3.1: the one compile store (fkcore.compiled); a path names the game folder's
    if isinstance(store, str):
        store = compiledmod.Store(store)
    from . import fluid_route as fluidmod
    settings = (tuple(ctx.hands), tuple(ctx.ug_tiers or ()), tuple(ctx.pipe)) \
        + ((price_part(ctx=ctx),) if price_part(ctx=ctx) else ()) \
        + ((("hand size",) + tuple(ctx.hand_size),) if tuple(ctx.hand_size) != (1, 1) else ()) \
        + ((("pinned", ctx.pinned),) if ctx.pinned else ())
    # (review, store and keys: the force's hand sizes and the pinned hand are what the
    # climb's judge counts a hand at, ``climb_unit``; the defaults are not named)
    twins, compiled, reused, keys_of, cinfo = {}, {}, {}, {}, {}
    pressure = {}                # R2: unit -> the negotiation's history (the units that negotiated)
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
                           (limit, budget) + ((stand,) if stand else ())
                           + _search_part(net, ctx=ctx), whole=True, ctx=ctx)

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
    if any(j.parts or j.wide or j.pin for j in js.values()):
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
            if j is None or not (j.parts or j.wide or j.pin):
                continue
            for part in j.parts or (j,):
                for t, h in part.starts:
                    back = (int(t[0]) - _DX[h], int(t[1]) - _DY[h])
                    v = feed_at.get(back)
                    if v is not None and v != u and v in sealed:
                        part.feeds[back] = feeds_of(v).get(back, {})

    def settle_hull(u):
        """SPEC U1: unit ``u`` has landed: its hull is what stands of it now
        (``hull.laid_hull``), and the nets after it (its parent's) keep out of that, not of its
        claim. A unit with a failed net keeps its claim."""
        if not u or u not in sealed or u not in owned \
                or any(n in failed for n in own_all.get(u, ())):
            return
        own = hullmod.laid_hull(flat, lay, cat, u, ents, sealed)
        if own is None or not own:
            return
        hres.built[u] = own
        shape = frame_shape_of(flat, lay, u, cat)
        old, mine = owned[u], shape.tiles()
        owned[u] = mine
        owned_rect[u] = shape.box
        if shape.is_box:
            owned_shape.pop(u, None)
        else:
            owned_shape[u] = shape
        frames.update(mine)
        for t in old - mine:
            bx, by = t[0] // 64, t[1] // 64
            if not any(t in owned[p] for p in rect_at.get((bx, by), ()) if p != u):
                frames.discard(t)
        frames_of_unit.clear()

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
            kparts = None if u in partial else \
                unit_parts(flat, lay, cat, js, u, sealed, allmine, gidx, terrain,
                           child_keys, seeds, settings, ctx=ctx)
            rpart = _region_part(region_of, allmine, sealed[u], lay.insts[u].rot) \
                if kparts is not None else []
            if kparts is not None and any(js[n].fluid for n in allmine):
                # SPEC U1: a unit's pipes are searched in its frame, but what stands past the
                # frame's edge decides where they may go: no pipe beside another net's pipe,
                # and a pipe-to-ground pairs with the first one facing it on its line. Until
                # now that was no part of the key, and a twin took routes a search of its own
                # would not have laid (plastic-cell: line/2 laid as line/1, 12 pipes where its
                # own search lays 9). The fluid carriers that touch the frame from outside,
                # and the pipe-to-ground ends within reach on a line through it, are in the key.
                # The carriers of the units routed after it are left out: they were not there
                # when it was routed, and a unit whose routes stand keys as a fresh one does
                fx0, fy0, fx1, fy1, _t = sealed[u]
                tf_u = _UnitTurn(sealed[u], lay.insts[u].rot)
                ring = []
                for e in gidx.near(fx0 - 11, fy0 - 11, fx1 + 11, fy1 + 11):
                    if fx0 <= e.x < fx1 and fy0 <= e.y < fy1 or not e.owner.startswith("~") \
                            or cat.kind(e.name) not in fluidmod._CARRIERS \
                            or unit_rank(_unit(e.owner[1:], sealed)) > unit_rank(u):
                        continue
                    inx, iny = fx0 <= e.x < fx1, fy0 <= e.y < fy1
                    if cat.kind(e.name) == "pipe-to-ground":
                        near = (inx and fy0 - 11 <= e.y < fy1 + 11) \
                            or (iny and fx0 - 11 <= e.x < fx1 + 11)
                    else:
                        near = fx0 - 1 <= e.x < fx1 + 1 and fy0 - 1 <= e.y < fy1 + 1 \
                            and (inx or iny)
                    if near:
                        ring.append((e.name,) + tf_u.point(e.x, e.y)
                                    + (tf_u.d16(e.dir) if e.dir is not None else -1,))
                if ring:
                    kparts = kparts + [("fluid ring", sorted(ring))]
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
                                          terrain):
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
                    # review (store and keys): what the climb found comes with the routes,
                    # from the twin's build or the store's entry
                    if src == "the compiled store":
                        took = store.climb(cinfo[u]["module"], ckey)
                        tails = {_moved_name(n, _REL, u): t
                                 for n, t in (took.get("how") or {}).items()}
                        took = _shorts_moved(took.get("shorts") or (), _REL, u)
                    else:
                        tails = {n: _ladder_tail(how.get(_moved_name(n, u, src)))
                                 for n in lay_now}
                        took = _shorts_moved(unit_shorts.get(src, ()), src, u)
                    if took:
                        unit_shorts[u] = took
                    for net in lay_now:
                        added[net] = take[net]
                        how[net] = (f"laid as {src} laid it (compiled once, PLAN-3.0 §4)"
                                    + tails.get(net, ""))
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
                    settle_hull(u)
                    continue
        if ckey is not None and not lay_now:
            # 3.1.4: nothing of it is laid this run: its routes stand, and it is compiled as it
            # stands (a twin takes them; a build after the store was lost writes it again)
            twins.setdefault(ckey, u)
            compiled[u] = ckey
            cinfo[u]["from"] = "standing"
            settle_hull(u)
            continue
        t_level = time.monotonic()
        ring_cache.clear()
        link_cache.clear()
        # the finish, W10: the nets that cannot move (machine-to-machine hands and nothing
        # else, ``stuck``) come first in the unit's order, the rest as before: they lay no
        # belt, and the tiles their hands stand on are then ground the others see (hard to a
        # net laid in order, priced in a negotiated round). The claim pre-pass kept those
        # tiles for them before any net was laid
        keys = unit_keys.get(u, [])
        keys = [n for n in keys if n not in ribs and stuck(n)] + \
            [n for n in keys if n in ribs or not stuck(n)]
        keys = _feed_order(js, ranked(keys))   # 53-lanetrace
        if feed_at:
            mark_feeds(u, keys)
        # the unit's ribbons and seeded nets first, on hard ground; then its other nets
        # negotiate for the ground that is left (``Ladder.ground``; "off": each net once, in
        # order, on what the nets before it left), and each negotiated route is laid when its
        # net comes up
        lead = [n for n in keys if n in ribs or n in seeds]
        keys = lead + [n for n in keys if n not in ribs and n not in seeds]
        asking[:] = [m for n in keys for m in
                     (ribs[n].nets if n in ribs else fkpmod.net_names(n))]
        lay_lead(lead)
        plain = [n for n in keys[len(lead):] if not (memo.get(n) and not _named(n, fresh))
                 and ctx.ladder_of(n).ground.mode != "off"] \
            if ctx.ladder_of(u or None).ground.mode != "off" else []
        swaps_before = len(swaps)
        if plain:
            state = negotiate_unit(plain, list(ents))
            proposed.update({n: (laid, state.how.get(n, ""), state.rides.get(n))
                             for n, laid in state.routes.items()})
            # a net the negotiation found no route for is searched after the routes it did
            # find are laid (the finish, W12: searched at its turn in the order it took the
            # ground of the proposed routes after it, and those nets failed with it)
            lost = [n for n in plain if n not in state.routes]
            keys = [n for n in keys if n not in lost] + lost
            # a host is laid before its riders
            for n in [n for n in keys if n in state.rides]:
                after = [keys.index(h) for h in state.rides[n].hosts if h in keys]
                if after and max(after) > keys.index(n):
                    keys.remove(n)
                    keys.insert(max(after), n)
            hist, pres, rounds = state.record()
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
        u_order, u_passes = keys, route_once(keys, u, set(lead))
        proposed.clear()
        del strangers[:]
        # the finish, W13: the climb, on the unit as it is laid (before its pipes: a net laid
        # again must not meet them); a twin and the store take the routes it leaves
        if len(swaps) == swaps_before:
            t_climb = time.perf_counter()
            climb_unit(u, [n for n in mine if n not in rib_of], plain)
            climb_time[0] += time.perf_counter() - t_climb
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
        settle_hull(u)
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
            (ribs, rib_of, rib_lines, net_frames, joints), riders, region_of, ctx=ctx)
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
                        and n not in added and n not in failed and n not in left)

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
        elif net in left:
            lines.append(f"left      {net}: not asked of this call (route_unit, route_net)")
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
        # the finish, W14: a net the width rung widened (``climb_unit``) gets its MAXFLOW line
        if net in added and net in todo and net in flat.nets \
                and "; ladder rung 5" in str(how.get(net, "")):
            from . import m2m as m2mmod
            spec = m2mmod.spec_of(flat, cat, flat.nets[net], js[net], _lane_cap(cat))
            text, why = m2mmod.report(cat, js[net], spec, added[net],
                                      list(new.entities.values()))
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
                    lay.insts[u].rot, inputs,
                    {"shorts": _shorts_moved(unit_shorts.get(u, ()), u, _REL),
                     "how": {_moved_name(n, u, _REL): t for n in own_all[u]
                             for t in [_ladder_tail(how.get(n))] if t}})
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
    lines += seal_checks(flat, new, cat)
    lines += port_checks(flat, new, cat)
    lines += _filter_loads(flat, new, cat)
    # 43-hierarchy: a net laid with no carrier (a stored route of nothing) is a pass-through in
    # the summary too: nothing was searched or laid, and nothing will pin it
    through = set(abut) | {n for n in added if not added[n] and n not in failed}
    # the finish, W11: one ``shared`` line per stretch of another net's belt a net rides, and
    # per hand it shares
    rides = {}
    for net in sorted(riders.rides, key=fkpmod.natural_key):
        ride = riders.rides[net]
        if net not in added or net in failed:
            continue
        hosts = sorted(h for h in ride.hosts if h in added or h in have or h in kept)
        if hosts:
            rides[net] = hosts
        for who, tiles in ride.stretches():
            a, b = tiles[0], tiles[-1]
            lines.append(f"shared    {net}: "
                         + (f"rides {who}'s belt" if who in js else
                            f"joins {who}'s own belt of it from the side")
                         + f", {len(tiles)} tile"
                         f"{'s' if len(tiles) != 1 else ''} ({a[0]},{a[1]}"
                         + (f" to {b[0]},{b[1]}" if b != a else "") + ")")
        for key in sorted({k for _t, k in ride.lent} | {k for _o, k in ride.hands},
                          key=fkpmod.natural_key):
            lines.append(f"shared    {net}: {key} carries it too (one hand, "
                         f"{unitroute.route_net_of(key) or 'the layout'}'s)")
    # the finish, W13: what the climbs left short, a line a root (the rows that only follow
    # from another are in ``Routed.shorts``), and why a unit was not climbed
    from . import flowcut as flowcutmod
    shorts = [s_ for u_ in units for s_ in unit_shorts.get(u_, ())]
    for s_ in shorts:
        if not s_.follows and not s_.via and s_.net not in failed:
            lines.append(f"short     {flowcutmod.line(s_.stopped())}")
    lines += climb_notes
    accepted = {}
    for s_ in shorts:
        if s_.reason == "accepted" and s_.net not in failed:
            accepted.setdefault(s_.net, []).append(
                f"{s_.item} {s_.got:.2f}/{s_.asked:.2f}: {s_.stop}")
    return Routed(new, lines, sorted(set(added) | abut), failed, kept, passes, patched, again,
                  short, known, cinfo, sorted(through), pressure, levels, rides=rides,
                  shorts=shorts, climbs=list(climb_log), climb_secs=climb_time[0],
                  judge_secs=climb_time[1],
                  accepted={n: "; ".join(t) for n, t in accepted.items()},
                  left=sorted(left, key=fkpmod.natural_key))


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
    ``ribbons``: the ribbons, net -> ribbon, their report lines, net_frames, joints) is
    re-routed with its whole ribbon, or the whole ribbon is refused.

    ``rode``: the nets that rode on another net's hand (Rory 11-11). One the judge finds apart
    (that hand went: its net was refused, or laid again with a hand of its own) is routed again
    as a net of its own, which lays its own hand; any other net found apart with no tile at
    fault is refused, as before."""
    avoid, soft_kept = {}, set()
    ribs, rib_of, rib_lines, net_frames, joints = ribbons or ({}, {}, {}, None, ())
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
            rider, ride_was = net in rode, getattr(rode, "rides", {}).get(net)
            if hasattr(rode, "take"):
                # what it rode carries it no longer (the finish, W11)
                back = {k: e for k, e in rode.take(net).items() if k in new.entities}
                for k, e in back.items():
                    new.entities[k] = e
                for o in {unitroute.route_net_of(k) for k in back}:
                    if o in added:
                        added[o] = rode.swap(added[o], back)
            if round_ == _REPAIRS or (not tiles and not rider):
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
                if ride_was is not None:
                    back = rode.put(net, ride_was, new.entities.get)
                    for k, e in back.items():
                        new.entities[k] = e
                    for o in {unitroute.route_net_of(k) for k in back}:
                        if o in added:
                            added[o] = rode.swap(added[o], back)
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

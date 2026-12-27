"""fkcore.route: the router chunk (CORE-V1.md §9): a factory's nets -> keyed route carriers.

Input: the flat netlist, the factory layout (its fragments placed, each role with an attach
point) and the catalog. For every net that has no carriers of its own yet, the router places the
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
or many, one consumer or many, a belt end or a machine: the same job. Until 5.0 a net was placed
by v4's tile-state tree (forward or reversed) or by a hub of two trees; the finish (W16) took
those engines, their switch and their fallbacks out, so a net the lane search cannot place fails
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
into a furnace or a chest) feeds it straight: nothing to place (``NetJob.direct``). Two machines
an inserter apart are linked by hands alone (``lanesearch.hand_link``). A net is placed as wide as
its own line's ``width N`` says.

Two nets that share a belt (``lanes A | B``, 2.0) are one job, ``A|B`` (``NetJob.parts``): the
lane search carries each net on its own lane, and ``fkcore.pairs`` joins two nets that arrive
on belts of their own.

A **fluid net** (every item a fluid) is not a belt job: it goes to the fluid plug-in,
``fkcore.fluid_route.route(flat, lay, cat, nets, blocked, box, limit, budget) -> (added, how,
failed)``
(``{net: [Entity]}``, ``{net: report text}``, ``{net: reason}``), called after the belt nets
with the belts already placed. Its job carries the plug-in's ``reserved`` tiles (its machines'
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

The nets of a unit are negotiated (``fkcore.unitroute``): each is placed seeing the others' tiles
at a price, and the ones that still clash are placed again. ``fkcore.connect`` is the judge: a
routed layout is done when every net is connected with no SPILL. The router runs it on its own
result: a net whose route leaks or does not connect is refused immediately as a search defect
with the judge's line (leaks are never silently retried around). A route is placed under the
designer's settings as written (``fkcore.routesettings``); nothing escalates on its own (12-08).

**A recompile patches what stands** (2.0, Rory 2026-10-21: "Pin what stands and make patch changes
rather than regenerating the base"). ``route --only stale`` hands the router, as ``patch``, the
committed route of every net none of whose ends moved. The judge reads it against the netlist as
it is now, not by the net's name: a route that joins every driver to every consumer, leaks
nowhere and has no carrier that serves no end stands as it is. Any other keeps what still serves,
loses a dropped end's branch, and gets one branch per new end from the router's own search: a new
consumer off where every standing driver reaches it (a dead-end belt extended, a splitter in
place of a straight belt, an inserter off a belt), a new driver into where it reaches every
consumer (side-loaded onto a belt, into the back of a belt nothing feeds, an inserter onto one).
A lane pair is patched by its two nets, each new driver on its own lane (2.0.2). A patch that
can't be placed or that the judge refuses is routed again as a whole, with the reason.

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
from dataclasses import dataclass, field, replace as _replace

from fk.facts import arms as armsmod
from fk.facts import catalog as catalogmod
from . import compiled as compiledmod
from . import connect as connectmod
from fk.facts import facts as factsmod
from . import rows as fkpmod
from . import hull as hullmod
from . import steiner as steinermod
from .expand import port_edges, record_misfit
from .rows import claim_shape_of, frame_shape_of
from .steiner import Grid
from .routesettings import RouteCtx
from . import unitroute
from . import handopts as handoptsmod

__all__ = ["NetJob", "Routed", "jobs", "route_layout", "fluid_nets"]

_H = {0: 0, 4: 1, 8: 2, 12: 3}
_DX = (0, 1, 0, -1)
_DY = (-1, 0, 1, 0)
_BELT_KINDS = frozenset({"transport-belt", "underground-belt", "splitter"})
#: each inserter's reach (4.0.10: the game's, ``facts.json`` ``reach``; the hand-written table
#: before it had no bulk or stack inserter, so ``--hand bulk-inserter`` was refused)
_REACH = {"fast-inserter": 1, "inserter": 1, "burner-inserter": 1, "long-handed-inserter": 2,
          **factsmod.inserter_reach()}
_NEAR = 12         # tiles around a net's own ends it is searched in first (2.0.45)
#: What a fluid net that failed the first pass gets for passes in another order
#: (``fluid_route.Pass.lay``; the make script's ``route --group-budget S``): counted in net
#: searches, ``fluid_route.SEARCHES_A_SECOND`` for each unit, never on a clock (SPEC U4). The finish, W10:
#: the belts' group try (GROUP_BUDGET, GROUP_MAX, GROUP_MARGIN: a failed net placed again with the
#: nets in its way, in new orders, on a clock) is gone; a unit's belt nets negotiate for the
#: ground (``fkcore.unitroute``), and nothing in a unit's belt routing reads a clock
FLUID_BUDGET = 3.0
#: 3.0: a net that failed is not searched again while its ends and the ground it was searched on
#: stand as they did (``route --again NET`` tries it); the 20261030-2352 world's six nets that
#: never route cost 5-10 s each in every compile. The key holds the toolkit's code
#: (``stepstore.code_key``), so a net that failed is searched again after any change to the router.
#: 2 (review, store and keys): the key holds what the net is searched under (``_search_part``)
MEMO_VERSION = 2
#: 4.0.17 ``route --cost belt=2,ug=8,split=5``: the prices the search weighs a route by, placed over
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
#: two chests; naming it turns the move on), ``chest`` a hold tile placed as a chest. An item's
#: name prices every key it is placed under (``PRICE_ITEMS``); ``belts=N`` every belt item at N
#: times its default.
PRICE_KEYS = ("belt", "turn", "ug", "split", "tap", "long_tap", "carry", "long_carry", "chest")
PRICE_ITEMS = {"transport-belt": ("belt",), "underground-belt": ("ug",), "splitter": ("split",),
               "inserter": ("tap", "carry"), "fast-inserter": ("tap", "carry"),
               "long-handed-inserter": ("long_tap", "long_carry"), "wooden-chest": ("chest",),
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
    anchors: dict = field(default_factory=dict)    # "<inst>.<role>" -> what the route is placed to
    parts: tuple = ()                              # two nets on one belt: (A, B, both) jobs
    straight: bool = False                         # a stack cell's net: a straight run first
    wide: bool = False                             # 2.0.54: one net on both lanes (its parts)
    pin: str | None = None                         # 2.0.54: the lane it ends on (L or R)
    drv: list = field(default_factory=list)        # [(start or source, instance path)]
    rates: dict = field(default_factory=dict)      # 4.0: {source key | start tile: items/s} a wide net's drivers put on
    start_lane: dict = field(default_factory=dict)  # 5.0.2: {(start tile, heading): "L" | "R"}: a plain net's start at a paired port, its items on that lane alone (the other lane another net's, which goes no further)
    # {goal: the pair's NetJob} the goals of ``goal_lane`` at an in-port of one item into a
    # lane pair's net (``_shared_port_lane``): the lane is asked only where the pair's route
    # took the port's item on that lane alone (``NetJob.port_lanes``, its other net sharing
    # the belt from the port on), first, and the net on any lane where that routes nothing
    goal_lane_soft: dict = field(default_factory=dict)
    # a lane pair: its route took its one-item in-ports' items on the pair's lane alone
    # (``lanejob._lanes``' first tier), so the nets feeding those ports are asked that lane
    port_lanes: bool = False
    goal_lane: dict = field(default_factory=dict)  # 5.0.2: {(goal tile, heading): "L" | "R"}: a plain net's end at a paired port, on the lane the port declares its items on
    # pass 38: {(goal tile, heading)} the ends of a lane-held net (``pin``) at a belt whose
    # other lane another net brings: the other lane is that net's (FOREIGN) or empty, never this
    # net's (``fk.router.lanes.shared_ends``)
    shared_goals: set = field(default_factory=set)
    # {goal tile: items/s} what each belt end asks, where the design works it out: a host's lane
    # is boarded only where it carries what the ends past it ask (``unitroute.HostView``)
    goal_flow: dict = field(default_factory=dict)
    goal_key: dict = field(default_factory=dict)   # {(goal tile, heading): the belt end's key}
    alone: dict = field(default_factory=dict)      # 4.0.5: a pair's {(goal tile, heading): "l" | "r"}: an end that takes one net's item alone
    # {(goal tile, heading): "L" | "R"}: an ``alone`` end that is one lane of its belt
    alone_lane: dict = field(default_factory=dict)
    drops: dict = field(default_factory=dict)      # 3.0: {source key: tile} a drill drops onto
    # 5.0 review: a `balance` net (fkcore.balance): its consumers along one belt, no splitter.
    # A consumer before a splitter sees all of the flow and one after it half, and the search
    # has no flow model to keep every hand after the split (as a wide net's, LaneJob.rates)
    even: bool = False
    # exp10: `net NAME any:` (``elaborate.Net.any``): each driver reaches a consumer and each
    # consumer is reached, not every driver every consumer (``lanesearch.LaneJob.any_ids``)
    any: bool = False
    direct: list = field(default_factory=list)     # 3.0: [(driver, consumer)] dropped straight in
    # 53-lanetrace: the items the netlist gives the net (its lane's goal: a lane of it holds
    # these and nothing else); not part of the signature
    items: tuple = ()
    feeds: dict = field(default_factory=dict)   # 53-lanetrace: {tile: {"L", "R": items}} a
    #                                          sealed unit's out-port puts on the belt there
    # Rory 11-11: {(driver, consumer): net} the pairs another net's hand (placed this run, or
    # standing) already joins (``unitroute.hands_of``): the net rides on it instead of placing its own; not
    # part of the signature
    shared: dict = field(default_factory=dict)
    # what the search of the net said of the route it placed (``_route_one`` sets both anew): the
    # consumers the route leaves short, and its notes. Empty on a net no search of this run
    # touched (kept, skipped, left to the player, failed before a search). Not part of the
    # signature
    short: list = field(default_factory=list, compare=False)
    notes: list = field(default_factory=list, compare=False)

    def ends(self):
        return [t for t, _h in self.starts] + [t for t, _h in self.goals] + list(self.reserved) \
            + sorted(set(self.drops.values()))

    def signature(self):
        """Everything a route of this net is placed to: per role, its start or goal tiles with their
        headings and the tiles of the machines it inserts into or picks from; and the reserved
        tiles. A committed fluid route is kept (``route --only stale``) only while this is the
        same: a chest moved one tile changes no belt end, only its machine's tiles (1.2, the 0534
        run). A belt route is kept or patched while no end moved (``moved_ends``)."""
        return (tuple(sorted((o, tuple(sorted(a))) for o, a in self.anchors.items())),
                tuple(sorted(self.reserved)))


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
    patched: dict = field(default_factory=dict)    # net -> what its patch placed and kept
    again: dict = field(default_factory=dict)      # net -> why its committed route was not kept
    memo: dict = field(default_factory=dict)       # 3.0: net -> {key, why} of a net that failed
    #: 3.1, the compile store: sealed unit -> {module, key, nets (its own, in order), from
    #: ("routed", "twin <unit>", "store", or None: not keyed), stored (1 when this run wrote it),
    #: refused (names the force can't build in the stored entry, which was not taken)}
    compiled: dict = field(default_factory=dict)
    #: 3.1.5: the nets of ``routed`` that place nothing (two ports that meet on one edge, a drill
    #: dropping straight into its consumer): counted apart from the nets searched, so a compile's
    #: summary says what it searched (a stack base's 584 pass-through nets read as "584 routed")
    passthrough: list = field(default_factory=list)
    #: PLAN-ORGANIC R2: the negotiation's history per unit that negotiated, unit path ('' the
    #: top level) -> {module, key, frame [w, h], rounds, pres, tiles [[x, y, hist], ...] relative to
    #: the unit's unturned frame}; ``fk layout --from`` seeds its price field from it
    pressure: dict = field(default_factory=dict)
    #: PLAN-ORGANIC D5: what each level searched this compile, unit path ('' the top level) ->
    #: {nets: [the nets placed this run at that level], took: seconds}; a unit placed from the store
    #: or as a twin searched nothing and is not here. fkcore.routestep's `level` lines read it
    levels: dict = field(default_factory=dict)
    #: 5.0: the inserter sizing this compile routed with, {"need": ctx.need,
    #: "hand": ctx.hand_rate} (the compile's ``RouteCtx`` is gone on return: read it here)
    sizing: dict = field(default_factory=dict)
    #: the finish, W11: net -> the nets whose carriers its route rides (a belt's free lane, a
    #: shared hand), sorted; the net file's ``rides:`` and ``fk status``'s dependency line
    rides: dict = field(default_factory=dict)
    #: SPEC B9: the nets a call for one unit or one net (``only``) left as they were, sorted
    left: list = field(default_factory=list)
    #: N2 (pass 43): net -> the size of the balancer its wide route was placed with (``widebal``)
    balancers: dict = field(default_factory=dict)


class _Dressing:
    """The carriers of this compile that carry a rider (the finish, W11): a host belt's ``net=``
    names the rider on the lane it rides, a shared hand's names both nets
    (``unitroute.with_rider``). ``rides`` {rider: its ``unitroute.Ride``}; ``orig`` {key: the
    carrier as its own net placed it}; ``by`` {key: {rider: lanes or None}}. ``put`` and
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
    """{net: NetJob} from the ends of every net, each a named machine of a Literal (a fluid net:
    flagged only).
    ``ctx``: the route's settings (``route_ctx``); none: the defaults (a caller outside a
    compile)."""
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
    # every instance an end belongs to is a Literal of its machines: its ends are named machines
    # (``_literal_ends``)
    _literal_ends(flat, lay, cat, out, fluids)
    _drill_drops(lay, cat, out)
    for net, job in out.items():
        if net in flat.nets:
            job.items = tuple(flat.nets[net].items)
            job.any = bool(getattr(flat.nets[net], "any", False))
    if getattr(flat, "pairs", None):
        from . import pairs
        pairs.merge(flat, out)
        for job in out.values():
            if job.goal_lane_soft:
                job.goal_lane_soft = {g: out.get(k) for g, k in job.goal_lane_soft.items()}
    _lane_asks(flat, cat, out)
    # P2, N2 (pass 61): one lane of the tier each net is placed at (``NetSpec.lane_cap``), for the
    # search's lane counts (``_lane_cap``); a lane pair's belt at the faster of its two (retier)
    caps = {n: fn.lane_cap for n, fn in flat.nets.items() if getattr(fn, "lane_cap", None)}
    for key in list(getattr(flat, "pairs", None) or {}):
        got = [caps.get(m) for m in fkpmod.net_names(key) or ()]
        if got and all(got):
            caps[key] = max(got)
    ctx.lane_caps = caps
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
    return cat.drop_cell(e.name, e.cell, _heading(e) * 4)


class _Drop(tuple):
    """A drop tile; ``hand``: an inserter may take the output instead (a recycler); ``m``: the
    heading (0-3) the machine drops towards, or None (read off the tile's place beside it)."""
    hand = False
    m = None


def _drill_drops(lay, cat, out):
    """3.0: every machine driver with a drop tile (a drill, a recycler) puts its output down
    there, no inserter. One whose drop tile lies in a consumer of its net feeds that consumer
    straight (a drill into a furnace or a chest): nothing to place between them. A recycler whose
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
            if taken is None:
                taken = {u: k for k, x in lay.entities.items() for u in fkpmod.tiles_of(cat, x)}
            under = taken.get(t)
            if under is not None and under != key:
                if hand:
                    continue
                if cat.kind(lay.entities[under].name) not in ("transport-belt", "underground-belt",
                                                              "splitter", "loader", "linked-belt"):
                    # left to the search, this is reported as a "search defect"
                    job.skip = (f"drop: {key}'s drop tile {t[0]},{t[1]} is under {under}, which "
                                f"takes nothing from this net: move one of them")
                    break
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
    free tile. Only named machines: the rest of a Literal is placed by hand, its own carriers."""
    for path, names in sorted(getattr(flat, "literal_names", {}).items()):
        if path not in lay.insts:
            continue
        for name, key in sorted(names.items()):
            m = flat.machines.get(key)
            if m is not None and m.extra.get("connector"):
                # pass 55 (M16): an edge port is a connector: no entity stands for it
                _belt_end(flat, lay, cat, out, fluids, path, name, key)
                continue
            if key not in lay.entities:
                continue
            if m is not None and m.extra.get("belt_end"):
                _belt_end(flat, lay, cat, out, fluids, path, name, key)
                continue
            if m is not None and m.extra.get("pipe_end"):
                continue                         # a fluid port: the fluid plug-in's end
            ts = fkpmod.tiles_of(cat, lay.entities[key])
            rect = (min(t[0] for t in ts), min(t[1] for t in ts),
                    max(t[0] for t in ts) + 1, max(t[1] for t in ts) + 1)
            for side, hold in (("out", flat._out_hold), ("in", flat._in_hold)):
                for net in sorted({n for (k, _i), ns in hold.items() if k == key for n in ns}):
                    if net in fluids or (net not in flat.nets and net not in (getattr(flat, "pairs", None) or {})):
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



def _belt_end(flat, lay, cat, out, fluids, path, name, key):
    """2.1.19: a Literal's named belt on a net, as a port's edge is: a net into it ends on the tile
    behind it flowing its way, a net out of it starts on the tile in front."""
    con = flat.machines[key].extra.get("connector") if key in flat.machines else None
    if con is not None:
        # pass 55 (M16): an edge port is a connector on the boundary: the net's last belt stands
        # on the near cell pointing across the edge, or its first belt stands there fed across
        (near, far) = con
        h = next(k for k in range(4) if (far[0] + _DX[k], far[1] + _DY[k]) == tuple(near))
        tile, edge, ug = tuple(far), h, None
    else:
        e = lay.entities[key]
        h = _heading(e)
        tile = fkpmod.centre_tile(cat, e)
        edge = port_side(flat, lay, key)
        ug = flat.machines[key].extra.get("ug") if key in flat.machines else None
    for side, hold in (("out", flat._out_hold), ("in", flat._in_hold)):
        if ug is not None and edge is None and (ug == "in") == (side == "out"):
            continue      # 3.0: an underground's entry only takes, its exit only gives
        for net in sorted({n for (k, _i), ns in hold.items() if k == key for n in ns}):
            if net in fluids or (net not in flat.nets and net not in (getattr(flat, "pairs", None) or {})):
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
                    # pass 38 (F1, J1): the belt's other lane carries what goes no further
                    # (``fk.router.lanes.lane_stops``): the net holds its own lane, the route
                    # stops the other
                    ln = (getattr(flat, "start_lane", None) or {}).get((net, key))
                    if ln in ("L", "R"):
                        job.start_lane[(tuple(t), edge)] = ln
                else:
                    job.goals.append((t, (edge + 2) % 4))
                    mine.append((side, job.goals[-1]))
                    job.goal_flow[tuple(t)] = _end_flow(flat, net, key)
                    job.goal_key[(tuple(t), (edge + 2) % 4)] = key
                    if (net, key) in (getattr(flat, "shared_ends", None) or ()):
                        job.shared_goals.add((tuple(t), (edge + 2) % 4))
                    # a net whose ends name different lanes (``fk.router.lanes.end_lanes``)
                    ln = (getattr(flat, "end_lane", None) or {}).get((net, key))
                    if ln in ("L", "R"):
                        job.goal_lane[(tuple(t), (edge + 2) % 4)] = ln
            elif side == "out":
                job.starts.append(((tile[0] + _DX[h], tile[1] + _DY[h]), h))
                job.drv.append((job.starts[-1], path))
                mine.append((side, job.starts[-1]))
            else:
                job.goals.append(((tile[0] - _DX[h], tile[1] - _DY[h]), h))
                job.goal_key[job.goals[-1]] = key
                mine.append((side, job.goals[-1]))
            if owner not in job.owners:
                job.owners.append(owner)


def _end_flow(flat, net, key):
    """Items/s the design asks of ``net`` at its belt end ``key`` (0.0: not worked out)."""
    fn = flat.nets.get(net)
    return sum(r for (role, k, _i), r in (getattr(fn, "stated", None) or {}).items()
               if role == "consumer" and k == key)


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
            if t is not None:          # its own net may still place on it: it is that net's end
                out.setdefault(t, None)
    return out


class Spans(dict):
    """``_ug_spans``' tiles per axis, and ``ends``: {tile: (name, heading N E S W = 0..3, "in" |
    "out" | None)} of every underground end they were read from (a lane stop's lone exit is not
    placed where the game would link it with one of them, ``lanesearch._turned_at``)."""

    def __init__(self, *a, ends=None, **kw):
        super().__init__(*a, **kw)
        self.ends = dict(ends or {})


_EXTRA_NO_UG: frozenset = frozenset()
_EXTRA_UG_ENDS: tuple = ()


def _ug_spans(cat, ents):
    """Per axis, the tiles no new same-axis tunnel may pass under (the game would pair it wrong):
    every underground end (any tier, paired or alone; ``ug`` known or not) and the hidden tiles of
    every tunnel. A tunnel is paired as the game pairs it (2.0.77, ``connect._pair_undergrounds``):
    each end looks along its tunnel side (ahead of an entrance, behind an exit), up to its tier's
    reach; the first end of the same name on that axis decides, and one whose tunnel faces back
    links with it: an entrance and its exit, or two entrances pointing at each other (two exits
    back to back), which the game links by turning one round. An end of unknown type counts as
    either."""
    spans = Spans({0: set(), 1: set()})
    ugs = {}
    for e in ents:
        if not cat.has_entity(e.name) or cat.kind(e.name) != "underground-belt":
            continue
        h = _heading(e)
        if h is None:
            continue
        t = fkpmod.centre_tile(cat, e)
        ugs[t] = (e, h)
        spans[h % 2].add(t)
        spans.ends[t] = (e.name, h, e.attrs.get("ug"))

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
    if _EXTRA_NO_UG:
        spans[0] |= _EXTRA_NO_UG
        spans[1] |= _EXTRA_NO_UG
    for xy, name, h, kind in _EXTRA_UG_ENDS:
        spans[h % 2].add(xy)
        spans.ends[xy] = (name, h, kind)
    return spans


def _ent_ground(cat, e):
    """(tiles, front tiles, hand tiles, hand owner is the net) of one entity: what it stands on,
    what its belt points into (``_belt_fronts``), what its hand picks from or drops onto
    (``_hand_tiles``; a drill's drop has no net). Remembered on the catalog per entity value."""
    memo = cat.__dict__.setdefault("_route_ground_memo", {})
    key = (e.name, e.cell, e.dir, e.attrs.get("ug"))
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
    stood = set()
    for e in ents:         # as _belt_fronts and _hand_tiles: the first entity on a tile owns it
        ts, fs, hs, ins = _ent_ground(cat, e)
        blocked.update(ts)
        stood.update(ts)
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
    # pass 38 (F1, H1): a shared end another net's belt stands on stays that net's: this net
    # side-loads onto its own lane of it (a host), it places nothing there
    keep = {tuple(t) for t, _h in js[net].shared_goals} & stood
    # and the tile beside it from which the other net side-loads onto its own lane (a belt into
    # the side of a belt puts its items on the near lane, F1) is left to that net
    for t, h in js[net].shared_goals:
        ln = js[net].goal_lane.get((tuple(t), h))
        if ln in ("L", "R"):
            side = (h + 1) % 4 if ln == "L" else (h + 3) % 4
            blocked.add((t[0] + _DX[side], t[1] + _DY[side]))
    return blocked - (set(js[net].ends()) - keep)


_ENDS = [None, None]


def _ends_index(js):
    """({tile: the nets that end there}, {net: job}) for ``js``: the index of the jobs dict first
    seen, built once (2.1.33), and the jobs of ``js`` that differ from it. 46-pairbox: the pair
    router routes a trunk and each part with a copy of the dict and one or two jobs swapped in
    (``pairs._placed_lanes``, ``_side_part``), and every copy rebuilt the index over every net of
    the layout: a part route in a 6500-net flower cost ten times what it cost alone, and the group
    pass that places a tight column's pairs in another order ran out of its budget. A copy with the
    same nets and a few other jobs reads the one index with those jobs placed over it."""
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
    """53-lanetrace: ``keys`` with every pair placed after the nets that feed what it draws from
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
        """``w`` may be placed now: every feeder of it is placed, or is a waiting pair that waits on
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


def _clipped(cat, ents, frames, box):
    """``ents`` and ``frames`` near ``box`` only: a search is blocked outside its box anyway.
    Every net built its ground from every entity and frame tile of the whole layout, so a
    megabase loop of 1300 nets routed 28+ minutes where each bay alone took 20-40 s."""
    x0, y0, x1, y1 = box
    a0, b0, a1, b1 = x0 - _CLIP, y0 - _CLIP, x1 + _CLIP, y1 + _CLIP
    near = [e for e in ents for x, y in (fkpmod.centre_tile(cat, e),) if a0 <= x < a1 and b0 <= y < b1]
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
            ugs.setdefault(_heading(e) % 2, set()).add(fkpmod.centre_tile(cat, e))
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
    """The swaps ``got`` (a route placed with ``promote``'s tiles as ground) takes: [(removed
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
        tiles = {fkpmod.centre_tile(cat, x) for x in (a, m, b)}
        if tiles & taken:
            return None
        taken |= tiles
        pre = re.fullmatch(r"([lr]?)([a-z])(\d+)", a.key.rsplit("/", 1)[1])
        prefix = pre[1] if pre else ""
        new = [fkpmod.Entity(f"{a.owner}/{prefix}u", ug, a.cell, a.dir, dict(a.attrs, ug="in")),
               fkpmod.Entity(f"{a.owner}/{prefix}u", ug, b.cell, b.dir, dict(b.attrs, ug="out"))]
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
    spans = Spans({0: set(spans[0]), 1: set(spans[1])}, ends=spans.ends)
    for t, (axis, run, _ug) in promote.items():
        spans[axis] |= {fkpmod.centre_tile(cat, x) for x in run}
    free = set(promote)
    shown = [fkpmod.Entity(e.key, e.name, e.cell, e.dir, e.attrs) for e in ents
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


# -- trees ----------------------------------------------------------------------------------------
def _carriers(cat, job, tree_ents, net):
    """The tree's plan entities as keyed .fkp entities, in the tree's own order."""
    count = {"b": 0, "u": 0, "s": 0, "i": 0, "c": 0, "z": 0}
    out = []
    for p in tree_ents:
        letter = {"transport-belt": "b", "underground-belt": "u", "splitter": "s"}.get(p["name"], "i")
        if p["name"].endswith("chest"):          # 4.1: a hold tile placed as a chest
            letter = "c"
        if p.get("role") == "stub":              # ``_is_stub``: kept by a growth, serving no end
            letter = "z"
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
        out.append(fkpmod.at(cat, key, p["name"], p["cell"], int(p.get("direction") or 0), attrs))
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
#: (``build.Draft.force_now``: the last ``diff``'s out/force.json, else 1):
#: ``RouteCtx.hand_size``
#: the rungs a link may be counted in: the family's, then the bulk inserter (only where it
#: carries more than a fast one: a bulk hand above 1, which capacity research gives)
SIZING_RUNGS = ("inserter", "fast-inserter", "bulk-inserter")
#: 3.0 (Rory, 11-02: "ideally our throughput fix is more general"): what flows through each
#: machine's side of a net, {(net, machine, "in"|"out"): items/s}, and what one hand of the best
#: the force can build carries: every inserter link the router places (a tap off a belt, a drop onto
#: one, a machine straight into a machine) is sized by them (``_link_k``): ``RouteCtx.need``
#: and ``RouteCtx.hand_rate``
#: 3.0 (Bob's adjustable inserters, ``fkcore.arms``): the vectors the force may set an inserter to,
#: or None (the base game). ``_route_layout`` sets it from the compile's stock read; nothing read:
#: the pack's base set (range 1, 4 ways). Taps and direct inserters then turn corners, and reach
#: further with a short hand, before a long-handed one is placed. ``RouteCtx.arms``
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
    # link's hands stand between two machines, where only short ones are placed first
    # (``lanesearch.hand_link``), and as many as fit: no cap
    opts = handoptsmod.options(r, {"short": ctx.hand_rate}, settings=_count_settings(net, ctx=ctx))
    return max(1, opts[0].count) if opts else 1


#: 5.0 step 2.3 (PLAN-ROUTER "inserter options, searched"): the choices the options stage reads
#: (``handopts.Settings``: each inserter type, the far row, the count; a mode, a weight and
#: ``accept`` each), set by the source's and the make script's settings words
#: The far row's mode is "last": a leg is searched with the short hands first and takes a long
#: one only where no short one routes (the rule "fast ones"; ``LaneJob.far_last``). "auto"
#: prices both in one search (``long_tap`` against ``tap``), "off" places no long hand.
#: The finish, target 3: in "last" a machine one long hand serves has both priced in one
#: search as well (``lanesearch.Tap.far_now``, ``Put.far_now``), and so has a driver machine a
#: set of long hands side by side serves (two carry 2.4/s), the set placed whole or not started.
#: 5.0 step 7: they are the ``hands`` of the net's settings (``RouteCtx.settings_of(net).hands``)


def _count_settings(net=None, *, ctx):
    """``net``'s hand settings (the compile's with no net) with only their count (a link between
    two machines has one hand type)."""
    return handoptsmod.Settings(count=ctx.settings_of(net).hands.count)


def _short_rungs(cat, *, ctx):
    """The short inserters a hand may be: the one the design pinned (``route --hand inserter``:
    nothing raises those later); else every rung of ``SIZING_RUNGS`` robots can construct now when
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
    """Are the short hands placed under the names the options chose? Where the design pinned the
    hand, or ``net``'s settings price the types apart (``Settings.types``), yes. Else the types cost
    the same, the options keep the one fastest short rung, and its hands are placed as the
    route's hand (``ctx.hands``: the fast inserter, or the lowest rung of ``--hand any``), which
    the ``hands`` step then sets by what flows through each."""
    return bool(ctx.pinned or ctx.settings_of(net).hands.types)


def _end_options(cat, net, key, side, rect=None, *, ctx):
    """The hand options of machine ``key``'s end of ``net`` (``side`` "in": it takes from the
    net, "out": it puts onto it): ``handopts.options`` of the flow the design asks there
    (``ctx.need``; an end with none gets one hand of any kind), the rates and prices of
    every inserter type the force has (``_hand_rates``), and the room of the machine's two
    rings (``rect``). -> ([Option] cheapest first, rates, prices, flow), the rates and prices of
    the types no other type beats (``handopts``: of two of one reach, the one that moves as
    much for no more). No set meets the flow on the perimeter: [] (the search places what fits);
    with the count fixed by the settings, that count."""
    # a lane pair's end (``A|B``): what both its nets bring the machine (one inserter picks
    # both lanes), or put on from it
    flows = [ctx.need[(n, key, side)] for n in fkpmod.net_names(net) or [net]
             if (n, key, side) in ctx.need]
    flow = sum(flows) if flows else None
    if flow is not None and not 0 < flow < INF_RATE:
        flow = None
    hset = ctx.settings_of(net).hands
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


#: 3.9.5: the hand the design pinned for this route (``route_layout(pinned_hand=)``), or None:
#: ``RouteCtx.pinned``


def _sizing_hand(cat, *, ctx):
    """The short hand a link's inserters are counted in (3.9.5, Rory 11-14: the count was off in
    every compile with no stock read, so every link got one hand whatever it carried): the hand the
    design pinned (``route --hand inserter``: nothing raises those later); else the best rung
    robots can construct now when the stock was read; else the best rung the catalog has (the fast
    inserter the router places by default)."""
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
    # SPEC A3: the one ask table (``steps.asks``); the router routes to its figures
    from . import steps as stepsmod
    need = stepsmod.need_of(asks if asks is not None else stepsmod.asks(flat, cat, ctx.model))
    return need, take


def _table_model(flat, cat, table, model):
    """The ask table (``steps.asks``' result) in the shape of a rate model, for the parts of
    the router that read their asks off one (the compile key ``_asks_part``, the tap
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
        m = flat.machines.get(r.connection)
        if r.connection in ports:
            if rate is not None:
                k = (r.connection, r.item)
                port[k] = max(port.get(k, 0.0), rate)
            else:
                port.setdefault((r.connection, r.item), 0.0)
            continue
        if m is None:
            continue
        if m.sink:
            if r.role == "consumer":
                shares[(r.connection, r.net, r.item)] = 0.0 if rate is None else rate
                if rate is not None:
                    sinks[(r.net, r.item)] = sinks.get((r.net, r.item), 0.0) + rate
            continue
        if rate is None:
            continue
        full = (m.needs if r.role == "consumer" else m.makes).get(r.item, 0.0)
        if not full or full >= INF_RATE or rate >= INF_RATE:
            continue
        tab = ins if r.role == "consumer" else outs
        tab[r.connection] = max(tab.get(r.connection, 0.0), rate / full)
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
    got._rows = {(r.net, r.connection, r.role, r.item): r.rate for r in table.rows}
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


def _link_ks(job, *, ctx, cat=None):
    """{(driver key, consumer key): inserters} every machine pair's link count (``_link_k``;
    with ``cat``, the count of the kind ``_link_hands`` places)."""
    if cat is not None:
        return {p: k for p, (k, _names) in _link_plans(cat, job, ctx=ctx).items()}
    return {(sk, tk): _link_k(job.net, sk, tk, ctx=ctx) for sk, _r in job.sources for tk, _t in job.taps}


def _link_plans(cat, job, *, ctx):
    """{(driver key, consumer key): (inserters, hand names)} every machine pair's link
    (``_link_hands``)."""
    return {(sk, tk): _link_hands(cat, job.net, sk, tk, ctx=ctx)
            for sk, _r in job.sources for tk, _t in job.taps}


def _link_hands(cat, net, src=None, dst=None, need=None, *, ctx):
    """The hands of one machine-to-machine link of ``net`` (driver ``src`` into consumer
    ``dst``): (count, names in the order ``lanesearch.hand_moves`` tries them). The short kind
    is one the net's settings allow (P2: ``Effort.inserters`` turns the others off) and the
    force has (``_short_rungs``): of those, the one that carries the link's flow (``_link_k``'s)
    in the fewest hands, the lowest rung on a tie (a plain inserter where one carries it). A
    flow that is not known takes the fastest allowed kind, one hand. The long hand follows,
    where the route's hands name it and the settings allow it. -> (1, ()) where no kind is
    allowed at all (the caller's own default then)."""
    from . import lanes as lanesmod
    hset = ctx.settings_of(net).hands
    rungs = [n for n in _short_rungs(cat, ctx=ctx) if hset.allowed(n)]
    if not rungs:
        # a kind the sizing rungs leave out (a burner inserter) that the settings name
        rungs = [n for n in handoptsmod.RUNGS if hset.allowed(n) and cat.has_entity(n)]
    longs = [n for n in ctx.hands[-1] if _REACH.get(n, 1) == 2 and hset.allowed(n)]
    hsize, bsize = ctx.hand_size
    rate = {n: lanesmod.inserter_rate(n, hsize, bsize, cat=cat) or 0.0 for n in rungs}
    rungs = [n for n in rungs if rate[n] > 0]
    if not rungs:
        return 1, tuple(longs)
    r = need if need is not None else min(ctx.need.get((net, src, "out"), INF_RATE),
                                          ctx.need.get((net, dst, "in"), INF_RATE))
    order = {n: (handoptsmod.RUNGS.index(n) if n in handoptsmod.RUNGS else len(handoptsmod.RUNGS))
             for n in rungs}
    if not 0 < r < INF_RATE:
        best = max(rungs, key=lambda n: (rate[n], -order[n]))
        return 1, (best,) + tuple(longs)
    count = _count_settings(net, ctx=ctx)

    def hands_of(n):
        opts = handoptsmod.options(r, {n: rate[n]}, settings=count)
        return max(1, opts[0].count) if opts else 1
    ks = {n: hands_of(n) for n in rungs}
    best = min(rungs, key=lambda n: (ks[n], order[n]))
    return ks[best], (best,) + tuple(longs)


def _hand_link(src, dst, grid, taken=(), k=1, names=None, *, ctx):
    """Up to ``k`` inserters from machine rect ``src`` into ``dst`` as plan entities, on free
    tiles not in ``taken`` (``lanesearch.hand_link``: the one inserter move of the search; the
    hands ``names``, else the force's, ``ctx.hands``, and its vectors, ``ctx.arms``)."""
    from . import lanesearch as ls
    return [ls.hand_plan(mv) for mv in ls.hand_link(
        src, dst, lambda q: q not in taken and not grid.blocked(q), k, names or ctx.hands[-1],
        ctx.arms, soft=getattr(grid, "soft", None))]


def _tiles_of(plans):
    return {steinermod.plan_tile(p) for p in plans}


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
    tile before it). The rule ``_serving_only`` keeps a committed route by, so a recompile keeps
    this one as it stands. ``used``: more tiles in use (5.0 step 3: where the hands of a tree
    that stands pick and drop, by their own vectors)."""
    used = set(used)
    for e in tree.entities(net):
        if "inserter" in e["name"]:
            pd = armsmod.tiles(e["name"], int(e.get("direction") or 0), e, tuple(e["cell"]))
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
    """The report words for the machine ends of ``tree`` no hand option was placed whole at
    (``LaneTree.short``, 5.0 step 2.3d): what the hands placed carry of the flow, the cheapest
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
    ``fkcore.handopts``): an end is met when any one option's hands are placed, and which option,
    which tiles, the near or the far row, which side and which hand are the search's, priced.
    Nothing counts a machine's hands or names their type beforehand. Where no option fits, what
    fits is placed and the report says what it carries, the cheapest option that would have met
    the flow, and what stood in its way. A hand may stand on a tile another net's route holds
    this negotiation round, at that tile's price (the finish, W10: the tiles kept for the nets
    placed later, ``_leave``, are gone; the ring tiles are the negotiation's,
    ``fkcore.unitroute``). A machine's drops spread over both lanes where one lane cannot take
    its flow (``LaneJob.cap``).

    The search runs once in the common case. More searches are the same job with a
    ``lanejob.Delta``: for a machine left short by short
    hands first (the hand settings' far row "last") whose options hold long hands, both rows
    priced in one search, and where that too leaves it short, the same placed towards its
    cheapest option (``Delta.forced``; test round 2); each is kept where the ends lack less.
    (The finish, W5: the machine's
    cheapest options forced one at a time after that are gone: an option's hands are counted
    against the edge tiles they share, ``handopts.room_of``, so the list holds no set the
    perimeter cannot take; one option forced is ``lanejob.Delta.forced``.)

    ``straight``: no turn (``LaneJob.straight``). ``standing`` (5.0 step 3,
    ``lanesearch.Standing``): what stands of the net; the job's tree is seeded with it and
    the search places only what the ends that do not stand in it need (``_grow_net``); the tree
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
    hset = ctx.settings_of(net).hands
    grid = _Bounded(blocked, box, spans, ctx=ctx)
    asked = member is None and lanejob.kind(job) in ("pair", "wide", "pin")
    # the finish, W11: what stands is a host (``unitroute.HostView``, handed in by the unit
    # pass as ``ctx.hosts``): a plain net's search may enter, ride and pick off other nets'
    # belts. A pair, a wide net, a pin and a growth get none yet
    base = lanejob.Delta()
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
        # ends lack less. Where that too leaves such a machine short, once more placed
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
        # N2, F1: and what its fullest lane is asked above what it carries, so a route that
        # carries its belt ends is not given up for one of fewer pieces that does not
        job.gap += ls.lane_lack(tree, lj)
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
        placed, text = got
        job.rode = list(v.ridden)
        job.notes = notes
        job.grown = res.trees.get(1) if res is not None else None
        job.port_lanes = bool(getattr(v, "port_lanes", False)) and any(
            getattr(p, "start_lane", None) for p in (job.parts or ())[:2])
        return placed, text + "".join(f"; {n}" for n in notes)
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
        # the counts were the left net's tree alone: the hands of both
        ins_all = sum(len(t.taps) + len(t.drops) - t.counts()["carries"]
                      for t in res.trees.values())
        text = re.sub(r", \d+ inserters", f", {ins_all} inserters", text, count=1) \
            if re.search(r", \d+ inserters", text) else text
        text += f"; each net's makers onto its own lane ({left.net} on the left lane, " \
                f"{right.net} on the right)"
    if not asked:
        return plan, text
    # a wide net or a pin placed on any lane: its carriers, as a plain net's are written
    placed = _settle_leaves(cat, _carriers(cat, job, plan, net), ents, allow=allow)
    if placed is None:
        return None, "a tapped belt's last tile points into another net's belt"
    return placed, text


def _shared_belts(cat, job, ents):
    """The keys of the belts that stand on a net's shared ends (pass 38, ``NetJob.shared_goals``):
    another net's belt into the same belt end on its other lane, which this net's last belt
    side-loads onto its own lane on purpose (F1, H1)."""
    tiles = {tuple(t) for t, _h in getattr(job, "shared_goals", ()) or ()}
    if not tiles:
        return set()
    return {e.key for e in ents if _is_belt(cat, e)
            and any(t in tiles for t in fkpmod.tiles_of(cat, e))}


# -- one net --------------------------------------------------------------------------------------
def _settle_leaves(cat, placed, ents, also=frozenset(), allow=frozenset()):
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
    for e in placed:
        for t in fkpmod.tiles_of(cat, e):
            mine[t] = e
    out = []
    for e in placed:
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
        out.append(fkpmod.turned(cat, e, turns[0] * 4))
    return out


# -- one net on both lanes (2.0.54) ----------------------------------------------------------------
def _lane_cap(cat, net=None, ctx=None):
    """Items/s one lane of ``net``'s belt holds in the search: the lane of the tier the script
    named for it (``RouteCtx.lane_caps``, P2, N2; pass 61), else the lowest tier's. The search
    places the lowest tier's pieces and ``retier`` makes them the named tier, so a belt's lanes
    hold the named tier's flow: counted at the lowest tier's, a fast belt's sixteen drivers of
    1.4/s filled both lanes past 7.5/s, and the rest went on any lane (eleven on one, 15.4/s)."""
    if net is not None and ctx is not None:
        got = (getattr(ctx, "lane_caps", None) or {}).get(net)
        if got:
            return got
    from .lanes import lane_rate
    return lane_rate(cat, "transport-belt")


def _flow(flat, fn):
    """What a net carries at full speed: what its drivers make of its items, or what its consumers
    take where that is less. A sink without a rate (a chest) takes what one fast inserter hands
    it: a mall's products into one chest are one inserter's worth, whatever the makers make."""
    from .lanes import inserter_rate
    # fk: fk.router hands a source's and a sink's figures over as the net's stated rates (a
    # source's ``makes`` and a sink's ``needs`` are emptied); they are the ask table's (A3)
    stated = getattr(fn, "stated", None) or {}
    made = sum(flat.machines[k].makes.get(i, 0.0) or stated.get(("driver", k, i), 0.0)
               for k, i in fn.drivers)
    taken, sinks = 0.0, set()
    for k, i in fn.consumers:
        m = flat.machines[k]
        if stated.get(("consumer", k, i)) and i not in m.needs:
            taken += stated[("consumer", k, i)]
        elif i in m.needs:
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
        got = sum(r for i, r in (m.makes.items() if m else ()) if i in items)
        if not got:                                       # fk: a source's figure (see _flow)
            stated = getattr(fn, "stated", None) or {}
            got = sum(stated.get(("driver", entry[0], i), 0.0) for i in items)
        return got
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
    what each driver puts on, so the search fills its two lanes evenly (``lanesearch._full_lanes``,
    pass 43: a lane is full past half the net's flow; it filled one lane, then the other). Until the finish (W4) such a net
    was made a pair of itself (``_widen``)."""
    cap = _lane_cap(cat)
    for net, job in list(js.items()):
        fn = flat.nets.get(net)
        if fn is None or job.parts or job.fluid or job.skip or not job.drivers() or \
                not job.consumers() or net in getattr(flat, "lane_of", {}) or fn.width > 2:
            continue          # 2.1: a wide net (width above 2) is a ribbon (fkcore.ribbons)
        if job.goal_lane:
            # F1, H1: each belt end asks its own lane (``fk.router.lanes.end_lanes``)
            continue
        pin = fn.lane if fn.width < 2 else None
        if pin is not None and job.shared_goals:
            # pass 38 (F1, H1): a net held to a lane whose ends share their belt with another
            # net's lane is a plain net whose ends ask its lane there (``goal_lane``), the other
            # lane that net's or empty: it may meet the other's belt as a host
            job.goal_lane = {g: pin for g in job.shared_goals}
            continue
        if pin is None and (job.drivers() < 2 or
                            fn.width < 2 and _flow(flat, fn) <= cap + 1e-9):
            continue
        # a wide net balances its drivers' flow over both lanes; a pin puts it all on one, by a
        # stub (the search places no stub on a net that balances its flow)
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


def _boxes_out(near, box):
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
    for b in _boxes_out(near, box):
        if seeds * _area(b) > WALK_BUDGET:
            break
        last = b
    return tuple(last)


def _code_key():
    from . import stepstore
    return stepstore.code_key()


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
        x, y = fkpmod.centre_tile(cat, e)
        if x0 - 6 <= x < x1 + 6 and y0 - 6 <= y < y1 + 6 \
                and any(inside(t) for t in fkpmod.tiles_of(cat, e)):
            items.append((e.name, e.cell, e.dir, str(e.attrs.get("net", "")), e.owner))
    prices = price_part(ctx=ctx)                # route --cost: () at the default prices
    text = repr((MEMO_VERSION, _code_key(), (x0, y0, x1, y1), job.signature(),
                 sorted(job.ends()),
                 sorted(map(repr, job.taps)), sorted(map(repr, job.sources)), extra,
                 sorted(t for t in terrain if inside(t)), sorted(t for t in avoid if inside(t)),
                 sorted(items)) + ((prices,) if prices else ()))
    return hashlib.sha1(text.encode()).hexdigest()


def _search_part(net, *, ctx):
    """What the failure memo's key (``_ground_key``) says of the settings ``net`` is searched
    under, beyond its ground: the settings that reach it without their accepts
    (``settingwords.routing``), the force's hand sizes and the pinned hand, each only where it
    is not the default. A net that failed under settings that took a way away is searched
    again when they give it back."""
    from . import settingwords as wordsmod
    from .routesettings import NetSettings
    lad = wordsmod.routing(ctx.settings_of(net))
    return (((("settings", repr(lad)),) if lad != NetSettings() else ())
            + ((("hand size",) + tuple(ctx.hand_size),) if tuple(ctx.hand_size) != (1, 1) else ())
            + ((("pinned", ctx.pinned),) if ctx.pinned else ()))


def _route_one(cat, job, ents, frames, js, box, limit, terrain=(), avoid=(), spans=None,
               allow=frozenset(), promoted=frozenset(), soft=None, standing=None, *, ctx):
    """One net's route in ``box``: first in its own neighbourhood (``_near_box``), then, if that
    fails, in the whole box, so bounding the search never loses a route the box allowed. 2.1.26:
    when the whole box would cost more than ``WALK_BUDGET``, in boxes twice as big in turn, as far
    as the budget allows; then it fails, saying how far it looked. ``promoted``: tiles freed for it
    (``_route_promoted``). ``soft``: {tile: extra cost} of the tiles only other nets' routes hold
    (``unitroute.negotiate``): its lane job may place belts there, paying."""
    near = _near_box(job, box)
    seeds = _seeds_of(job)
    if near is None:
        boxes = [box]
    elif seeds * _area(box) <= WALK_BUDGET:
        boxes = [near, box]                       # as before 2.1.26: the same routes
    else:
        boxes = [near] + _boxes_out(near, box)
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
                             promoted, soft, relax=k == len(boxes) - 1, standing=standing,
                             ctx=ctx)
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


#: how many ways into a seed a group of drivers tries, nearest first (``_route_seeded``)
_SEED_TRIES = 6


def _seed_ways(cat, job, belts, hands, ents, ins, used_outs):
    """The ways a net's new drivers may join its seed (pass 40, S4, N3): ([(tile, heading, seed
    key)] a piece's last belt stands on, facing into the seed piece; text naming the stretch of
    the seed upstream of every consumer; why there is none, naming the seed piece that would
    have to change). A way is an open back of the seed (``_seed_ends``) or a side of a straight
    seed belt that a belt feeds from behind (a side-load there keeps the seed's lanes; with
    nothing behind it the belt would turn, F1), on a tile nothing stands on. Unless the net's
    reach is ``any``, the seed downstream of the piece entered must reach every consumer the
    seed serves: each seed hand dropping into one of the net's machines and each way out a
    consumer's piece starts from (``used_outs``)."""
    net = job.net
    g = connectmod.graph(list(belts) + list(hands), cat)
    on = {t for e in belts for t in fkpmod.tiles_of(cat, e)}
    stood = set(on) | {t for e in hands for t in fkpmod.tiles_of(cat, e)}
    for e in ents:
        if cat.has_entity(e.name):
            stood |= set(fkpmod.tiles_of(cat, e))

    def inside(t, rect):
        return rect[0] <= t[0] < rect[2] and rect[1] <= t[1] < rect[3]
    need = set()
    for e in hands:
        (tile,) = fkpmod.tiles_of(cat, e)
        got = armsmod.tiles(e.name, e.dir, e.attrs, tile)
        if got is not None and any(inside(got[1], m[1]) for m in job.taps) \
                and e.key in g.nodes:
            need.add(e.key)
    for t, h in used_outs:
        k = g.at.get((t[0] - _DX[h], t[1] - _DY[h]))
        if k is not None:
            need.add(k)
    for t, _h in job.goals:
        k = g.at.get(tuple(t))
        if k is not None:
            need.add(k)
    down = {}

    def good(key):
        if job.any or not need:
            return True
        if key not in down:
            down[key] = g.reach({key}, net)
        return need <= down[key]
    cands = []                                  # (tile, heading, seed key)
    for t, h in ins:
        k = g.at.get((t[0] + _DX[h], t[1] + _DY[h]))
        if k is not None:
            cands.append((tuple(t), h, k))
    for e in belts:
        if not e.name.endswith("transport-belt") or e.key not in g.nodes:
            continue
        hb = _heading(e)
        (bx, by), = fkpmod.tiles_of(cat, e)
        behind = (bx - _DX[hb], by - _DY[hb])
        if not any(v == "belt" and behind in g.nodes[p].tiles for p, v in g.pred.get(e.key, ())):
            continue                            # side-fed with nothing behind: it would turn
        for hs in ((hb + 1) % 4, (hb + 3) % 4):
            cands.append(((bx - _DX[hs], by - _DY[hs]), hs, e.key))
    cands.sort(key=lambda c: (c[0], c[1]))
    upstream = sorted({k for _t, _h, k in cands if good(k)}, key=fkpmod.natural_key)
    ways = [c for c in cands if c[0] not in stood and good(c[2])]

    def where(k):
        e = g.nodes[k]
        return f"{k} at {e.tiles[0][0]},{e.tiles[0][1]}"
    span = (f"{where(upstream[0])}" if len(upstream) == 1 else
            f"{len(upstream)} pieces from {where(upstream[0])} to {where(upstream[-1])}") \
        if upstream else "none"
    if ways:
        return ways, f"the seed's {span}", ""
    if not upstream:
        first = sorted({k for _t, _h, k in cands}, key=fkpmod.natural_key)
        piece = where(first[0]) if first else "its first piece"
        return [], span, (
            f"no piece of the seed is upstream of every consumer it serves, so new drivers "
            f"joined to it would not reach them all (the net's reach): the seed's {piece} or "
            f"the consumers it passes first would have to change (or the net be `any`)")
    blocked = [c for c in cands if good(c[2])]
    what = sorted({f"{c[0][0]},{c[0][1]}" for c in blocked})
    return [], span, (
        f"every way into the seed upstream of every consumer it serves is taken (its "
        f"{span}; their open backs and sides at {', '.join(what[:6])} hold other pieces): to "
        f"join new drivers with the net's reach met, one of those seed pieces would have to "
        f"change (a splitter or a merge in its place)")


def _end_names(job):
    """[(name, rect or None, tile or None, "into" | "out of")] of a net's ends, for a reason
    that names one: a machine end by its key and tile rect, a belt end by its tile."""
    out = [(k, r, None, "into") for k, r in job.taps]
    out += [(k, r, None, "out of") for k, r in job.sources]
    out += [(f"the belt end at {t[0]},{t[1]}", None, tuple(t), "into") for t, _h in job.goals]
    out += [(f"the belt end at {t[0]},{t[1]}", None, tuple(t), "out of")
            for t, _h in job.starts]
    return out


def _end_at(job, tile, way):
    """The name of the end of ``job`` whose machine holds ``tile`` (``way`` "into" a consumer,
    "out of" a driver), or None."""
    for name, rect, _t, w in _end_names(job):
        if w == way and rect is not None and rect[0] <= tile[0] < rect[2]                 and rect[1] <= tile[1] < rect[3]:
            return name
    return None


def _seed_blocker(cat, job, seed, route):
    """Why a seed stops the lane search, in words that name the end it blocks (exp10's item 9:
    a seed belt placed through the tile a chest's inserter needs failed with a reason about the
    chain's first piece, 25 tiles away). ``route``: the search's best growth, which turns or
    takes up a carrier of ``seed``. The end is the one that growth reaches through the changed
    piece: a hand standing on its tile, or the nearest hand off the belts downstream of it (a
    consumer), or onto the belts upstream of it (a driver). -> the reason, or None."""
    by_key = {e.key: e for e in route}
    changed = [e for e in seed if e.key not in by_key or by_key[e.key].dir != e.dir]
    if not changed:
        return None
    hands, nxt, prv = [], {}, {}
    belts = [e for e in route if _is_belt(cat, e) and _heading(e) is not None]
    outs = [e for e in belts if e.name == "underground-belt" and e.attrs.get("ug") == "out"]
    for e in route:
        if cat.has_entity(e.name) and cat.kind(e.name) == "inserter":
            (tile,) = fkpmod.tiles_of(cat, e)
            pd = armsmod.tiles(e.name, e.dir, e.attrs, tile)
            if pd is not None:
                hands.append((e, tile, pd))
    for e in belts:
        h = _heading(e)
        for t in fkpmod.tiles_of(cat, e):
            if e.name == "underground-belt" and e.attrs.get("ug") == "in":
                ex, ey = fkpmod.centre_key(cat, e)
                ahead = sorted((abs(ox - ex) + abs(oy - ey), o) for o in outs
                               for ox, oy in (fkpmod.centre_key(cat, o),)
                               if _heading(o) == h
                               and (ox - ex) * _DX[h] + (oy - ey) * _DY[h] > 0
                               and (ox - ex) * _DY[h] == (oy - ey) * _DX[h])
                if not ahead:
                    continue
                n = next(iter(fkpmod.tiles_of(cat, ahead[0][1])))
            else:
                n = (t[0] + _DX[h], t[1] + _DY[h])
            nxt.setdefault(t, set()).add(n)
            prv.setdefault(n, set()).add(t)

    def walk(start, step):
        """{tile: steps} along the belts from ``start``."""
        seen, edge = {start: 0}, [start]
        while edge:
            t = edge.pop(0)
            for n in step.get(t, ()):
                if n not in seen and len(seen) < 4096:
                    seen[n] = seen[t] + 1
                    edge.append(n)
        return seen
    for e in changed:
        at_e = _cell_text(cat, e)
        tiles = fkpmod.tiles_of(cat, e)
        how = "turning it" if e.key in by_key else "taking it up"
        best = None
        for h, tile, (pick, drop) in hands:
            if tile in tiles:
                for way, at in (("into", drop), ("out of", pick)):
                    name = _end_at(job, at, way)
                    if name is not None:
                        return (f"the seed's piece at {at_e} takes the tile the inserter "
                                f"{way} {name} needs (the search would stand that hand on it, "
                                f"{how})")
        for t in tiles:
            down, up = walk(t, nxt), walk(t, prv)
            for h, tile, (pick, drop) in hands:
                for way, at, along in (("into", drop, down.get(pick)),
                                       ("out of", pick, up.get(drop))):
                    name = _end_at(job, at, way) if along is not None else None
                    if name is not None and (best is None or along < best[0]):
                        best = (along, way, name, h)
        if best is not None:
            _n, way, name, h = best
            return (f"the seed's piece at {at_e} takes the tile the inserter {way} {name} "
                    f"needs (the search reaches that end only by {how}, its hand at "
                    f"{_cell_text(cat, h)})")
    e = changed[0]
    return (f"the lane search reaches the net's ends only by "
            f"{'turning' if e.key in by_key else 'taking up'} the seed's piece at "
            f"{_cell_text(cat, e)}")


def _cell_text(cat, e):
    """``e``'s origin cell as text, ``X,Y``: what a failure line prints for a piece."""
    x, y = e.cell
    return f"{x},{y}"


def _seed_butts(cat, job, seed):
    """A seed belt that points straight into one of the net's machine ends, leaving no tile
    for the hand between them (the belt's last tile is where that hand would stand): the
    reason, naming the end and the tile, or None."""
    for e in seed:
        h = _heading(e)
        if not _is_belt(cat, e) or h is None or e.attrs.get("ug") == "in":
            continue
        for t in fkpmod.tiles_of(cat, e):
            front = (t[0] + _DX[h], t[1] + _DY[h])
            name = _end_at(job, front, "into") or _end_at(job, front, "out of")
            if name is not None:
                way = "into" if _end_at(job, front, "into") else "out of"
                return (f"the seed's piece at {_cell_text(cat, e)} takes the tile the inserter "
                        f"{way} "
                        f"{name} needs (it points straight into {name}, with no tile for a "
                        f"hand between)")
    return None


def lanejob_kind(job):
    from . import lanejob
    return lanejob.kind(job)


def _seed_pair(cat, job, ents, frames, js, box, limit, terrain, avoid, pinned, *, ctx):
    """A lane pair placed through a seed (SPEC S4) by its whole lane job (``lanejob.PairSeed``):
    each net's own pieces seed its tree, the trunk's pieces (a belt written ``A|B``) the tree
    of the net searched first. The pieces stand where the player put them and keep their keys
    and their nets. -> (carriers, report text) or (None, why)."""
    from . import lanejob
    left, right, _pair = job.parts
    own = {left.net: [], right.net: []}
    trunk = []
    for e in pinned:
        on = e.attrs.get("net")
        (own[on] if on in own else trunk).append(e)
    seeds = lanejob.PairSeed()
    for me, part in ((lanejob.A_, left), (lanejob.B_, right)):
        for slot, pieces in ((seeds.first, own[part.net] + trunk), (seeds.second, own[part.net])):
            if not pieces:
                continue
            st = _standing_of(cat, pieces, must_keep=True)
            if st is None:
                return None, "a piece of the seed is none the lane search knows"
            slot[me] = st
    got, how = _route_one(cat, job, ents, frames, js, box, limit, terrain, avoid,
                          standing=seeds, ctx=ctx)
    if got is None:
        return None, how
    # the seed's pieces keep their keys, as a growth keeps what stands (``place``); the net
    # each carries is the record's (a piece of one net's belt the trunk runs on is the pair's)
    at = {(cat.kind(e.name), *map(float, fkpmod.centre_key(cat, e))): e for e in pinned}
    used = {e.key for e in pinned}
    out, n = [], 0
    for e in got:
        where = (cat.kind(e.name), *map(float, fkpmod.centre_key(cat, e))) if cat.has_entity(e.name) \
            else None
        p = at.get(where) if where is not None else None
        if p is not None and p.dir == e.dir and p.attrs.get("ug") == e.attrs.get("ug"):
            del at[where]
            out.append(fkpmod.Entity(p.key, p.name, p.cell, p.dir,
                                     dict(p.attrs, net=e.attrs.get("net", p.attrs.get("net")))))
            continue
        if e.key in used:
            while f"~{job.net}/s{n}" in used:
                n += 1
            e = fkpmod.Entity(f"~{job.net}/s{n}", e.name, e.cell, e.dir, dict(e.attrs))
        used.add(e.key)
        out.append(e)
    if at:
        moved = sorted(f"{p.name} {_cell_text(cat, p)}" for p in at.values())
        return None, f"the search did not keep the seed's {', '.join(moved[:3])}"
    return out, f"through your seed, {len(pinned)} carriers; the pair searched whole over it: {how}"


def _route_seeded(cat, job, ents, frames, js, box, limit, terrain, avoid, seed,
                  allow=frozenset(), flat=None, *, ctx):
    """3.0 ``fk seed NET``: one net placed through carriers the player pinned (a splitter, a belt,
    a short run), the rest of it the router's (Rory, 2026-11-01: "a manual way to just pin the
    splitter in"). Each driver goes to the seed's nearest way in, each consumer comes from its
    nearest way out, a piece of the router's own search each, placed on the seed and the pieces
    before it. -> (carriers, report text) or (None, reason).

    3.0 (the walker's blueprints): a seed may hold inserters too. One that picks from a machine
    and drops on a seed belt feeds it from that driver, one that picks from a seed belt and drops
    into a machine feeds that consumer, so the router places no hand of its own for them.

    The finish, W9: a seed is what stands of the net with nothing taken up
    (``lanesearch.Standing`` with ``must_keep``), and the net is grown from it by its own lane
    job (``_grow_net``), whatever its kind: a plain net, a wide net, a pin, a lane pair (the
    seed is a belt of both). Where the seed is no tree the search can go on from (two runs
    apart, a hand that joins no end yet), a net on one belt is placed piece by piece as before:
    each driver to the seed's nearest way in, each consumer from its nearest way out."""
    if job.fluid:
        return None, "a seed takes a belt net (not a pipe)"
    grown = why_not = None
    if flat is not None:
        pinned = []
        members = set(fkpmod.net_names(job.net) or ()) if job.parts else set()
        for e in seed:
            lanes = cat.has_entity(e.name) and cat.kind(e.name) in fkpmod.LANE_TYPES
            # exp10 (P5-NOTES item 14): a piece of one net of a lane pair (``seed fe_o2``, the
            # ore's belt up to the join) is that net's alone, as the pair's record writes its
            # own belts; written as the pair's it said the other net rode its other lane, and
            # the search found no tree in it ("its lanes do not hold by the table")
            own = e.attrs.get("net")
            if lanes and own in members:
                on = own
            else:
                on = job.net if lanes else fkpmod.hand_net(job.net)
            pinned.append(fkpmod.Entity(e.key, e.name, e.cell, e.dir, dict(e.attrs, net=on)))
        pair = bool(job.parts) and lanejob_kind(job) == "pair"
        # a pair grown a net at a time stands on a trunk both nets ride; a seed of one net's
        # own belt with no trunk in it is placed with the pair searched whole, each net's tree
        # seeded with its pieces, both orders (exp10, P5-NOTES item 14: grown a net at a time,
        # the first net knew nothing of the second, and the gears were placed a loop beside the
        # plate trunk the player seeded)
        whole_first = pair and not any(e.attrs.get("net") == job.net for e in pinned)
        whys = []
        for way in (("whole", "grow") if whole_first else ("grow", "whole") if pair
                    else ("grow",)):
            if way == "grow":
                got, why, _held = _grow_net(flat, cat, connectmod.endpoints(flat), job, pinned,
                                            list(ents), frames, js, box, limit, terrain, avoid,
                                            seed=True, ctx=ctx)
            else:
                got, why = _seed_pair(cat, job, ents, frames, js, box, limit, terrain, avoid,
                                      pinned, ctx=ctx)
                why = why if got is not None else f"searched whole with the seed standing: {why}"
            if got is not None:
                return got, why
            whys.append(why)
        why_not = "; ".join(w for w in whys if w)
    # exp10's item 9: where the seed stands on the tile an end's hand needs, a failure says so,
    # naming that end and the piece, whatever the piece-by-piece way below failed on (it said
    # the drivers could not reach the seed's first piece, 25 tiles from the end it blocked)
    blocks = why_not if (why_not or "").startswith("the seed's piece at ") else None

    def failing(why):
        return None, (blocks or _seed_butts(cat, job, seed) or why)
    if job.parts or job.wide or job.pin:
        return failing(f"the lane search does not grow the net from the seed ({why_not}), and "
                       "only a net on one belt is placed through a seed piece by piece")
    hands = [e for e in seed if cat.has_entity(e.name) and cat.kind(e.name) == "inserter"
             and _heading(e) is not None]
    for e in seed:
        if e not in hands and (not _is_belt(cat, e) or _heading(e) is None):
            return None, f"seed {e.key} ({e.name}) is no belt, underground, splitter or inserter"
    belts = [fkpmod.Entity(e.key, e.name, e.cell, e.dir, dict(e.attrs, net=job.net))
             for e in seed if e not in hands]
    if not belts:
        return None, "a seed of inserters alone has no belt for them to stand on"
    hands = [fkpmod.Entity(e.key, e.name, e.cell, e.dir, dict(e.attrs, net=job.net))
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

    for t, _h in ins + outs:
        if any(_end_at(job, t, way) for way in ("into", "out of")):
            # a way in or out on one of the net's own machines (a seed belt pointing straight
            # into the chest it feeds): no piece is placed from a machine's tile
            return failing(f"the seed's way at {t[0]},{t[1]} is on a machine of the net")
    # fk (S2, S4): an end the seed already stands on (a driver's belt end that is a seed tile, a
    # consumer's belt end that is one) is joined as it stands: no piece is placed for it
    starts = [s for s in job.starts if tuple(s[0]) not in on]
    goals = [g for g in job.goals if tuple(g[0]) not in on]
    out_of = share(outs, goals, taps)                   # per way out: (goals, taps)
    # pass 40 (S4, N3): the drivers join the seed only where the net's reach is still met: a
    # way in (an open back, or a side of a straight seed belt fed from behind) whose seed
    # downstream reaches every consumer the seed serves (its hands into the net's machines, the
    # ways out its consumers' pieces start from); a net of reach `any` joins anywhere. A way in
    # something else stands on is no way in. Each driver goes to the nearest such way, the
    # next nearest where no piece reaches it
    # TEST: S4 tests/test_router_p40_seed_reach.py a second driver joins a seeded trunk
    #       upstream of every consumer, every seed piece kept
    used_outs = [outs[k] for k, (g_, t_) in enumerate(out_of) if g_ or t_]
    ways, upstream, why_none = _seed_ways(cat, job, belts, hands, ents, ins, used_outs)
    if (starts or sources) and not ways:
        return failing(why_none)

    def near(t, way):
        return abs(way[0][0] - t[0]) + abs(way[0][1] - t[1])
    groups = {}
    for s in starts:
        groups.setdefault(min(range(len(ways)), key=lambda k, t=s[0]: near(t, ways[k])),
                          ([], []))[0].append(s)
    for m in sources:
        groups.setdefault(min(range(len(ways)), key=lambda k, t=mid(m[1]): near(t, ways[k])),
                          ([], []))[1].append(m)
    placed, words = list(seed), [f"your seed, {len(seed)} carriers"]
    taken = set()
    for k0 in sorted(groups):
        starts, sources = groups[k0]
        pts = [tuple(s[0]) for s in starts] + [mid(m[1]) for m in sources]
        order = sorted((k for k in range(len(ways)) if ways[k][0] not in taken),
                       key=lambda k: (min(near(p, ways[k]) for p in pts), ways[k][0]))
        got = why = None
        for k in order[:_SEED_TRIES]:
            piece = NetJob(job.net, starts=starts, sources=sources, drops=dict(job.drops),
                           goals=[ways[k][:2]], owners=list(job.owners),
                           anchors=dict(job.anchors))
            got, why = _route_one(cat, piece, list(ents) + placed, frames, js, box, limit,
                                  terrain, avoid, allow=allow, ctx=ctx)
            if got is not None:
                t = ways[k][0]
                taken.add(t)
                break
        if got is None:
            t = ways[order[0]][0] if order else ways[k0][0]
            return failing(f"no way from its drivers into the seed at {t[0]},{t[1]} (nor at "
                           f"the next {max(0, min(len(order), _SEED_TRIES) - 1)} ways in "
                           f"upstream of every consumer, {upstream}): {why}")
        placed += got
        words.append(f"{len(got)} carriers into it at {t[0]},{t[1]}")
    for k, (goals, taps) in enumerate(out_of):
        if not goals and not taps:
            continue
        piece = NetJob(job.net, starts=[outs[k]], goals=goals, taps=taps,
                       owners=list(job.owners), anchors=dict(job.anchors))
        got, why = _route_one(cat, piece, list(ents) + placed, frames, js, box, limit, terrain,
                              avoid, allow=allow, ctx=ctx)
        t = outs[k][0]
        if got is None:
            return failing(f"no way out of the seed at {t[0]},{t[1]} to its consumers: {why}")
        placed += got
        words.append(f"{len(got)} carriers out of it at {t[0]},{t[1]}")
    used = {e.key for e in seed}
    count, out = {}, list(seed)
    for e in placed[len(seed):]:                # the pieces' keys: b0, b1, ... past the seed's
        letter = e.key.rsplit("/", 1)[1][0]
        while True:
            key = f"~{job.net}/{letter}{count.get(letter, 0)}"
            count[letter] = count.get(letter, 0) + 1
            if key not in used:
                break
        used.add(key)
        out.append(fkpmod.Entity(key, e.name, e.cell, e.dir, dict(e.attrs)))
    return out, "through " + "; ".join(words)


def _route_in(cat, job, ents, frames, js, box, limit, terrain=(), avoid=(), spans=None,
              allow=frozenset(), promoted=frozenset(), soft=None, relax=True, standing=None, *,
              ctx):
    from . import lanejob
    net = job.net
    job.ride = None
    ents, frames = _clipped(cat, ents, frames, box)
    if terrain:
        terrain = _clipped(cat, (), terrain, box)[1]
    blocked = (_ground(cat, ents, frames, js, net, terrain, box)
               | (set(avoid) - set(job.ends()))) - set(promoted)
    spans = _ug_spans(cat, ents) if spans is None else spans
    kind = lanejob.kind(job)
    if kind != "plain":
        # lanes asked (a pair, a pair that comes in paired, a wide net, a pin): the lane job
        # and nothing else, drills among its drivers or not (the finish, W6)
        return _lanes_asked(cat, job, kind, ents, blocked, spans, box, limit, allow, soft,
                            relax, standing=standing, ctx=ctx)
    # negotiated: the search may place belts on what only other nets' routes hold, paying (a
    # tile its own ground blocks stays blocked)
    soft = unitroute.unblocked(soft, blocked)

    def search(ctx):
        # a plain belt net is one lane-state job (``_lane_job``), whatever its ends: one driver
        # or many, machines, belt ends, drills, a carry hop. A straight net (``NetJob.straight``:
        # a stack cell's through belt, Rory 2026-10-26, "every belt routing as 3 belts in a
        # row, no bends"; 5.0, D4: `net NAME straight:` in the source) is searched straight
        # first; the source's word is the only shape tried, a stack cell's net then goes any
        # way. The finish, W16: no other engine places a belt net (the tile-state tree, the hub
        # and 4.3.0's straight belt are gone, with FK_LANE_HUB)
        sctx = ctx.softened(soft)
        # (the finish's target 2: a stack cell's through belt that its machines cannot share
        # a lane with is not placed straight: the straight run puts both on the one lane a hand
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
    # and placed again), so 4.0.17's second search with tunnels under what stands only is gone
    plan, how = search(ctx)
    if plan is None:
        return None, how
    ride = getattr(job, "ride", None)
    if ride:
        # the host belts it rides: its own belts point into those on purpose
        allow = set(allow) | set(ride.keys.values())
    allow = set(allow) | _shared_belts(cat, job, ents)
    placed = _settle_leaves(cat, _carriers(cat, job, plan, net), ents, allow=allow)
    if placed is None:
        return None, "a tapped belt's last tile points into another net's belt"
    return placed, how


_BELT_NAMES = ("transport-belt", "underground-belt", "splitter")


def _lanes_asked(cat, job, kind, ents, blocked, spans, box, limit, allow, soft, relax,
                 standing=None, *, ctx):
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
    whys = []
    for straight in ((True, False) if kind == "paired" else (False,)):
        got, how = _lane_job(cat, job, blocked, spans, box, limit, straight=straight, ents=ents,
                             allow=allow, relax=relax, standing=standing, ctx=sctx)
        if got is not None:
            break
        why = why or how
        whys.append(how)
    if kind != "paired":
        return got, how
    if got is None:
        left, right, _pair = job.parts
        if left.sources or right.sources:
            # the makers no layout gets onto their own lane, as the searches said (the right
            # net's tree has no start of its own, so its "nowhere to start" is no reason)
            said = [p.strip() for w in whys for p in str(w).split(";")]
            stuck = list(dict.fromkeys(p for p in said if p and "nowhere to start" not in p))
            return None, (f"the lanes can't be kept: no layout puts each net's makers on its "
                          f"own lane ({left.net} left, {right.net} right): "
                          + ("; ".join(stuck) or why))
        return None, f"its two lanes come in paired, and no belt runs on from there: {why}"
    placed = _settle_leaves(cat, _carriers(cat, job, got, net), ents, allow=allow)
    if placed is None:
        return None, "a tapped belt's last tile points into another net's belt"
    for e in placed:
        if e.name not in _BELT_NAMES:
            e.attrs["net"] = fkpmod.hand_net(net)
    return placed, (f"{how}, both lanes (paired at its port)" if straight else
                  f"{how}; both lanes on one belt from its paired port")


def _guarded(cat, job, ents, frames, js, box, limit, terrain, *, ctx):
    """Why a net failed, when the underground guard is the cause: without it the search routes,
    and its tunnels pass under these tiles of other undergrounds on the same axis. None otherwise."""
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
    placed its carriers (the search, a seed, a held or manual net file, an earlier compile)."""
    dirs = sorted({e.dir for e in ents if e.dir is not None and e.name.endswith(_LINE)})
    return dirs if len(dirs) > 1 else []


def _bent_why(net, dirs):
    return (f"its route has a turn (net {net} straight): its belts run "
            f"{len(dirs)} ways ({', '.join(fkpmod.DIRS[d] for d in dirs)})")


def _overlaps(lay, cat, mine):
    """{net: (reason, tiles)} for the nets of ``mine`` (routed this run, in routing order) one
    of whose carriers stands on a tile another of this run's carriers holds: the later net's
    fault, or the net's own where it places over itself."""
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
                f"its route places two carriers on one tile: {key} and {other} at {t[0]},{t[1]}",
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
    # pass 40 (F1, H1): two exits of one name whose tunnels meet within reach with nothing
    # between (two lone exits back to back: two lane stops, or a stop and another net's lone
    # exit), or two entrances pointing at each other: the game links them as it builds them and
    # turns one round, which breaks the one turned (ug-facing). A hard fault: the later route
    # moves its end
    # TEST: F1 tests/test_router_p40_lone_exits.py a lane stop is never placed back to back with
    #       another lone exit of its tier within reach
    for a, b in g.facing:
        na, nb = route_net(a), route_net(b)
        blame = nb if nb is not None and (na is None or mine.index(nb) > mine.index(na)) else na
        if blame is None:
            continue
        key = b if blame == nb else a
        other = a if key == b else b
        _reason, tiles = out.setdefault(blame, (
            f"its underground {key} and {other} are the same kind of end facing each other "
            f"within reach, nothing between: the game links them and turns one round", set()))
        tiles |= set(g.nodes[key].tiles)
    # 5.0: two of this run's carriers on one tile (``fkp.invariants``' "already" line): connect
    # sees a gap there, or nothing, never the overlap, so it is judged here. The later route is
    # at fault, a route over itself its own
    for name, (reason, tiles) in _overlaps(lay, cat, mine).items():
        if name not in out:
            out[name] = (reason, tiles)
    # 5.0.1 (Rory 12-08: "put nets where they go"): a route never puts an item on a lane of a net
    # that does not carry it. The lane trace (``lanes.foreign_connections``: physics, read at each net's
    # ends, never the net= labels) names an end whose lane carries a foreign item; the later of
    # the route that placed that lane and the end's own net is at fault, and is placed another way or
    # fails with the reason. A net whose items are declared together (sushi, spoilage) carries
    # them all
    from . import lanes as lanesmod

    def owner_net(key):
        e = lay.entities.get(key)
        own = e.owner if e is not None else ""
        return own[1:] if own.startswith("~") and own[1:] in mine else None
    # traced as it will be placed: the router filters its hands after routing (``_filter_loads``),
    # so a hand that loads a net's items from a machine or a chest of more is filtered here too
    import dataclasses
    seen = lay.copy()
    for k, e in list(seen.entities.items()):
        if "inserter" in e.name and e.owner.startswith("~"):
            seen.entities[k] = dataclasses.replace(e, attrs=dict(e.attrs))   # the copy's own
    _filter_loads(flat, seen, cat)
    foreign = sorted(lanesmod.foreign_connections(seen, cat, flat, _ports(flat)).items())
    for (n, end, role), (node, extra, via) in foreign:
        # where the item crosses onto a lane it is foreign on: upstream (nearest first) past the
        # carriers it is foreign on too, to the first whose own net carries it. The latest of
        # the routes at that crossing (that one, the ones it is foreign on, the end's net) is at
        # fault, as for a SPILL: a feed that lands its item on another net's lane of a port,
        # or a net placed onto a belt that carries another's leftovers
        foreign_on = [owner_net(node[0])]
        for o, ln in via:
            name = o[1:-1] if o.startswith("~") else None
            lanes_ = fkpmod.net_lanes(name) if name else None
            on = (lanes_[ln] if lanes_ and ln in lanes_ else fkpmod.net_names(name)) \
                if name else []
            carried = set().union(*[set(flat.nets[x].items) for x in on if x in flat.nets])
            if name and extra <= carried:
                foreign_on.append(name if name in mine else None)       # the crossing
                break
            foreign_on.append(name if name in mine else None)
        found = [x for x in foreign_on + [n if n in mine else None] if x is not None]
        blame = max(found, key=mine.index) if found else None
        if blame is None or blame in out:
            continue
        tiles = set(g.nodes[node[0]].tiles) if node[0] in g.nodes else set()
        out[blame] = ("its route would put items on another net's lane: "
                      + lanesmod.foreign_text(n, end, role, node, extra), tiles)
    # pair-join: a lane pair whose route took a one-item in-port's item on the pair's lane
    # alone (``NetJob.port_lanes``: its other net shares the belt from the port on) holds only
    # where the item comes in on that lane; the trace of the layout says whether it does. The
    # net that feeds the port is at fault where it does not (placed again, asked that lane), and
    # only where the item goes on from that lane to a connection it is foreign at: a pair that
    # side-loads the port's belt onto its own lane takes the item from both lanes of it

    def harms(k, lane, items):
        own = (k.rsplit("/", 1)[0] + "/", lane)
        return any(extra & items and (node == (k, lane) or own in via)
                   for _key, (node, extra, via) in foreign)
    pl = [n for n in mine if getattr(js[n], "port_lanes", False)] + \
        [n for n in js if getattr(js[n], "port_lanes", False) and n not in mine]
    if pl:
        lg, have = lanesmod.traced(seen, cat, flat, _ports(flat))
        feeders = {id(p): n for n in mine for p in (getattr(js[n], "goal_lane_soft", None)
                                                     or {}).values() if p is not None}
        for name in pl:
            j = js[name]
            for part in (j.parts or ())[:2]:
                for (t, h), ln in sorted((getattr(part, "start_lane", None) or {}).items()):
                    other = "R" if ln == "L" else "L"
                    back = (int(t[0]) - _DX[h], int(t[1]) - _DY[h])
                    k = lg.graph.at.get(back) or lg.graph.at.get((int(t[0]), int(t[1])))
                    wrong = set(have.get((k, other), ())) & set(part.items) if k else set()
                    if not wrong or not harms(k, other, wrong):
                        continue
                    blame = feeders.get(id(j), name if name in mine else None)
                    if blame is None or blame in out:
                        continue
                    out[blame] = (f"its route would put items on another net's lane: the port "
                                  f"into {part.net} at {back[0]},{back[1]} takes "
                                  f"{', '.join(sorted(wrong))} on its {('left', 'right')[ln == 'L']} "
                                  f"lane too, which {name} keeps for its other net", set())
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
        if apart:
            # J2: name them (fk router pass 18): which end is cut off from which
            shown = sorted({(d, c) for d, c in apart})
            reason += " (" + ", ".join(f"{d} -> {c}" for d, c in shown[:4]) + (
                f" ... {len(shown) - 4} more" if len(shown) > 4 else "") + ")"
        if alone:
            reason += f"; the game pairs no exit with {', '.join(alone[:4])}"
        tiles = set()
        for key in alone:
            tiles |= set(g.nodes[key].tiles)
        out[name] = (reason, tiles)
    return out


# -- patching a committed route (2.0) -------------------------------------------------------------
_BELTY = frozenset({"transport-belt", "splitter"})    # what a drop or a pickup patch meets
_HELD = _BELTY | {"underground-belt"}     # a standing route with one of these is held, not re-placed


def _ends_of(flat, table, job, g, routed=True, net=None):
    """(drivers, consumers): the net's endpoint keys that stand in graph ``g``; ``routed``: only
    those of the instances the router places the net to (a Literal's are placed by hand); ``net``: one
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
    stand now, instead of the net being placed again whole."""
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


def _serving_only(flat, cat, job, ents, placed):
    """``placed`` less what serves no end (a tail past its last pickup): the rule a recompile keeps a
    committed route by (``_grow_net``), so the next compile keeps this one as it stands. A lane
    pair is served by its two members' ends, as ``_standing`` judges it (43-hierarchy: ridge's
    ``rx/steelE|rx/bka`` lost 9 of 298 carriers to the judge on its first recompile, once)."""
    # 46-pairbox: the graph of what stands near the placed carriers, not of the whole layout (the
    # judge walks from the net's own ends, machines the carriers touch): on the T6 flower's 48000
    # entities each call took 1.8 s, and a tight column's group retry, which trims every pair it
    # re-places, ran out of its 3 s budget where the core alone took 0.8
    if placed:
        xs = [fkpmod.centre_key(cat, e)[0] for e in placed]
        ys = [fkpmod.centre_key(cat, e)[1] for e in placed]
        box = (int(min(xs)) - _CLIP, int(min(ys)) - _CLIP, int(max(xs)) + _CLIP + 1,
               int(max(ys)) + _CLIP + 1)
        ents = _clipped(cat, list(ents), (), box)[0]
    g = connectmod.graph(list(ents) + list(placed), cat, _ports(flat))
    table = connectmod.endpoints(flat)
    keys = {e.key for e in placed}
    keep = set()
    for m in fkpmod.net_names(job.net) or [job.net]:
        keep |= _serving(g, m, *_ends_of(flat, table, job, g, routed=False, net=m), keys)
    out = [e for e in placed if e.key in keep or _is_stub(e)]
    return out if out else placed


def _fresh_keys(placed, owner, used, prefix=""):
    """``placed`` keyed ``~<owner>/<prefix><letter><k>`` after every key in ``used``: a committed
    route's keys, taken-up ones too, never go to another carrier (the diff would read a moved
    belt). ``prefix``: a lane pair's part (``l``: its left net's own, ``r``: its right's)."""
    top = {}
    for k in used:
        m = re.fullmatch(r"([lr]?)([a-z])(\d+)", k.rsplit("/", 1)[1])
        if m:
            top[m[1], m[2]] = max(top.get((m[1], m[2]), -1), int(m[3]))
    out = []
    for e in placed:
        tail = e.key.rsplit("/", 1)[1]
        m = re.fullmatch(r"([lr]?)([a-z])(\d+)", tail)
        pre, letter = (prefix or m[1], m[2]) if m else (prefix, tail[0])
        top[pre, letter] = top.get((pre, letter), -1) + 1
        out.append(fkpmod.Entity(f"~{owner}/{pre}{letter}{top[pre, letter]}", e.name,
                                 e.cell, e.dir, dict(e.attrs)))
    return out


class _Cells:
    """54-presearch: entities (and port keys) by ``S``-tile cell, for ``_Near``."""
    S = 8

    def __init__(self, cat):
        self.cat, self.ents, self.ports = cat, {}, {}

    @classmethod
    def of(cls, x, y):
        return (math.floor(x) // cls.S, math.floor(y) // cls.S)

    def add(self, ents):
        for e in ents:
            self.ents.setdefault(self.of(*fkpmod.centre_tile(self.cat, e)), []).append(e)

    def add_port(self, key, pe):
        """A port edge (pass 55: a connector, M16) by the cells of the two tiles it joins."""
        for t in {tuple(pe.src), tuple(pe.dst)}:
            got = self.ports.setdefault(self.of(*t), [])
            if key not in got:
                got.append(key)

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
    the T6 flower) and judged every edge of it, 1.5 s a net, and a recompile after a placement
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
        got = self.fixed | self._around({_Cells.of(*fkpmod.centre_tile(self.cat, e))
                                         for e in route})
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
    pipe-to-ground among ``names`` (and the plain ones a patch places), plus a machine's half and a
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
    from a side as the search may have placed it (``_end_runs``). A piece stays as it stands,
    and the tile behind its first belt becomes a belt end of the net: the growth then places what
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
    # 5.2.1: a carry hand (off a belt of the piece onto another of it) links the two as a
    # belt does: what it drops onto is fed, and the piece past it is one piece with it
    carry = {}
    for q, _name, _d, _arm, pick, drop in st.hands:
        pick, drop = tuple(pick), tuple(drop)
        if pick in at and drop in at and pick != drop:
            succ[pick].append(drop)
            carry[drop] = tuple(q)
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
            if drop in tiles and pick in tiles:
                ents[id(ent_at[q])] = ent_at[q]     # (5.2.1) a carry hand of the piece
                continue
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
        # place it (a unit's port belt joined from the side: redgreen's gear into ins.in2)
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


def _seed_keys(route, seed):
    """The keys of ``route``'s carriers that are pieces of ``seed`` (the same kind, place,
    direction and underground end): the designer's, kept whatever they serve."""
    if not seed:
        return set()
    want = {(e.name, e.cell, e.dir, e.attrs.get("ug")) for e in seed}
    return {e.key for e in route if (e.name, e.cell, e.dir, e.attrs.get("ug")) in want}


def _grow_net(flat, cat, table, job, old, ents, frames, js, box, limit, terrain=(), avoid=(),
              near=None, seed=False, must=frozenset(), *, ctx):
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
    many-to-many net is not grown (it is placed again whole).

    ``seed``: ``old`` is a seed (``fk seed``, ``_route_seeded``), a ``Standing`` with
    ``must_keep``: every carrier of it stays as the player put it, whatever it serves yet, and
    the net is grown from it and into it; a growth that would turn or replace one is none.
    ``must``: the keys of ``old`` that are pieces of the net's seed (a committed route placed
    through one): kept whatever they serve, as the seed is the designer's."""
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
        (a rider on its free lane, a lane pair's other net), as the whole compile's judge has
        them (the review of 5.0, empirical[1]: with the members alone a hand of the net that
        picks off a belt a rider shares was a SPILL, and a net whose rider stood was placed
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
    serve, trunked = set(mine) if seed else set(must) & mine, False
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
                            alone={to.get(k, k): v for k, v in (j.alone or {}).items()},
                            alone_lane={to.get(k, k): v for k, v in j.alone_lane.items()})
        return _replace(moved(sjob), parts=tuple(moved(p) for p in sjob.parts))

    def search(sjob, st, extra=(), member=None, sides=True, lift=()):
        """One lane job over ``st`` on the ground and ``extra`` (carriers of the net that are
        no part of ``st``). -> (plan, report words, tree, notes, the job searched), or (None,
        why, ...)."""
        # 4.0.33 (wren's trunk taps, the swarm, 11-25): a belt end whose own tile behind holds
        # the standing route (the end is the corner belt beside the trunk) is entered from a
        # side: the end is then the tile beside its belt, flowing into it; the one a
        # splitter's half stands on already where an earlier compile cut one in
        occupied = {t: (h, k) for t, h, k in st.belts}
        options = []
        for t, h in sjob.goals:
            got = occupied.get(tuple(t))
            other = held().get(tuple(t)) if got is None else None
            if other is not None:
                # the review of 5.0 (builder-growth[0]): the tile behind the end holds another
                # net's carrier. It is not this net's to place on: the end is entered from a side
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
            gents, gframes = _clipped(cat, [e for e in ground if id(e) not in lifted] + list(extra),
                                      frames, b)
            gterrain = _clipped(cat, (), terrain, b)[1] if terrain else terrain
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
        stood = {(cat.kind(e.name), *map(float, fkpmod.centre_key(cat, e))): e for e in stands}
        out, fresh, turned = [], [], 0
        for p in plan:
            ent = not isinstance(p, dict)
            name = p.name if ent else p["name"]
            x, y = fkpmod.centre_key(cat, p) if ent else steinermod.plan_centre(cat, p)
            d = p.dir if ent else int(p.get("direction") or 0)
            e = stood.pop((cat.kind(name), float(x), float(y)), None)
            if e is None:
                fresh.append(p)
                continue
            wants = p.attrs.get("net") if ent else None       # a wide net's belt, by its lanes
            attrs = dict(e.attrs, net=wants) if wants and wants != e.attrs.get("net") \
                and cat.kind(e.name) != "inserter" else e.attrs
            if cat.kind(e.name) == "inserter" or e.dir == d:
                out.append(e if attrs is e.attrs else
                           fkpmod.Entity(e.key, e.name, e.cell, e.dir, dict(attrs)))
            else:
                out.append(fkpmod.turned(cat, e, d, dict(attrs)))
                turned += 1
        if fresh and isinstance(fresh[0], dict):
            placed = _carriers(cat, job, fresh, net)
            for e in placed:
                e.attrs["net"] = tag(e)
        else:
            placed = list(fresh)
        placed = _settle_leaves(cat, placed, ground + out + list(beside), allow=joints)
        if placed is None:
            return "a new tapped belt's last tile points into another net's belt"
        by = {}
        for e in placed:
            by.setdefault(prefix_of(e), []).append(e)
        placed = []
        for prefix in sorted(by):
            got = _fresh_keys(by[prefix], net, used, prefix)
            used.update(e.key for e in got)
            placed += got
        return out, placed, turned, list(stood.values())

    def plain_tag(e):
        lanes = cat.has_entity(e.name) and cat.kind(e.name) in fkpmod.LANE_TYPES
        return net if lanes else fkpmod.hand_net(net)

    words, notes, turned, tail, how = [], [], 0, 0, ""
    stay = len(kept)
    # the review of 5.0 (empirical[1]): the nets that ride a plain net's belts. Where the net
    # cannot grow without carrying one to its new end (no branch point free of it, a hand off
    # its belt into a machine that takes its items), it is placed again whole, the rider judged
    # again after it (``_standing``), not held open
    riders = sorted({n for e in kept for n in fkpmod.net_names(e.attrs.get("net"))
                     if n not in members}) if kind != "pair" else []
    ridden = None if riders else kept
    if kind == "pair":
        # a net at a time, the second over what the first placed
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
            out, placed, t, gone = got
            turned += t
            under = {x for e in placed if e.name == "splitter" for x in tiles(e)}
            tail += sum(not tiles(e) <= under for e in gone)
            was = route
            route = out + others + placed
            side = ("left", "right")[i]
            words += _grow_words(flat, cat, sjob, tree, was, route, placed, lane=side)
            notes += more
        out = [e for e in route if e.key in mine]
        placed = [e for e in route if e.key not in mine]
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
            # unit's port belt it joined, as the search placed it: ``_end_runs``) join the tree
            # by that run: it stands in the tree for the search and is no carrier of the net.
            # So for a route with no hole (redgreen's gear net runs along the red row's feed
            # belt and on to two more rows: without the run the belts past it were no part of
            # the tree, and a new driver had the two rows placed a second branch each)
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
            # a route that rides another net's belt (no tree of its own to go on from) is placed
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
        out, placed, turned, gone = got
        lent = {e.key for e in bridge}
        out = [e for e in out if e.key not in lent]
        gone = [e for e in gone if e.key not in lent]
        out += extra
        stay += len(extra) + len(upto)
        # a kept carrier the plan has not: the belt a splitter was cut into, or a tail past
        # the last tile anything uses now (a trunk whose ends moved: ``_no_tails``); the judge
        # below says whether every end is still joined without it
        under = {t for e in placed if e.name == "splitter" for t in fkpmod.tiles_of(cat, e)}
        tail = sum(not fkpmod.tiles_of(cat, e) <= under for e in gone)
        words = _grow_words(flat, cat, wjob, tree, kept + upto + extra, out + placed, placed)
        if extra:
            words.append(f"{len(pieces)} piece{'s' if len(pieces) != 1 else ''} of the route past "
                         f"a hole joined again ({len(extra)} carriers)")
        notes = more
    seen = {t for e in out for t in fkpmod.tiles_of(cat, e)}
    for e in placed:
        ts = fkpmod.tiles_of(cat, e)
        if ts & seen:
            return None, (f"the growth places two pieces on one tile ({e.name} at "
                          f"{_cell_text(cat, e)})"), kept
        seen |= ts
    route = out + placed
    if seed and (turned or {e.key for e in out} != mine):
        return None, (_seed_blocker(cat, job, old, route)
                      or "the lane search would turn or replace a carrier of the seed"), kept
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
    # for a net on one belt, which is placed through the seed piece by piece (``_route_seeded``);
    # a net of another kind has no such way, and its line says the seed is fed by nothing (a
    # lane pair's trunk seeded at its first belt: the drivers side-load onto the next). A
    # seed's first belts may stand upstream of where the drivers join it (seeded from its
    # third belt): that is a route through it
    unfed = seed and not any(e.key in serving for e in old if _is_belt(cat, e))
    if unfed and not (job.parts or job.wide or job.pin):
        return None, "the lane search would join the connections past the seed, on no driver's way", \
            kept
    if trunked:         # the trunk's tail past the new branches went to where the ends stood
        tail += sum(e.key not in serving and not _is_stub(e) for e in out)
        out = [e for e in out if e.key in serving or _is_stub(e)]
        route = out + placed
    # what the lane job said of the ends it left short of hands, and of the tiles it took
    # (step 2.3, "place what fits and say so": a growth says it as a net routed whole does)
    words += notes
    gone = len(old) - stay + tail
    if gone:
        words.append(f"{gone} carrier{'s' if gone != 1 else ''} taken up (no end of the net "
                     f"needs {'them' if gone != 1 else 'it'} now)")
    if unfed:
        words.append("the seed is on no driver's way: they join the route past it")
    if seed:
        return route, (f"through your seed, {len(old)} carriers; {len(placed)} carriers by the "
                       f"lane search over it" + "".join(f"; {w}" for w in words)), None
    text = (f"{job.drivers()} -> {job.consumers()}, " + ("; ".join(words) or "nothing new")
            + f"; {len(out) - turned} of {len(old)} carriers kept"
            + (f", {turned} turned" if turned else ""))
    return route, text, None


def _grow_words(flat, cat, job, tree, kept, route, placed, lane=None):
    """The report words of a growth, one entry per new end, in the patch's own words: what each
    leg of the lane tree (``LaneTree.legs``) left from or joined, and what it placed."""
    from . import lanesearch as ls
    was, now, new_at = {}, {}, {}
    for e in kept:
        for t in fkpmod.tiles_of(cat, e):
            was[t] = e.key
    for e in route:
        for t in fkpmod.tiles_of(cat, e):
            now[t] = e.key
    for e in placed:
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
        """The new hands at machine end ``key``: every one the fill placed there, not only the
        leg's own first (the leg is counted before ``lanesearch._fill`` adds the rest)."""
        rows = tree.taps if side == "in" else tree.drops
        return sum(1 for t in rows if t[3] == key and tuple(t[0]) in new_at)

    def placed_words(d, more=0, taps=None, drops=None):
        """``taps`` / ``drops``: the new hands at the leg's own machine end (``hands``), where
        they are more than the leg placed itself."""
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
                             f", {placed_words(d, 1, n)}")
            elif how[0] == "leaf":
                s = how[1]
                words.append(f"{goal_role(i)}: {was.get((s[0], s[1])) or now.get((s[0], s[1]), '?')} "
                             f"extended, {placed_words(d, 0, n)}")
            elif how[0] == "out":
                o = steinermod.split_tiles(how[1], tree.succ[how[1]][1])[how[2]]
                words.append(f"{goal_role(i)}: off {was.get(o, 'a splitter')}'s free output, "
                             f"{placed_words(d, 0, n)}")
            else:
                words.append(f"{goal_role(i)}: {placed_words(d, 0, n)}")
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
                words.append(f"{role}: {placed_words(d, drops=n)}, to {goal_role(i)}")
            else:
                mv = tree.succ.get(last[0]) if len(last) > 1 else None
                way = "into the back of" if mv is not None and mv[0] == "step" else "side-loaded onto"
                if lane and way[0] == "s" and "|" in (nets_of.get(onto) or ""):
                    way += f" the {lane} lane of"    # one net of a lane pair onto the pair's belt
                words.append(f"{role}: {placed_words(d, drops=n)}, {way} {onto}")
    fresh = [mv for mv in tree.links if tuple(mv[0]) in new_at]
    by = {}
    for mv in fresh:
        by.setdefault((mv[4], mv[5]), []).append(mv)
    for (sk, tk), rows in sorted(by.items()):
        n = len(rows)
        words.append(f"{role_of.get(('in', tk), tk)}: {n} inserter{'s' if n != 1 else ''} from {sk}")
    return words


def _standing(flat, new, cat, js, patch, frames, box, limit, terrain, avoid, net_frames=None,
              hold=True, keep_all=frozenset(), stale=None, planted=frozenset(), seeded=None,
              *, ctx):
    """The committed routes of ``patch`` ({net: carriers}: nets none of whose ends moved) on
    ``new``, judged against the netlist as it is now (``fkcore.connect``). A route that joins
    every driver of its net to every consumer, leaks nowhere and has no carrier that serves no
    end stands as it is; any other is grown (``_grow_net``), or routed again when it can't
    be. A belt route that only fails to reach a new end is held: it stands as it is and the net
    fails (2.0.74). What stands is added to ``new``. ``net_frames``: net -> (its blocked frames,
    its box), as the router routes it (a net inside a sealed module patches inside that module's
    frame, 2.0.74: with every frame blocked no branch of one could be placed). -> (nets kept as
    they were, {net: patch report}, {net: why it is routed again}, {net: why it is held}).

    2.0: the netlist decides, not the net's name. The first lead run changed a net's sink and
    kept its name (``net packs: X -> lab`` to ``X -> px``): the route stood as it was, the compile
    said ok, and the old inserter still fed the lab.

    ``keep_all`` (67-router-keep R4, ``route --keep standing``): the nets whose committed route is
    never placed again whole. A fluid route that no longer serves, and a belt route the patch can't mend, stand as
    they are (what is left of them on free ground) and their nets fail, held; ``again`` (the
    route step's ``again=[NET]``, or ``fk unroute``) is the way to place one anew.

    ``planted`` (5.0 step 6): the nets whose carriers were on ``new`` before this (a held or
    manual net file's). A leak between one of them and a committed route is the planted one's
    fault, as the route step's judge of them says after (``_route_layout``): the committed route
    stands. Until this the committed route was the one found faulty, routed again and refused
    (its own tiles were not at fault), and the planted net was counted as standing whole.

    A committed route with a turn, of a net the source now declares straight (D4), is placed
    again whole (never patched: a patch keeps the turn).

    ``seeded`` ({net: the designer's seed pieces}, SPEC S4): a committed route placed through a
    seed keeps every piece of its seed. A seed piece that serves no end now is the designer's,
    never idle, and a growth keeps it (exp10 finding 20: a kept route's two seed belts behind
    its driver were taken up as idle, the next compile found the seed missing and placed the net
    again through it, and the compiles alternated between two layouts)."""
    keep_held = hold
    seeded = seeded or {}
    table = connectmod.endpoints(flat)
    # FRICTION 11-11 (the bootstrap stages): a committed carrier on a tile the terrain now blocks
    # (r2's roboport, entered in w3g1.terrain.json after the route was placed) stood on, and the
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
            new.add(fkpmod.Entity(e.key, e.name, e.cell, e.dir, dict(e.attrs)))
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
        # keeps it; counting it idle judged every standing pair faulty, and every compile patched
        # them with "nothing new" (core: 16 pairs a compile, circuit 10)
        own = _seed_keys(patch[net], seeded.get(net))
        idle = [] if js[net].fluid else sorted((k for k in keys - served - own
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
    patched, again, held, placed = {}, {}, {}, {}
    pending = {n: patch[n] for n in faulty}
    # 54-presearch: each patch judges on the graph of the ground around its net (``_Near``), not
    # of the whole layout. The ground is the layout with what stands, plus the routes still
    # waiting for their patch: every entity that is or was on it goes into one index by place,
    # and ``live`` says which are on it now.
    idx = _Cells(cat)
    idx.add(list(new.entities.values()) + [e for n in sorted(faulty) for e in patch[n]])
    waiting = {id(e) for n in faulty for e in patch[n]}
    carriers_of = {}                 # member net -> every carrier of it the ground had

    def index(ents):
        for e in ents:
            for m in fkpmod.net_names(e.attrs.get("net")) or ():
                carriers_of.setdefault(m, []).append(fkpmod.centre_tile(cat, e))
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
                    pts.append(fkpmod.centre_tile(cat, e))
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
        held[net] = (f"held (route(keep=\"standing\")): its standing route stays as it is "
                     f"({len(mine)} of {len(patch[net])} carriers): {why}; to place it again: "
                     f"route(d, again=[{net!r}]), or fk unroute GAME {net}")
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
                                       limit, terrain, avoid, near,
                                       must=_seed_keys(old, seeded.get(net)), ctx=ctx)
            if got is not None:
                GROWN["grown"] += 1
            else:
                GROWN["failed"].append((net, how))
        except Exception as exc:         # noqa: BLE001 - the net is routed again, as before 2.0
            got, how, hold = None, f"{type(exc).__name__}: {exc}", None
        # a route of inserters alone (direct insertion) is placed again whole: nothing to tear up
        # FRICTION 11-11: under `route --retry-failed always` (``hold`` False) a route whose new
        # end can't be patched in is placed again whole, not held: a port moved and w_cu stood
        # half routed, 1 of 4 pairs, through every retry
        if got is None and hold is not None and keep_held and any(e.name in _HELD for e in hold):
            for e in hold:
                new.add(e)
            idx.add(hold)
            index(hold)
            held[net] = (f"its standing route is kept as it is ({len(hold)} of {len(old)} "
                         f"carriers), the new end is not joined: {how}; to place the net again "
                         f"whole: route(d, again=[{net!r}]), or fk unroute GAME {net}")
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
        placed[net] = got
    # review, rides after a re-place (never-mix[2], empirical[0]): a net judged whole above may
    # have been whole on carriers of a net placed again since (a rider on its host's belt and
    # hand). Each that stands or was patched is judged again on the ground as it is now; one
    # left apart is placed again too, with the nets it lost named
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
                             f"once {', '.join(hosts)} {'is' if len(hosts) == 1 else 'are'} placed "
                             f"again (it rode {hosts[0] + chr(39) + 's' if len(hosts) == 1 else 'their'}"
                             f" carriers)")
        gone = {}
        for net, why in sorted(lost.items()):
            ents = placed.pop(net, None) or patch[net]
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


class _UnitTurn:
    """A unit's frame-relative terms (2.1.32): plain, or, for a unit turned 180 degrees
    (``half``), the terms of its unturned frame (the negotiation's record, ``Routed.pressure``)."""

    def __init__(self, frame, rot):
        self.x0, self.y0, x1, y1 = frame[0], frame[1], frame[2], frame[3]
        self.w, self.h = x1 - self.x0, y1 - self.y0
        self.half = int(rot or 0) % 4 == 2


    def tile(self, t):
        x, y = t[0] - self.x0, t[1] - self.y0
        return (self.w - 1 - x, self.h - 1 - y) if self.half else (x, y)


class _Buckets:
    """Entities by place (2.1.33, lab FRICTION 35): ``near(x0, y0, x1, y1)`` yields every entity
    whose position may lie in the box, from 32-tile buckets. A megabase loop's ~700 sealed units
    each scanned the whole ground to key and fit their compiled routes."""
    S = 32

    def __init__(self, cat, ents=()):
        self.cat, self.b = cat, {}
        self.extend(ents)

    def extend(self, ents):
        for e in ents:
            x, y = fkpmod.centre_tile(self.cat, e)
            self.b.setdefault((x // self.S, y // self.S), []).append(e)

    def near(self, x0, y0, x1, y1):
        s = self.S
        for bx in range(math.floor(x0) // s, math.floor(x1) // s + 1):
            for by in range(math.floor(y0) // s, math.floor(y1) // s + 1):
                yield from self.b.get((bx, by), ())

    def __iter__(self):
        for ents in self.b.values():
            yield from ents


def route_layout(flat, lay, cat, bounds=None, limit=60000, blocked=(), patch=None, ug=None,
                 on_net=None, on_reach=None, seeds=None, keep=(), stale=None, hand_size=None,
                 costs=None, net_settings=None, asks=None, kept_seeds=None,
                 hands_allow=None, no_underground=(), ug_ends=(), kept_off=()) -> Routed:
    """Route every net of ``flat`` that has no carriers in ``lay`` yet (``_route_layout``) under
    the settings of this call (one ``routesettings.RouteCtx``, ``route_ctx``; no module global is
    set, so nothing is put back on return). ``fk.router.unit`` calls it with a posed problem
    (``fk.router.problem.Call``):

    - ``bounds`` (x0, y0, x1, y1, the last column and row left out) limits the search;
      ``blocked``: ground no carrier may use; ``limit``: the work each search may do (U5).
      ``kept_off``: the cells of ``blocked`` nothing may be built on at all (Z5): a net one of
      whose own ends needs a new piece there is not searched (``_refuse_kept``).
    - ``patch``: {net: its committed carriers} grown, kept or placed again (``_standing``, S2);
      ``stale``: {net: why} of those the judge says fall short; ``keep``: the nets of ``patch``
      never placed again whole; ``seeds``: {net: the player's pieces it grows through} (S4);
      ``kept_seeds``: {net: the player's pieces in its patch, kept whole} (S4, H4).
    - ``on_net(net, status, carriers, why, seconds)`` is told each net the moment it lands;
      ``on_reach(net, which, k, n)`` is asked as the router reaches a net (the stop poll, B6).
    - ``ug``: the fastest belt tier a ribbon's tunnels may have (default yellow); ``hand_size``:
      the force's (hand, bulk hand) the links are counted at (default (1, 1)); ``costs``: {belt,
      turn, ug, split, ...: price} over ``steiner.COSTS`` (``parse_costs``); ``net_settings``:
      {"" | module path | net: ``routesettings.NetSettings``} over the defaults; ``asks`` (A3):
      the ask table the nets are sized to; ``hands_allow``: the kinds a carry hand may be.

    A compile that leaves a net failed with the hands as carriers is placed again without them
    (``carry=off``), and the one with fewer failed nets stays."""
    over = parse_costs(costs)
    if net_settings is None:
        # W15: the settings the source writes (a net's accept words, the `settings` lines); a
        # caller with a make script or net files resolves its own (``settingwords.resolve``,
        # as ``flow`` does)
        from . import settingwords as wordsmod
        net_settings = wordsmod.resolve(flat)
    policy = dict(on_net=on_net, on_reach=on_reach, seeds=dict(seeds or {}),
                  keep=frozenset(keep or ()), stale=dict(stale or {}), asks=asks,
                  kept_seeds=dict(kept_seeds or {}), kept_off=frozenset(kept_off or ()))
    global _EXTRA_NO_UG, _EXTRA_UG_ENDS
    prev_no_ug, prev_ug_ends = _EXTRA_NO_UG, _EXTRA_UG_ENDS
    _EXTRA_NO_UG = frozenset(no_underground or ())
    _EXTRA_UG_ENDS = tuple(ug_ends or ())
    try:
        ctx = route_ctx(cat, hand_size=hand_size, ug=ug, costs=over, net_settings=net_settings,
                        hands_allow=hands_allow)
        res = _route_layout(flat, lay, cat, bounds, limit, blocked, patch, **policy, ctx=ctx)
    finally:
        _EXTRA_NO_UG, _EXTRA_UG_ENDS = prev_no_ug, prev_ug_ends
    if res.failed and steinermod.carry_on(ctx.lane_costs) and \
            ctx.settings_of(None).ground.mode != "off":
        # 5.2.1: a compile that leaves a net failed with the hands as carriers is placed again
        # without them (``carry=off``), and the one with fewer failed nets stays (the first on
        # a tie): a design that routes with ``carry=off`` loses no net to the move. The hands
        # on offer change how a unit's nets settle the ground even where none is placed
        # (mall-shared: fe took the belt gear's hands rode, and the judge after the units
        # failed gear); a unit's nets negotiate, so the compile is placed again whole. Not with
        # the ground choice off: there each net is searched alone, and the lane search
        # already searches a net its hands leave unreached again without them
        off = route_ctx(cat, hand_size=hand_size, ug=ug,
                        costs=dict(over, carry=None, long_carry=None),
                        net_settings=net_settings, hands_allow=hands_allow)
        alt = _route_layout(flat, lay, cat, bounds, limit, blocked, patch, **policy, ctx=off)
        if len(alt.failed) < len(res.failed):
            alt.lines = list(alt.lines) + [
                f"route     placed without the hands as carriers (carry=off): {len(res.failed)} "
                f"net{'s' if len(res.failed) != 1 else ''} failed with them "
                f"({', '.join(sorted(res.failed))}), {len(alt.failed)} without"]
            res, ctx = alt, off
    res.sizing = {"need": dict(ctx.need), "hand": ctx.hand_rate}
    return res


def route_ctx(cat, hand=None, pinned_hand=None, hand_size=None, ug=None, costs=None,
              net_settings=None, pipe=None, standing=None, hands_allow=None) -> RouteCtx:
    """The settings one ``route_layout`` runs with (``fkcore.routesettings.RouteCtx``), from its
    arguments: ``hand``, ``pinned_hand``, ``hand_size``, ``ug`` and ``costs`` as
    ``route_layout`` documents them; ``net_settings``: {"" | module path | net: NetSettings} over the
    defaults; ``pipe`` and ``standing``: the fluid router's (the names it places, the standing
    carriers that are no entity). The sizing (``need``, ``hand_rate``) and the inserter vectors
    (``arms``) are the design's: ``_route_layout`` fills them in before it searches.
    ``hands_allow`` (5.2.1): the compile's allowed short hand kinds (the ``hands`` step's
    ``--allow``), the kinds a short carry hand may be, the cheapest that passes its flow; None:
    the route's own short rungs (``_short_rungs``). A long carry hand is placed only where the
    long hand is allowed as the route allows it at a machine: the route's hands name it, the
    far row is not off (``NetSettings.hands``), and robots can construct it where the stock was
    read (``hands --allow`` takes short hands only: reach is the router's)."""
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
    if net_settings:
        ctx.net_settings.update(net_settings)
    if steinermod.carry_on(ctx.costs):
        # 5.2.1: the kinds a carry hand may be are the compile's allowed hands, what each passes
        # onto a belt at the force's hand sizes: the short ones cheapest first (the lower rung),
        # the long one only where it is allowed
        from . import handopts as handoptsmod
        from . import lanes as lanesmod
        from . import avail as availmod
        allowed = list(hands_allow) if hands_allow is not None else list(_short_rungs(cat, ctx=ctx))
        far = "long-handed-inserter"
        if far in ctx.hands[-1] and ctx.settings_of(None).hands.allowed(far) and \
                (availmod.snapshot().sup is None or availmod.buildable(far)):
            allowed.append(far)
        rungs = handoptsmod.RUNGS

        def rate_of(name):
            return lanesmod.inserter_rate(name, ctx.hand_size[0], ctx.hand_size[1],
                                          onto_belt=True, cat=cat) if cat.has_entity(name) else None
        shorts = sorted((n for n in dict.fromkeys(allowed) if _REACH.get(n, 1) == 1),
                        key=lambda n: (rungs.index(n) if n in rungs else len(rungs), n))
        kinds = tuple((n, r) for n in shorts for r in [rate_of(n)] if r)
        long_name = "long-handed-inserter" if "long-handed-inserter" in allowed else None
        long_rate = rate_of(long_name) if long_name else None
        if not long_rate:
            long_name, long_rate = None, 0.0
        for d in (ctx.costs, ctx.lane_costs):
            d.update(carry_kinds=kinds, long_carry_name=long_name, long_carry_rate=long_rate)
        ctx.lane_costs.update(long_carry=ctx.costs["long_carry"])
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
        if k in _OFF_KEYS and (v is None or str(v).strip().lower() == "off"):
            out[k] = None                # 5.2.1: the hand as a carrier off (as before 5.2.1)
            continue
        if k not in PRICE_KEYS and k not in PRICE_ITEMS and k != "belts":
            raise ValueError(f"route(cost={{KEY: PRICE, ...}}) with KEY one of {', '.join(PRICE_KEYS)}, "
                             f"belts, or an item ({', '.join(PRICE_ITEMS)}), got {k!r}")
        try:
            price = float(v)
        except (TypeError, ValueError):
            raise ValueError(f"route(cost=...) {k}: a price needs a number, got {v!r}") from None
        if not (price > 0 and math.isfinite(price)):
            raise ValueError(f"route(cost=...) {k}={v}: a price above 0")
        if k == "belts":                 # every belt item, at N times its default price
            for b in ("belt", "ug", "split"):
                out[b] = _DEFAULT_COSTS[b] * price
            continue
        for key in PRICE_ITEMS.get(k, (k,)):
            out[key] = price
    return out


#: 5.2.1: the keys ``route --cost KEY=off`` takes: the move it prices is not offered
_OFF_KEYS = ("carry", "long_carry")


def price_part(*, ctx):
    """The search's prices that differ from the defaults, as ((key, price), ...): () at the
    defaults, so the memo and compile keys of the compiles before ``route --cost`` stand. A net or
    a module searched at other prices is searched again."""
    out = tuple((k, None if ctx.costs[k] is None else float(ctx.costs[k]))
                 for k in PRICE_KEYS if ctx.costs[k] != _DEFAULT_COSTS[k])
    kinds = tuple(n for n, _r in ctx.lane_costs.get("carry_kinds") or ())
    if steinermod.carry_on(ctx.lane_costs) and (kinds or ctx.lane_costs.get("long_carry_name")):
        # 5.2.1: the kinds a carry hand may be are the compile's allowed hands: a route placed
        # under other kinds is placed again
        out += (("carry kinds", kinds), ("long carry", ctx.lane_costs.get("long_carry_name")))
    return out


def ug_open(k):
    """True when prices ``k`` make an underground pair over open ground cheaper than the belts of
    its longest jump (ug < max_ug * belt): the search then offers it there too. Never at the
    default prices, so a route without ``--cost`` searches as before."""
    return float(k["ug"]) < int(k["max_ug"]) * float(k["belt"])


def _route_layout(flat, lay, cat, bounds, limit=60000, blocked=(), patch=None, on_net=None,
                  on_reach=None, seeds=None, keep=frozenset(), stale=None, asks=None,
                  kept_seeds=None, kept_off=frozenset(), *, ctx) -> Routed:
    """Route every net of ``flat`` that has no carriers in ``lay`` yet; -> Routed.

    5.0 (PLAN-ROUTER step 6, one contract): a net whose carriers are in ``lay`` already (a held
    route, a player's) is not searched, and it is judged as a route placed this run is (``_judge``:
    it joins its placed ends, leaks into no other net, its underground ends pair, it has no turn
    where the source says ``straight``). One at fault fails with the judge's reason, its carriers
    standing as they are; a leak between it and a committed route (``patch``) is its fault, and
    the committed route stands.

    Every net is of one compile unit (the router is given no sealed module): its ribbons and
    seeded nets are placed first; its other nets are negotiated (``unitroute``; the ``ground``
    setting "off": not), and each negotiated route is placed when its net comes up, if it still
    fits. The fluid nets go to one pass after the belts.

    ``bounds`` (x0, y0, x1, y1, the last column and row left out) limits the search.
    ``blocked``: ground no carrier may use (terrain: water, cliffs; the cells to keep off).
    ``patch``: {net: its committed carriers}: each stands as it is, is patched, or is routed
    again (``_standing``), before the nets with nothing placed are routed.

    3.0: each net is placed once, in order, and keeps what it placed; a net that fails gets one
    promoting search of its own."""
    # the design's sizing and the force's inserter vectors: set once, before any search (the
    # context is this compile's own, made by ``route_layout``)
    ctx.arms = armsmod.of()
    from . import rates as ratesmod
    # (the design's rate model first: the sizing's unbounded solve is placed over it, and kept
    # with it, ``routed.sizing_model``. Each step solved the design again, and the sizing
    # model's cache, keyed by the model, missed every time: six solves of the rate model a
    # compile where two are its whole answer, 30 of z2_35's 34 s; review, empirical[5])
    ctx.model = ratesmod.solve(flat)
    # SPEC A3: the one ask table. The sizing reads it, and so do the compile key, the tap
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
    refused = _refuse_kept(flat, cat, lay, js, kept_off)
    region_of = _regions_of(flat)
    have = {e.owner[1:] for e in lay.entities.values() if e.owner.startswith("~")}
    patch = {n: ents for n, ents in (patch or {}).items() if n in js and n not in have}
    todo = [n for n in js if n not in have and n not in patch and js[n].skip is None
            and not js[n].fluid]
    # SPEC U1: a sealed unit's hull is what this route places of it (``settle_hull``, as each unit
    # lands), read by every frame reader of this Flat from here on; until a unit lands, its
    # claim. out/frames.json is written afterwards as a record and not read
    hres = hullmod.bind(flat)
    hres.built = {}
    # no frame is a boundary: the router is given no sealed module (an instance blocks only
    # what it places, which stands in ``lay`` as entities), so every net is of the one unit ""
    frames = set()
    sealed = {}
    # the top level's frame-relative terms (``_UnitTurn``): its box's last cell plus one, from 0
    w, h = (lay.box[2] + 1, lay.box[3] + 1) if lay.box else (0, 0)
    box = bounds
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
    # two ports that meet on one edge (a stack's cells): the net between them places nothing
    abut = {n for n in todo if _abuts(js[n])}
    todo = [n for n in todo if n not in abut]

    def net_frames(net):
        """The blocked frames for ``net`` and its box: every net keeps every frame blocked (no
        frame is a sealed module's, so none is inside one)."""
        return frames, box
    base = lay.copy()
    standing, patched, again, held = [], {}, {}, {}
    if patch:
        standing, patched, again, held = _standing(flat, base, cat, js, patch, frames, box, limit,
                                                   terrain, set(), net_frames, hold=True,
                                                   keep_all=keep, stale=stale,
                                                   planted=frozenset(have),
                                                   seeded=kept_seeds, ctx=ctx)
        todo += [n for n in again if js[n].skip is None and not js[n].fluid]
    kept = sorted(n for n in js if n in have or n in standing)
    # the fluid nets go to the pass after the belts
    direct_fluid = set()             # the fluid pass-throughs whose boxes join directly
    fluid_abut = _fluid_plugin()
    for n in sorted(js, key=fkpmod.natural_key):
        if js[n].fluid and n not in have and n not in kept and js[n].skip is None:
            # 3.1.5: two fluid ports that meet on one edge (a Stack's cells) place nothing, as two
            # belt ports do (``_abuts``): a pass-through, not a net of its unit to place. Until now
            # each such net put its unit through the store and the fluid judge every compile
            # (fen: 151 nets "placed from the store" on a no-op, the judge 60 s of a 76 s route)
            if fluid_abut is not None and fluid_abut._abut(flat, lay, cat, n):
                abut.add(n)
                continue
            # 43-hierarchy (D2): a fluid net whose boxes join directly as they stand (fen's
            # rx/f5_gas3: 0 pipes, 1 direct join) places nothing too. It was routed each compile,
            # pinned by nothing, and was the one "routed" net of fen's no-op, with the fluid
            # world built for its judge alone
            if fluid_abut is not None and fluid_abut._direct(flat, lay, cat, n):
                abut.add(n)
                direct_fluid.add(n)
                continue
    todo.sort(key=lambda n: (-len(js[n].ends()), n))
    # 2.1: ribbons (a net each, a bundle, a wide net) are routed as one, first: they need the
    # widest ways. A ribbon is routed whole only when every net of it is placed this run.
    from . import ribbons as ribmod
    seeds = seeds or {}
    pending = set(todo) | {n for n in js if n not in have and n not in patch and n not in abut
                           and not js[n].fluid}
    # SPEC S4: a seeded net is grown from its seed (``_route_seeded``, a wide net too), never
    # placed whole as a ribbon over it
    pending -= {n for n in pending if seeds.get(n)}
    ribs = ribmod.plan(flat, cat, js, pending)
    ribs = {k: r for k, r in ribs.items() if any(n in todo for n in r.nets)}
    rib_of = {n: k for k, r in ribs.items() for n in r.nets}
    rib_seen = {}
    # the finish, W10: the belts' group try is gone (a unit's nets negotiate); the fluid pass's
    # seconds for a failed net's other orders
    budget = FLUID_BUDGET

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
    ents = list(base.entities.values())          # the ground: the layout and every carrier placed
    added, failed, how, swaps, rlines = {}, {}, {}, [], {}
    # Rory 11-11: driver machine -> the nets it drives (whose hands a net may ride on), and
    # net -> the nets whose hands it rode on (``lay_net``)
    by_source, riders = {}, _Dressing()
    world_box = []                  # ``unitroute.World`` of this compile, made when first asked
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

    # -- the negotiation (``fkcore.unitroute``) proposes a unit's routes; ``lay_net`` places a
    # proposed route when it still fits the ground, so holds, the memo and the group try apply
    # to negotiated nets as to any. ``strangers``: the carriers placed in the unit after its
    # negotiation that were no part of it (a net it failed, a rider), which a proposed route
    # is checked against (``unitroute.fits``).
    proposed, strangers = {}, []

    # -- 3.0: each net once, in order, keeping what it places -----------------------------------------
    last_key, known = {}, {}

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

    def place_net(net, ents, k, steps, which, promo=False):
        """Place ``net`` (a net, or a ribbon's key) on ``ents``, into added / failed / how: -> the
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
            # the same ground as a try before (the same nets placed first): the same answer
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
            for m, placed in got.items():
                added[m] = placed
                how[m] = why[m]
                failed.pop(m, None)
                ents = ents + placed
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
            # sharing off (the ``share`` setting): as before the finish's W11, the negotiation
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
            # the unit's nets with nothing placed yet ask for, ``ring_prior``; it rides what
            # stands as a negotiated net does, ``search``)
            got, why, ride = search(net, ents, ring_prior(net, ()) or None, placing=True)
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
            strangers.extend(got)             # placed beside the negotiated routes, no part of them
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
                # a route that stands (route --only stale): the rider of the compile that placed
                # it has no carrier of its own to keep, so it rides again
                standing_of[owner][:] = riders.swap(standing_of[owner], new_of)
                for e in standing_of[owner]:
                    if e.key in new_of:
                        base.entities[e.key] = e
        return riders.swap(ents, new_of)

    def stands(ride, ents):
        """True when every carrier a proposed route rides (``ride``) stands on ``ents`` as it
        did when the route was searched (its host was placed as the negotiation left it)."""
        if not ride:
            return True
        by_key = {e.key: e for e in ents}
        for key, was in ride.need.items():
            e = by_key.get(key)
            if e is None or (e.name, e.cell, e.dir) != was:
                return False
        return True

    def ridable(net, on):
        """``unitroute.hands_of`` over the nets of ``net``'s unit with carriers on the ground
        ``on`` that share a driver machine with it (Rory 11-11): a hand of theirs into a
        consumer of ``net`` carries ``net`` too. A wide net or a pin places hands of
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
        placed_by = {}
        for e in on:
            o = unitroute.route_net_of(e.key)
            if o in others:
                placed_by.setdefault(o, []).append(e)
        items = [i for m in fkpmod.net_names(net) if m in flat.nets for i in flat.nets[m].items]
        return unitroute.hands_of(cat, dict(job.sources), dict(job.taps), placed_by, items) \
            if placed_by else {}

    def shares(net):
        """Whether ``net`` may ride what stands (the ``share`` setting; "off": every net places
        carriers of its own, as before the finish's W11)."""
        return ctx.settings_of(net).share.mode != "off" and net not in ribs \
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
                 if ctx.settings_of(n).share.mode != "off"]
        # pass 38 (F1, H1): the nets whose belts stand on this net's shared ends (placed in an
        # earlier call) are its hosts there too
        tiles = {tuple(t) for t, _h in js[net].shared_goals}
        if tiles:
            for e in on:
                n2 = unitroute.route_net_of(e.key)
                if n2 and n2 not in hosts and ctx.settings_of(n2).share.mode != "off" \
                        and fkpmod.centre_tile(cat, e) in tiles:
                    hosts.append(n2)
        # (a net with shared ends has hosts it must meet, whatever the frame holds)
        view = unitroute.HostView(world_box[0], on, bnet, hosts,
                                  most=None if tiles else unitroute.HOST_MAX)
        return view if view.ok else None

    def host_view(net, on):
        """``unit_view`` for a search of ``net``, or None where it takes no hosts."""
        return unit_view(net, on) if rider(net) else None

    ctx_ = ctx

    def search(net, on, soft, view=False, placing=False, cx=None, alone=False):
        """``net`` searched on the ground ``on`` (``soft``: the round's prices): -> (carriers
        or None, how or why, its ``unitroute.Ride`` or None). The finish, W11: with what
        stands on ``on`` as hosts (``view``: the ground's ``HostView`` where the caller has
        one), and the hands of other nets it may share (``ridable``; with sharing off only
        where the net is placed, ``placing``). A route that rode is
        judged on the lane trace before it is kept (``HostView.mixes``); one that would mix,
        and a search that found no route with hosts, is searched again with none.
        ``cx``: another context for this search in place of the compile's; ``alone``: it rides
        nothing and shares no hand."""
        fnet, bnet = net_frames(net)
        job, av = js[net], avoid(net)
        hands = ridable(net, on) if (shares(net) or placing) and not alone else {}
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
            ride.need = {k: (e.name, e.cell, e.dir) for k in ride.carriers()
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
            # places hands of its own: no link is pre-priced for them)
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
        settle it is placed before the nets that can."""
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
            if ctx.settings_of(other).hands.far.mode == "last":
                # that net's search places short hands first: its cheapest set of short hands
                opts = [o for o in opts if not o.far()] or opts
            ask_cache[(other, key, side)] = (opts[0].near(), opts[0].far()) if opts else (1, 0)
        return ask_cache[(other, key, side)]

    def ring_prior(net, routes):
        """{tile: price} for ``net``: the pre-price of the ring tiles of every machine a net of
        the unit with nothing placed yet (not in ``routes``, not placed this run, not standing) asks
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

    def place_lead(lead):
        """The unit's ribbons and seeded nets, in order, on hard ground before its negotiation:
        they are ground to the nets that negotiate, never moved."""
        nonlocal ents
        for k, net in enumerate(lead):
            t0 = time.monotonic()
            ents = place_net(net, ents, k, lead, "pass 1")
            landed(net, time.monotonic() - t0)

    def negotiate_unit(plain, hard, extra=None, cxs=None, alone=False):
        """``plain`` (the unit's nets that negotiate, in their fixed order) negotiated on
        ``hard``: -> the ``unitroute.UnitState``. Each is searched as ``lay_net`` searches it,
        but for the shared hand; the ring tiles the nets with no route yet ask for are
        pre-priced (``ring_prior``). ``extra(net) -> {tile: price}`` is placed over that
        pre-price in every round, ``cxs``
        {net: the context its searches run with}, ``alone``: no net rides."""

        views, said, found, hard_near = {}, {}, {}, {}
        cxs = cxs or {}
        # the hard ground as far as a search of the unit reads it: its nets' boxes and twice
        # the clip round them (``_route_in`` clips to its box and ``_CLIP``; ``_serving_only``
        # to the placed carriers and ``_CLIP``, then ``_CLIP`` again). Every ground of the
        # negotiation was the whole layout before, each search clipping it again
        # (negotiation[2]). The state's own copy is the one its searches are handed
        boxes = [net_frames(n)[1] for n in plain]
        if boxes:
            m = 2 * _CLIP + 2
            a0, b0 = min(b[0] for b in boxes) - m, min(b[1] for b in boxes) - m
            a1, b1 = max(b[2] for b in boxes) + m, max(b[3] for b in boxes) + m
            hard = [e for e in hard for x, y in (fkpmod.centre_tile(cat, e),)
                    if a0 <= x < a1 and b0 <= y < b1]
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
                        hard_near[bnet] = unitroute.HostView.inside(hard, bnet, cat)
                    on = hard_near[bnet] + [e for _n, placed in parts for e in placed]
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
            lambda n: ctx.settings_of(n).ground.weight, progress, prior=prior,
            stuck=stuck,
            short_of=lambda n: _lack(js[n]),
            can_ride=can_ride if not alone and any(shares(n) for n in plain) else None,
            clean=clean if not alone else None)
        for n, placed in state.routes.items():
            if id(placed) in said:
                _got, js[n].short, js[n].notes, js[n].gap = said[id(placed)]
        return state

    def route_once(order, unit, done=()):
        """3.0: place compile unit ``unit``'s ``order`` (net names and ribbon keys) once each, in
        order (``done``: the ones placed already, ``lay_lead``); a net that failed gets one
        promoting search (the finish, W10: the group try, the failed net placed again with the
        nets in its way in new orders on a clock, is gone: the nets of a unit negotiate for
        the ground before any is placed). -> passes (1 or 2)."""
        nonlocal ents
        for k, net in enumerate(order):
            if net in done:
                continue
            t0 = time.monotonic()
            ents = place_net(net, ents, k, order, "pass 1")
            landed(net, time.monotonic() - t0)
        # 2.0.78: last, a net still unrouted may promote other nets' belts (its own search only)
        passes = 1
        left = [n for n in order if n in failed and n not in ribs]
        for k, net in enumerate(left):
            passes = 2
            t0 = time.monotonic()
            ents = place_net(net, ents, k, left, "the promoting pass", promo=True)
            landed(net, time.monotonic() - t0)
            if net in failed:
                last_key[net] = key_of(net, ents)      # the ground of its last search
        return passes

    # the router is given no sealed module, so every net is of the one compile unit "" (a unit
    # is the set of nets written in a module, M15): its ribbons and seeded nets are placed first,
    # then its other nets negotiate
    unit_keys = {}
    for key in list(ribs) + [n for n in todo if n not in rib_of]:
        unit_keys.setdefault(_unit(ribs[key].nets[0] if key in ribs else key, sealed),
                             []).append(key)
    nets_of = {u: [m for k in keys for m in (dict.fromkeys(ribs[k].nets) if k in ribs else [k])]
               for u, keys in unit_keys.items()}          # the belt nets placed this run
    standing_of = {}                 # net -> its carriers as they stand (kept, patched, held)
    for e in base.entities.values():
        if e.owner.startswith("~"):
            standing_of.setdefault(e.owner[1:], []).append(e)
    def unit_rank(u):
        return (-(u.count("/") + 1) if u else 1, u)
    units = sorted(set(unit_keys), key=unit_rank)
    gidx = _Buckets(cat, ents)            # 2.1.33: the ground by place, for the per-unit reads
    order, passes = [], 1
    pressure = {}                # R2: unit -> the negotiation's history (the units that negotiated)

    def fluid_key(net, ents):
        """The ground a unit's fluid net is searched on (its frame), as one hash."""
        # 4.0.33: the standing pipes' join tiles are ground too (none: the key as it was)
        stand = tuple(ctx.standing_pipes) if any(ctx.standing_pipes) else ()
        return _ground_key(cat, js[net], ents, net_frames(net)[1], terrain, region_of(net),
                           (limit, budget) + ((stand,) if stand else ())
                           + _search_part(net, ctx=ctx), whole=True, ctx=ctx)

    levels = {}                                      # PLAN-ORGANIC D5: unit -> what it searched
    for u in units:
        place_now = list(nets_of.get(u, ()))           # the belt nets placed this run
        t_level = time.monotonic()
        ring_cache.clear()
        link_cache.clear()
        # the finish, W10: the nets that cannot move (machine-to-machine hands and nothing
        # else, ``stuck``) come first in the unit's order, the rest as before: they place no
        # belt, and the tiles their hands stand on are then ground the others see (hard to a
        # net placed in order, priced in a negotiated round). The claim pre-pass kept those
        # tiles for them before any net was placed
        keys = unit_keys.get(u, [])
        keys = [n for n in keys if n not in ribs and stuck(n)] + \
            [n for n in keys if n in ribs or not stuck(n)]
        keys = _feed_order(js, list(keys))   # 53-lanetrace
        # the unit's ribbons and seeded nets first, on hard ground; then its other nets
        # negotiate for the ground that is left (the ``ground`` setting; "off": each net once, in
        # order, on what the nets before it left), and each negotiated route is placed when its
        # net comes up
        lead = [n for n in keys if n in ribs or n in seeds]
        keys = lead + [n for n in keys if n not in ribs and n not in seeds]
        asking[:] = [m for n in keys for m in
                     (ribs[n].nets if n in ribs else fkpmod.net_names(n))]
        place_lead(lead)
        plain = [n for n in keys[len(lead):] if ctx.settings_of(n).ground.mode != "off"] \
            if ctx.settings_of(u or None).ground.mode != "off" else []
        if plain:
            state = negotiate_unit(plain, list(ents))
            proposed.update({n: (placed, state.how.get(n, ""), state.rides.get(n))
                             for n, placed in state.routes.items()})
            # a net the negotiation found no route for is searched after the routes it did
            # find are placed (the finish, W12: searched at its turn in the order it took the
            # ground of the proposed routes after it, and those nets failed with it)
            lost = [n for n in plain if n not in state.routes]
            keys = [n for n in keys if n not in lost] + lost
            # a host is placed before its riders
            for n in [n for n in keys if n in state.rides]:
                after = [keys.index(h) for h in state.rides[n].hosts if h in keys]
                if after and max(after) > keys.index(n):
                    keys.remove(n)
                    keys.insert(max(after), n)
            hist, pres, rounds = state.record()
            tf = _UnitTurn((0, 0, w, h), 0)
            fw, fh = w, h
            pressure[u] = {
                "module": compiledmod.module_name(flat.name),
                "key": None, "frame": [fw, fh], "rounds": rounds, "pres": pres,
                "tiles": sorted([*tf.tile(t), round(v, 3)] for t, v in hist.items()
                                if 0 <= tf.tile(t)[0] < fw and 0 <= tf.tile(t)[1] < fh)}
        u_order, u_passes = keys, route_once(keys, u, set(lead))
        proposed.clear()
        del strangers[:]
        gidx = _Buckets(cat, ents)
        order += [m for n in u_order for m in (dict.fromkeys(ribs[n].nets) if n in ribs else [n])]
        passes = max(passes, u_passes)
        levels[u] = {"nets": list(place_now), "took": time.monotonic() - t_level}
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
    _check_routed(flat, new, cat, js, order, added, failed, how,
                  (ribs, rib_of, rib_lines), riders)
    for net in sorted(failed):
        if net in rib_of or js[net].fluid:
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
    failed.update(held)
    # 5.0 step 6: the routes that were on the layout before this step (held, manual, outside
    # route --area) get the judge a route placed this run gets, on the layout as it is now. They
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
            failed[net] = (f"{why}; its {count.get(net, 0)} carriers were placed before this "
                           "route step (a held net, or one outside route(area=...)) and "
                           "stand as they are: nothing of it was searched")
        kept = [n for n in kept if n not in planted]
    # the fluid nets outside every sealed unit (3.1.4: a unit's own are placed with the unit)
    fluid_todo = sorted(n for n in js if js[n].fluid and n not in have and n not in kept
                        and js[n].skip is None and n not in abut
                        and n not in added and n not in failed)

    # a fluid net is searched in the whole box: its key is the ground as the fluid router finds it
    # (the fluid nets it places this run are not in it), one hash for all of them
    if fluid_todo:
        world = _ground_key(cat, NetJob(""), list(new.entities.values()), box, terrain, (), (),
                            whole=True, ctx=ctx)
    # P2: where the call prices tunnels (going underground is not asked), a pipe-to-ground pair
    # is priced the same way, so a fluid net keeps to the surface where it can
    ug = ctx.costs.get("ug")
    ug_price = None if not ug or ug == _DEFAULT_COSTS["ug"] else float(ug) / _DEFAULT_COSTS["ug"]
    f_keys = {net: hashlib.sha1(repr((world, js[net].signature(), sorted(js[net].ends()),
                                      "fluid", limit, budget)
                                     # PLAN-FOOTPRINT wave 2: a region is part of its ground
                                     + ((sorted(region_of(net)),) if region_of(net) else ())
                                     + (("ug", ug_price) if ug_price else ())
                                     ).encode()).hexdigest()
              for net in fluid_todo}
    plugin = _fluid_plugin() if fluid_todo else None
    if plugin is not None:
        jump = plugin.JUMP_COST * ug_price if ug_price else None
        f_added, f_how, f_failed = plugin.route(flat, new, cat, fluid_todo, terrain, box, limit,
                                                budget=budget, jobs=js, region_of=region_of,
                                                pipe=ctx.pipe, standing=ctx.standing_pipes,
                                                jump=jump)
        for net in fluid_todo:
            for e in f_added.get(net, ()):
                new.add(e)
        added.update(f_added)
        how.update(f_how)
        failed.update(f_failed)
        for net in f_failed:
            if net in js:
                known[net] = {"key": f_keys.get(net), "why": f_failed[net]}
    xs = [t[0] for e in new.entities.values() for t in fkpmod.tiles_of(cat, e)]
    ys = [t[1] for e in new.entities.values() for t in fkpmod.tiles_of(cat, e)]
    b = new.box or (0, 0, -1, -1)
    new.box = (min(xs + [b[0], 0]), min(ys + [b[1], 0]), max(xs + [w - 1]), max(ys + [h - 1]))
    lines = []
    for net in sorted(js, key=fkpmod.natural_key):
        job = js[net]
        if net in abut:
            if job.direct:
                lines.append(f"routed    {net}: {len(job.direct)} -> "
                             f"{len({c for _d, c in job.direct})}, nothing to place "
                             "(dropped straight in)")
            else:
                n_d, n_c = ((len(flat.nets[net].drivers), len(flat.nets[net].consumers))
                            if job.fluid and net in flat.nets
                            else (job.drivers(), job.consumers()))
                why = ("its boxes join directly" if net in direct_fluid
                       else "its ports meet on one edge")
                lines.append(f"routed    {net}: {n_d} -> {n_c}, nothing to place ({why})")
        elif net in kept:
            lines.append(f"kept      {net}: its carriers are already placed (pinned)")
        elif net in patched:
            lines.append(f"patched   {net}: {patched[net]}")
        elif job.skip:
            lines.append(f"skipped   {net}: {job.skip}")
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
    lines += seal_checks(flat, new, cat)
    lines += port_checks(flat, new, cat)
    lines += _filter_loads(flat, new, cat)
    # 43-hierarchy: a net placed with no carrier (a stored route of nothing) is a pass-through in
    # the summary too: nothing was searched or placed, and nothing will pin it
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
    from .widebal import size_of
    balancers = {ribs[key].nets[0]: size_of(rib_lines[key]) for key in rib_lines
                 if key in ribs and all(n in added for n in ribs[key].nets)
                 and size_of(rib_lines[key])}
    # a net skipped for a design error (a drill's drop tile occupied) is reported with it,
    # not as a bare failure
    for net, job in js.items():
        if job.skip and (net in refused or job.skip.startswith("drop:")) and net not in failed:
            failed[net] = job.skip
    return Routed(new, lines, sorted(set(added) | abut), failed, kept, passes, patched, again,
                  known, {}, sorted(through), pressure, levels, rides=rides, left=[],
                  balancers=balancers)


def seal_checks(flat, lay, cat):
    """crosses-frame (PLAN-MODULES phase 3): a net's carrier inside a sealed module's frame that the net does
    not belong to -- a crossing that is not at a port -- or one of the module's own nets' carriers
    outside its frame. One line per carrier at fault; none when every sealed module is sealed.
    FRAME (2.0.40): an entity of the module's own (a machine, a template's belt) outside its frame.
    A carrier of another sealed module's net on the tiles the two frames share is not a crossing
    (2.0.75: overlapping frames share those tiles).

    5.0: a module's own entities and own nets are judged against its claim (``claim_shape_of``:
    its declaration or territory, the box the router places them in), a foreign net against its
    hull (``frame_shape_of``, what other nets keep out of). The hull in out/frames.json is the
    last compile's: the first compile after a router change re-places the unit and its new carriers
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
                # hull is the last compile's: a unit placed anew on other routes with its inside
                # unchanged (other hands buildable, a router upgrade, --cost) stands in its
                # claim but not in that hull, and every such carrier was a false line for one
                # compile (the hull it records now is the next compile's). So the claim judges it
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
    the source is what someone decided (the recompile then records the pinned tile)."""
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


def _refuse_kept(flat, cat, lay, js, kept_off) -> set:
    """Z5: the nets of ``js`` one of whose own ends needs a piece on a cell of ``kept_off``: the
    belt or pipe at a port (the cell just outside a module's edge port, M16), the belt behind or
    before a named belt, a drill's drop. A search leaves a net's own end cells open to it
    (``_ground``), so such a net is skipped here, with the port and the cell, and never
    searched. A cell something of ``lay`` already stands on is no new piece. -> their names."""
    # TEST: Z5 tests/test_router_keep_off_ends.py
    if not kept_off:
        return set()
    stood = None
    out = set()
    for net, job in js.items():
        if job.skip is not None or _abuts(job):
            continue
        ends = [(owner, row[1][0]) for owner, rows in job.anchors.items()
                for row in rows if len(row) == 2]
        ends += [(key, t) for key, t in job.drops.items()]
        if job.fluid:
            # a fluid end is lost only where every connection of its box is kept off (a tank
            # has several, and a pipe stands at one)
            for key, _item, _side, box in _fluid_plugin()._ends(flat, lay, cat, net):
                at = [c.target for c in box.conns if c.type == "normal"]
                if at and all(tuple(t) in kept_off for t in at):
                    ends += [(key, t) for t in at]
        hit = sorted({(who, tuple(t)) for who, t in ends if tuple(t) in kept_off})
        if not hit:
            continue
        if stood is None:
            stood = {t for e in lay.entities.values() for t in fkpmod.tiles_of(cat, e)}
        hit = [(who, t) for who, t in hit if t not in stood]
        if hit:
            # (the cell is followed by a space: ``unit._unframed`` turns it back, G26)
            said = "; ".join(f"its end at {_port_named(who)} needs a piece on the kept-off cell "
                             f"{t[0]},{t[1]} (Z5)" for who, t in hit)
            job.skip = f"{said}: nothing is built there, so free the cell or move the port"
            out.add(net)
    return out


def _port_named(owner: str) -> str:
    """The port an end of a job is called by, from its anchor's name (``@tap.i0#in.p``: the port
    ``tap.i0``; ``@.a#in.p``: the design's port ``a``)."""
    if not owner.startswith("@"):
        return owner
    name = owner[1:].removesuffix(".p").removesuffix("/p")
    return name.removesuffix("#in").removesuffix("#out").lstrip(".")


def _abuts(job):
    """A net whose one driver's belt points straight into its one consumer's first belt: two
    ports meeting on one edge (2.0.48, a stack's cells). It is connected and places nothing."""
    if job.direct and not (job.taps or job.sources or job.starts or job.goals):
        return True                     # 3.0: every driver drops straight into its consumer
    if job.taps or job.sources or len(job.starts) != 1 or len(job.goals) != 1:
        return False
    (st, sh), (gt, gh) = job.starts[0], job.goals[0]
    return sh == gh and tuple(st) == (gt[0] + _DX[gh], gt[1] + _DY[gh])


#: the wall round a ``within`` region: wider than the longest underground jumps
def _regions_of(flat):
    """``region_of`` for ``flat``: the cells each net is kept off (M14, pass 43: a net written
    inside a module that states an area keeps off every cell outside it,
    ``fk.router.ground.pose``), none for the others."""
    regions = getattr(flat, "_regions", None) or {}
    if not regions:
        return _no_region

    def region_of(net, ends=None):
        got = set()
        for m in fkpmod.net_names(net) or [net]:
            got |= regions.get(m, frozenset())
        return frozenset(got) if got else regions.get(net, frozenset())
    return region_of


def _no_region(net, ends=None):
    """The tiles a footprint keeps ``net`` off (``region_of``): none, the router is given no
    footprint (the design's keep-off cells are blocked ground, Z5)."""
    return frozenset()


def _check_routed(flat, new, cat, js, order, added, failed, how, ribbons=None, rode=()):
    """Check newly routed nets once with ``_judge``. A leak, overlap, facing underground, foreign
    lane item, or disconnected route is a search defect: its carriers are removed and the net is
    failed immediately with the judge's reason (never silently retried around). A soft ``ug-order``
    build-order warning is kept as placed and noted in ``how``."""
    ribs, rib_of, rib_lines = ribbons or ({}, {}, {})
    mine = [n for n in order if n in added]
    bad = _judge(flat, new, cat, mine, js)
    if not bad:
        return
    seen = set()
    for net in sorted(bad, key=order.index):
        reason, _tiles = bad[net]
        if net in rib_of:
            key = rib_of[net]
            if key in seen:
                continue
            seen.add(key)
            rib = ribs[key]
            why_all = "; ".join(f"{m}: {bad[m][0]}" for m in dict.fromkeys(rib.nets)
                                if m in bad)
            for m in dict.fromkeys(rib.nets):
                for e in added.pop(m, ()):
                    new.entities.pop(e.key, None)
                how.pop(m, None)
            rib_lines.pop(key, None)
            for m in rib.nets:
                failed[m] = f"search defect (ribbon {key}): {why_all}"
            continue
        if reason.startswith(_ORDER_WHY):
            old_how = how.get(net, "")
            how[net] = f"{old_how}; kept with a ug-order end: {reason}".lstrip("; ")
            continue
        for e in added.pop(net):
            del new.entities[e.key]
        how.pop(net, None)
        if hasattr(rode, "take"):
            back = {k: e for k, e in rode.take(net).items() if k in new.entities}
            for k, e in back.items():
                new.entities[k] = e
            for o in {unitroute.route_net_of(k) for k in back}:
                if o in added:
                    added[o] = rode.swap(added[o], back)
        failed[net] = f"search defect: {reason}"

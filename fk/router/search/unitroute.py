"""fkcore.unitroute: one compile unit's nets negotiated for ground (router 5.0, PLAN-ROUTER
step 4; the finish design's W8, W10, W11, W12).

PathFinder: every net of the unit is routed as if alone but for a price. On the hard ground (the
layout, what stands, the unit's ribbons and seeded nets, terrain, claims) a belt may go where
another net's route is, paying; the nets that end up on one resource are routed again at a
higher price, and a tile fought over keeps a history that makes it dearer for every net, until no
two nets clash or the round cap is reached. What still clashes then is placed on hard ground.
Nothing here reads a clock: a unit's result is a function of its jobs, its ground and the fixed
order of its nets.

- ``UnitState``: the unit's ``routes`` (net -> carriers), ``how``, ``failed``, what each route
  holds (``holds``), the history ``hist`` {tile: price}, the last round's ``pres``, the count
  of ``rounds``, who rides whom (``rides``), and the routes every search of a net found
  (``known``: ``Found``).
- ``negotiate(state, order, route)``: the rounds, then ``settle``, ``tighten``, ``give_way``,
  ``ordered``, ``swap``.
- ``clashes(state, ends_of)``: the nets on one resource and the tiles they fight over.
- ``settle(state, order, clash, route)``: the nets still clashing, on hard ground.
- ``tighten(state, order, route)``: each net once more on the ground the others left, kept
  where it places fewer carriers.
- ``give_way(state, order, route, ends_of)``: a net takes a shorter route known for it and the
  nets in its way are placed again, kept where the unit gets cheaper.
- ``ordered(state, order, route)``: the unit once in order, kept where that is cheaper.
- ``swap(state, order, route, ends_of)``: a host and its riders placed again with a rider
  first, kept where the unit gets cheaper.
- ``fits(cat, placed, others, ends)``: a negotiated route against carriers placed after it.
- ``ring_price(rings)``: the static pre-price of the machines' ring tiles.
- ``Soft``: a round's prices, per tile and per tunnel axis.

A resource (PLAN-4.0 N4) is a lane slot ``(x, y, lane)`` for a belt and the tile ``(x, y)`` for
everything else (``holds``). The price is per tile (the search's ``soft`` is): the most of the
tile's slots. Two tunnels on one line clash too (the game would pair their ends wrong); a tile
under a tunnel is no resource of ``holds``, so that has a price of its own: ``Soft.spans``,
per axis, what a tunnel of that axis pays for each tile it passes under that another net's tunnel
of the axis covers (the finish, W12; the kernel's grid takes it from 0.5.7).

The finish, W10: a machine's ring tiles and the tile a hand stands on are ground like any
other. A hand, a link's hand or a splitter's half may stand on a tile another net's route
holds, paying the tile's price (``lanesearch.LaneTree.soft_at``), and the two nets then clash
there like two belts (an inserter's tile is a resource of ``holds``), so two nets on one
machine settle by price. What no route holds yet has no price, so the first nets searched
would take a machine's ring as if they were alone on it: ``ring_price`` is the static
pre-price that stands in for the routes not placed yet (the hands the other nets still ask at
a machine over its free ring tiles), handed in as ``prior``. It replaces the claim pre-pass
(``route._direct_claims``), the arithmetic reserve (``route._leave``) and the group retry.

The finish, W11: other nets' carriers are hosts. ``World`` is what a compile knows of its nets and
machines (items, consumers, what a machine takes, the belt ends); ``HostView`` is one ground
seen through it: ``view(net)`` -> the ``lanesearch.Hosts`` a search of ``net`` may ride (every
belt that stands in the unit with what the lane trace, ``lanes.contents``, puts on each lane:
this net's own item, nothing, or another net's), ``view.mixes(net, placed)`` -> what a route that
rode would mix (the search's own rules judged again on the trace, before the route is kept).
``hands_of`` is the machine-to-machine hand two nets share. ``ride_tag`` / ``with_rider`` write
a rider into a host carrier's ``net=``. ``UnitState`` keeps who rides whom (``rides``,
``riders_of``, ``stale``).

The finish, W12 (negotiation with rides; order effects out). What was measured before it, on
early-mall, compact-mall and redgreen routed in the order of the file and in three shuffled
ones: 150 to 162, 220 to 237 and 308 (two nets unrouted) to 422 carriers. Four things were
found and changed:

- **Round 1 is every net alone.** Each net is searched on the hard ground with no other
  net's route there, and none is placed before all are searched: the start does not depend on
  the order, and every net's shortest route is known (``UnitState.known``) from then on.
- **A net's turn is the cheapest of what is known for it.** In a round a net is searched over
  the soft ground (every other net's tiles at a price) and, where that route pays or the net
  has something to ride, on the other nets' routes as they stand: hard ground, where they
  are its hosts (the design's "hosts in each round are the other nets' current routes"). It
  takes the cheapest at the round's prices of those two and of the routes its earlier
  searches found whose hosts still stand (``UnitState.best``). The search is a greedy tree
  (one leg at a time), not a shortest route: over soft ground it placed 23 carriers through
  priced tiles where on harder ground it had placed 19 clear of them, and two nets met on four
  tiles at 128 a tile to the round cap. With the other answer beside it a net goes round
  where that is cheaper than the price, and a unit that took the eight rounds settles in two
  to six.
- **A tunnel under a tunnel has a price** (``Soft.spans``): redgreen's ``circ`` and ``iron``
  both tunnelled along one row under a line of hands, clashed there every round (no tile of
  theirs was on a tile of the other's), and were settled on hard ground, where two nets
  after them found no way.
- **Only what clashes is placed again.** ``settle`` took up every net from the first clashing
  one on and placed them in order; the nets after it in the order then failed on redgreen. It
  takes up the nets that clash (and the riders whose host moved), the most-ridden first.

A rider whose host moved off the carriers it rides is stale: it clashes, is routed again in the
next round, and is settled with the nets that clash after the last. ``tighten`` and
``give_way`` then work on hard ground with every route standing: a net another rides is not
moved by ``tighten``; ``give_way`` takes its riders up with it.

What is left of the order: the rounds after the first search the nets in order (the first of
two that clash is the first to be offered the way round), and ``settle``, ``tighten``,
``give_way`` and ``ordered`` go through them in order. Measured after: 149 to 156, 218 to 227
and 335 to 343 carriers, every net routed in every order (``tools/route_orders.py``). The 2%
of the design is not reached: what differs between two orders is which of two local optima of
the tree search the unit lands in, and one net's move does not get from one to the other.
``ordered`` (W10's guard) is still kept for that: it wins in some orders.

The finish, target 3 (who hosts and who rides). Two things were found on line11, early-mall,
compact-mall and redgreen in six orders each:

- **No move turned a ride round.** Which of two nets hosts was whichever stood when the
  other was searched; ``tighten`` skips a net another rides and ``give_way`` lifts riders
  only with a net in the way of a known route. ``swap`` takes a host up with its riders and
  places a rider first (compact-mall in one order: 221 -> 192 carriers).
- **A remembered ride was taken unjudged.** A search's ride is judged on the lane trace
  (``HostView.mixes``) before it is kept; a route known from an earlier search was taken
  again where its carriers stood (``stands``), whatever had got onto the lane since. line11
  in three of six orders: ``circ`` rode ``fe_``'s free lane, then ``gw`` took its remembered
  two-carrier ride onto the same lane, gears and circuits mixed to a dead end, 82 carriers
  where the orders that judged every ride placed 93. ``UnitState.sound`` judges it again on
  the ground of now (``clean``), and a rider another net boarded upstream of is placed again
  at the end (``unclean``).

What is left of the order after it (carriers, six orders): line11 89 to 94, early-mall 144 to
145, compact-mall 191 to 202, redgreen 335 to 370. None of what is left is a ride's
direction: redgreen rides nothing, and the rest is which of two routes of one net the tree
search found (redgreen's ``iron`` on 81 against 56).

``route`` is the caller's search: ``route(net, ents, soft) -> (carriers or None, how or why)``
or ``(carriers, how, ride)``, on the ground ``ents`` with the soft prices ``soft`` ({tile:
extra cost} or a ``Soft``; None: hard ground only). ``fkcore.route`` hands in ``_route_one``
over the unit's jobs.
"""
from __future__ import annotations

from . import rows as fkpmod

__all__ = ["NEG_ROUNDS", "NEG_PRES", "NEG_GROW", "NEG_HIST", "UnitState", "holds", "Soft",
           "unblocked", "negotiate", "clashes", "settle", "tighten", "ordered", "swap", "fits",
           "ring_price", "World", "HostView", "Ride", "hands_of", "ride_tag", "with_rider",
           "route_net_of", "HOST_MAX"]

#: rounds, the price of a tile another net holds (x2 each round), the history a contested tile adds
NEG_ROUNDS, NEG_PRES, NEG_GROW, NEG_HIST = 8, 1.0, 2.0, 1.0
#: passes of ``tighten`` at most (a pass in which no net got shorter is the last)
TIGHTEN_PASSES = 4


def holds(cat, placed, riding=()):
    """(the resources a net's carriers hold, the resources they forbid another net: those, the
    tiles their belts point into, the tiles their hands reach; their tunnels' spans per axis) --
    ``route._ground``'s and ``route._ug_spans``' rules for one net. PLAN-4.0 N4: a belt's
    resource is a lane slot ``(x, y, lane)`` for each lane its ``net=`` holds (``A|B`` both,
    ``A|`` the left, a V1 net both); everything else (an underground, a splitter, an inserter, a
    front tile, a hand's reach) is the tile ``(x, y)``, and a tile forbidden holds both its
    slots. Two nets holding one belt tile on different lanes do not clash: a rider on a host's
    free lane places no carrier of its own there (its hold is the slot it rides; a belt placed there
    is an entity and forbids the whole tile). ``riding`` (the finish, W11): the host tiles the
    net rides or shares a hand at: its belt points into one and its hand picks off one on
    purpose, so those are no tiles it forbids the host."""
    from . import route as routemod
    on, forbid = set(), set()
    riding = set(riding)
    for e in placed:
        ts, fs, hs, _ins = routemod._ent_ground(cat, e)
        if e.name == "transport-belt":
            lanes = fkpmod.net_lanes(e.attrs.get("net"))
            held = [ln for ln in ("L", "R") if lanes is None or lanes.get(ln)]
            on.update((t[0], t[1], ln) for t in ts for ln in held)
        else:
            on.update(ts)
        forbid.update(ts)
        forbid.update(t for t in fs if t not in riding)
        forbid.update(t for t in hs if t not in riding)
    return on, forbid, routemod._ug_spans(cat, placed)


class Soft(dict):
    """A round's soft ground: {tile: extra cost} of the tiles other nets' routes hold, and
    ``spans`` ({tile: extra cost} per axis): what a tunnel of that axis pays for each tile it
    covers (its two ends and what is hidden between them) that another net's tunnel of the
    same axis covers. The finish, W12: two tunnels on one line clash (the game would pair
    their ends wrong) and no tile of ``holds`` says so, so until the span had a price two
    nets under one row of hands met there every round to the cap."""

    def __init__(self, tiles=(), spans=None):
        super().__init__(tiles)
        self.spans = spans if spans is not None else ({}, {})

    def __bool__(self):
        return bool(len(self) or self.spans[0] or self.spans[1])

    def without(self, blocked):
        """This ground with no tile of ``blocked`` (a tile the net's own ground blocks stays
        blocked)."""
        return Soft({t: c for t, c in self.items() if t not in blocked}, self.spans)


def unblocked(soft, blocked):
    """``soft`` ({tile: cost}, a ``Soft`` or None) without the tiles of ``blocked``."""
    if not soft:
        return soft
    if isinstance(soft, Soft):
        return soft.without(blocked)
    return {t: c for t, c in soft.items() if t not in blocked}


def ring_price(rings):
    """{tile: price} the static pre-price of machines' ring tiles for one net (the finish,
    W10). ``rings``: [(the free tiles of one ring of one machine, the hands the other nets
    with no route yet ask on that ring)]. Every tile of a ring pays ``NEG_PRES`` times the
    hands asked over the free tiles, at most ``NEG_PRES`` (a ring asked for whole costs what a
    tile one net holds costs in the first round); a tile on two machines' rings pays both. A
    prior, not a reserve: a net that needs the tile takes it and pays, and once the other
    nets have routes the prices are theirs (``UnitState.soft``)."""
    out = {}
    for tiles, asked in rings:
        if asked <= 0 or not tiles:
            continue
        p = NEG_PRES * min(1.0, asked / len(tiles))
        for t in tiles:
            out[t] = out.get(t, 0.0) + p
    return out


# -- the finish, W11: what stands is a host ------------------------------------------------------
#: a unit with more entities than this in its frame offers no hosts (its lane trace is read
#: for every search on hard ground; a level that big is a design finding, the ``flat`` line)
HOST_MAX = 1500
_BELTS = ("transport-belt", "underground-belt", "splitter")
_DX4, _DY4 = (0, 1, 0, -1), (-1, 0, 1, 0)
_ME, _EMPTY, _FOREIGN = 1, 0, 255          # ``lanesearch``'s ids for a plain net's job


def ride_tag(tag, net, on_left, on_right):
    """The ``net=`` of a host belt once ``net`` rides its left and / or right lane: written by
    lane as a pair's is (``A`` ridden on the right -> ``A|net``; ``A|`` -> ``A|net``). The
    lane the rider is on is the rider's: a plain host (no lanes written) keeps the other."""
    lanes = fkpmod.net_lanes(tag)
    names = fkpmod.net_names(tag)
    if lanes is None:
        lanes = {"L": [] if on_left else list(names), "R": [] if on_right else list(names)}
        if on_left and on_right:
            lanes = {"L": list(names), "R": list(names)}       # (never: a host has its lane)
    out = {}
    for ln, on in (("L", on_left), ("R", on_right)):
        got = list(lanes.get(ln) or ())
        if on and net not in got:
            got.append(net)
        out[ln] = got
    return fkpmod.pair_net("+".join(out["L"]), "+".join(out["R"]))


def with_rider(e, net, lanes=None):
    """Carrier ``e`` of another net carrying ``net`` too: a copy. A hand's ``net=`` names the
    nets joined as a pair's hands are (``fkp.hand_net``); a belt's (``lanes`` (on the left,
    on the right)) is written by lane (``ride_tag``)."""
    if lanes is not None:
        tag = ride_tag(e.attrs.get("net"), net, bool(lanes[0]), bool(lanes[1]))
    else:
        names = fkpmod.net_names(e.attrs.get("net"))
        tag = fkpmod.hand_net("+".join(names + [n for n in [net] if n not in names]))
    return fkpmod.Entity(e.key, e.name, e.cell, e.dir, dict(e.attrs, net=tag))


def hands_of(cat, sources, taps, placed_by, items=None):
    """{(driver, consumer): (net, key)} the hands other nets placed (``placed_by`` {net: its
    carriers}) that pick from one of the driver machines ``sources`` {key: rect} and drop into
    one of the consumer machines ``taps`` {key: rect} (Rory 11-11: one inserter when a source
    and a dest are a tile apart, whatever nets want it). A hand into a machine takes what that
    machine takes, so it carries this net's items too. One with a filter (a committed route's,
    ``route._filter_loads``; a gated net's) is shared only when the filter holds every one of
    ``items`` (the net's): a filter is never widened."""
    from fk.facts import arms as armsmod
    import math
    out = {}
    if not sources or not taps:
        return out

    def inside(t, r):
        return r[0] <= t[0] < r[2] and r[1] <= t[1] < r[3]
    for other in sorted(placed_by):
        for e in placed_by[other]:
            if not cat.has_entity(e.name) or cat.kind(e.name) != "inserter":
                continue
            if "filter" in e.attrs and (not items or not set(items) <= set(
                    str(e.attrs["filter"]).split("|"))):
                continue
            pd = armsmod.tiles(e.name, e.dir, e.attrs, fkpmod.centre_tile(cat, e))
            if pd is None:
                continue
            for sk, sr in sources.items():
                if not inside(pd[0], sr):
                    continue
                for tk, tr in taps.items():
                    if inside(pd[1], tr):
                        out.setdefault((sk, tk), (other, e.key))
    return out


class Ride:
    """What one net's route rides: ``belts`` [(host tile, (on the left lane, on the right))]
    the host belts its items are on, ``lent`` [(tile, hand key)] the other nets' hands that
    serve its machines there, ``hands`` [(owner net, hand key)] the machine-to-machine hands
    it shares, ``hosts`` the nets those carriers are of, ``tiles`` the host tiles (what its
    own belts point into and its own hands pick off on purpose)."""

    def __init__(self, belts=(), lent=(), hands=(), key_at=None):
        key_at = key_at or {}
        self.belts = sorted((tuple(t), (bool(ln[0]), bool(ln[1]))) for t, ln in belts)
        self.lent = sorted((tuple(t), key) for t, key in lent)
        self.hands = sorted((o, k) for o, k in hands)
        self.tiles = {t for t, _ln in self.belts} | {t for t, _k in self.lent}
        #: host tile -> the key of the belt that stands there
        self.keys = {t: key_at[t] for t, _ln in self.belts if t in key_at}
        self.hosts = {o for o, _k in self.hands} | {
            n for n in map(route_net_of, list(self.keys.values())
                           + [k for _t, k in self.lent]) if n is not None}
        self.seen = {}
        #: carrier key -> (name, x, y, dir) as it stood when the route was searched
        self.need = {}

    def carriers(self):
        """The keys of every carrier of another net the route rides or shares."""
        return sorted(set(self.keys.values()) | {k for _t, k in self.lent}
                      | {k for _o, k in self.hands})

    @staticmethod
    def _whose(key):
        """The net whose route carrier ``key`` is, or the instance a template's belt is of."""
        return route_net_of(key) or key.rsplit("/", 1)[0]

    def stretches(self):
        """[(host net or key owner, [tiles])] the belts ridden, one run of touching tiles of
        one host each (the report's ``shared`` lines)."""
        left, out = dict(self.keys), []
        for t in sorted(left):
            if t not in left:
                continue
            who = self._whose(left[t])
            run, todo = [], [t]
            while todo:
                q = todo.pop()
                if q not in left or self._whose(left[q]) != who:
                    continue
                del left[q]
                run.append(q)
                todo += [(q[0] + 1, q[1]), (q[0] - 1, q[1]), (q[0], q[1] + 1), (q[0], q[1] - 1)]
            out.append((who, sorted(run)))
        return out

    def __bool__(self):
        return bool(self.belts or self.lent or self.hands)


class World:
    """What a compile knows that a host is read against: per net its items and consumer
    machines, per machine what it takes (None: anything, a chest) and makes, every net's
    driver belt ends (the lane trace's seeds, as ``pairs._lanes_hold`` seeds them) and belt
    end goals (another net's is where a ride would leave with that net). ``flow_of(net)``:
    what flows through it as the design asks, items/s, or None (``route._net_flow``)."""

    def __init__(self, cat, flat, js, flow_of=None):
        self.cat = cat
        self.flow_of = flow_of or (lambda net: None)
        self.items = {n: frozenset(i for i in net.items if not cat.is_fluid(i))
                      for n, net in flat.nets.items()}
        self.consumers = {n: frozenset(k for k, _i in net.consumers)
                          for n, net in flat.nets.items()}
        # what a hand puts in, as the game lets it (a furnace any ore it smelts, a burner any
        # fuel: ``Catalog.hand_takes``), not the model's recipe
        self.takes = {k: cat.hand_takes(m.prototype, m.takes) for k, m in flat.machines.items()}
        self.makes = {k: [i for i in m.makes if not cat.is_fluid(i)]
                      for k, m in flat.machines.items() if m.makes and not m.extra.get("port")}
        self.starts, self.goals, self.goal_of = [], {}, {}
        self.goal_flow = {}                 # {net: {goal tile: items/s}} (``NetJob.goal_flow``)
        for key, j in js.items():
            if j.fluid or j.skip is not None:
                continue
            self.goal_of[key] = [(tuple(t), int(h)) for t, h in j.goals]
            self.goal_flow[key] = dict(j.goal_flow)
            for part in (j.parts or (j,)):
                names = fkpmod.net_names(part.net) or [part.net]
                items = self.items_of(part.net)
                for t, h in part.starts:
                    self.starts.append((tuple(t), int(h), items))
                for t, _h in part.goals:
                    self.goals.setdefault(tuple(t), set()).update(names)

    def items_of(self, net):
        out = frozenset()
        for n in fkpmod.net_names(net) or [net]:
            out |= self.items.get(n, frozenset())
        return out

    def consumers_of(self, net):
        out = frozenset()
        for n in fkpmod.net_names(net) or [net]:
            out |= self.consumers.get(n, frozenset())
        return out

    def accepts(self, machine, item):
        if machine not in self.takes:
            return True
        takes = self.takes[machine]
        return takes is None or item in takes


def _filter_of(e):
    flt = e.attrs.get("filter")
    if not flt:
        return None
    return frozenset(x.strip() for x in str(flt).replace(",", "|").split("|") if x.strip())


def route_net_of(key):
    """The net whose route carrier ``key`` is (``~net/b3`` -> ``net``), or None."""
    return key[1:].rsplit("/", 1)[0] if key.startswith("~") and "/" in key else None


def _past_ends(g, goals):
    """The keys of the player's carriers (no route's) that the belt ends ``goals`` [(tile,
    heading)] lead into, followed on along the graph ``g``: what a net brings to its belt end
    goes on there as the consumer's (pass 38)."""
    out, todo = set(), []
    for t, h in goals:
        k = g.at.get((t[0] + _DX4[h], t[1] + _DY4[h]))
        if k is not None:
            todo.append(k)
    while todo:
        k = todo.pop()
        if k in out or route_net_of(k) is not None or k not in g.nodes \
                or g.nodes[k].kind not in _BELTS:
            continue
        out.add(k)
        todo += [b for b, _via in g.succ.get(k, ())]
    return out


class HostView:
    """One ground of one unit, as the nets searched on it may share it.

    ``ents``: the ground (what stands and every other net's route as it is now), ``box`` the
    unit's frame, ``nets`` the unit's nets: only their route carriers are entered (a sealed
    child's belts, a template's and a port's are never another net's to ride; a template's
    belt of the net's own is its own, ``Hosts.alias``). ``view(net)`` -> ``lanesearch.Hosts``
    or None (nothing to ride, a unit over ``HOST_MAX``, a net with no items). One lane trace
    a ground (``lanes.contents`` from what the machines make and the driver belt ends carry:
    what is on a lane is what flows there, never what a ``net=`` says)."""

    def __init__(self, world, ents, box, nets, most=HOST_MAX):
        self.world, self.nets = world, frozenset(nets)
        self.near = self.inside(ents, box, world.cat)
        self.ok = (most is None or len(self.near) <= most) and any(
            e.name in _BELTS for e in self.near)
        self._trace, self._hosts = None, {}

    @staticmethod
    def inside(ents, box, cat):
        """The entities of ``ents`` a view of the frame ``box`` holds (one tile round it)."""
        x0, y0, x1, y1 = box
        return [e for e in ents for x, y in (fkpmod.centre_tile(cat, e),)
                if x0 - 1 <= x < x1 + 1 and y0 - 1 <= y < y1 + 1]

    def _traced(self, more=()):
        from . import connect as connectmod
        from . import lanes as lanesmod
        world = self.world
        ents = self.near + list(more)
        g = connectmod.graph(ents, world.cat)
        lg = lanesmod.build(g, world.cat)
        makes = {k: v for k, v in world.makes.items() if k in g.nodes}
        seeds = []
        for t, h, items in world.starts:
            key = g.at.get((t[0] - _DX4[h], t[1] - _DY4[h]))
            if (key, "L") not in lg.nodes:
                key = g.at.get(t)
            if (key, "L") in lg.nodes and items:
                seeds += [((key, "L"), items), ((key, "R"), items)]
        have = lanesmod.contents(lg, world.cat, makes=makes, seeds=seeds,
                                 filters=lanesmod.filters_of(ents, world.items))
        return g, have, {e.key: e for e in ents}

    def trace(self):
        if self._trace is None:
            self._trace = self._traced()
        return self._trace

    def __call__(self, net):
        if not self.ok:
            return None
        if net not in self._hosts:
            self._hosts[net] = self._build(net)
        return self._hosts[net]

    def _picks(self, g, by_key, net, mine, cons, tiles):
        """(poison tiles, lent {machine: {tile: (hand name, key)}}, every tile picked from)
        among the belt ``tiles``: the hands that are not ``net``'s own."""
        world = self.world
        poison, lent, picked = set(), {}, set()
        for key, n in g.nodes.items():
            if n.kind != "inserter" or route_net_of(key) == net:
                continue
            pd = g.inserter_tiles(key)
            if pd is None:
                continue
            pick, drop = tuple(pd[0]), tuple(pd[1])
            if pick not in tiles:
                continue
            picked.add(pick)
            flt = _filter_of(by_key[key])
            if flt is not None and not (mine & flt):
                continue                    # it leaves this net's items on the belt
            dst = g.at.get(drop)
            if dst not in world.takes:
                poison.add(pick)            # onto a belt, or into something no net names
                continue
            if not any(world.accepts(dst, i) for i in mine):
                continue
            if dst in cons:
                lent.setdefault(dst, {})[pick] = (n.name, key)
            else:
                poison.add(pick)
        return poison, lent, picked

    def _over_lane(self, g, net, tiles):
        """The tiles of ``tiles`` where ``net`` may not board (H1, N2): a rider has one lane of
        its host from there on, and the belt ends of its own past that tile ask more than the
        lane carries. An ore net of 15/s boards the coal's belt after the coal has split, never
        before."""
        # TEST: H1 N2 tests/test_router_end_lanes.py (one lane order: ore above a lane's rate)
        from .lanes import lane_rate
        asks = {t: r for t, r in self.world.goal_flow.get(net, {}).items() if r > 0}
        if len(asks) < 2:
            return set()
        past = {}                           # {carrier key: the net's ends on it or past it}
        for t in asks:
            seen, todo = set(), [g.at.get(t)]
            while todo:
                k = todo.pop()
                if k is None or k in seen or k not in g.nodes or g.nodes[k].kind not in _BELTS:
                    continue
                seen.add(k)
                past.setdefault(k, set()).add(t)
                todo += [a for a, _via in g.pred.get(k, ())]
        out = set()
        for k, ts in past.items():
            n = g.nodes[k]
            if self.world.cat.has_entity(n.name) and sum(asks[t] for t in ts) > \
                    lane_rate(self.world.cat, n.name) * (1 + 1e-6):
                out |= {(int(t[0]), int(t[1])) for t in n.tiles}
        return out & tiles

    def _build(self, net):
        from . import lanesearch as ls
        from .lanes import lane_rate
        world = self.world
        mine = world.items_of(net)
        if not mine:
            return None
        g, have, by_key = self.trace()
        my_names = set(fkpmod.net_names(net)) | {net}
        cons = world.consumers_of(net)
        rows, owner, spare, lane_items, open_ = [], {}, {}, {}, False
        for key, n in g.nodes.items():
            if n.kind not in _BELTS:
                continue
            who = route_net_of(key)
            if who is not None and (who in my_names):
                continue                    # its own carriers are its tree, not its hosts
            names = fkpmod.net_names(n.net)
            li = [have.get((key, ln), frozenset()) for ln in ("L", "R")]
            if who is not None and who in self.nets:
                tagl = fkpmod.net_lanes(n.net)
                known = bool(li[0] or li[1])       # nothing traced: its feed is not known
                ids = []
                for k, ln in enumerate("LR"):
                    if li[k]:
                        ids.append(_ME if (my_names & set(names)) and li[k] <= mine
                                   else _FOREIGN)
                    elif not known or (tagl is not None and not set(tagl.get(ln) or ())
                                       <= my_names):
                        # (a lane written for this net with nothing on it: a host that
                        # stands from a compile in which this net rode it)
                        ids.append(_FOREIGN)
                    else:
                        ids.append(_EMPTY)
            elif who is None and names and set(names) <= my_names:
                ids = [_EMPTY if not li[k] else (_ME if li[k] <= mine else _FOREIGN)
                       for k in (0, 1)]
            else:
                ids = [_FOREIGN, _FOREIGN]
            if who is not None and _EMPTY in ids:
                open_ = True
            kind = "splitter" if n.kind == "splitter" else "belt" \
                if n.kind == "transport-belt" else ("ug_in" if n.ug == "in" else "ug_out")
            rate = lane_rate(world.cat, n.name) if world.cat.has_entity(n.name) else 0.0
            for t in n.tiles:
                t = (int(t[0]), int(t[1]))
                rows.append((t, n.dir // 4, kind, tuple(ids)))
                owner[t] = tuple(names)
                lane_items[t] = li
                spare[t] = tuple(rate if i == _EMPTY else 0.0 for i in ids)
        tiles = {r[0] for r in rows}
        poison, lent, picked = self._picks(g, by_key, net, mine, cons, tiles)
        poison |= self._over_lane(g, net, tiles)
        # the belts of the net's own that stand behind a belt end of it (a template's feed):
        # entered from the side up to the first tile a hand picks from, where the net's flow
        # is known to fit one lane (a side-load puts it all on the near lane)
        alias = {}
        flow = world.flow_of(net)
        lane = lane_rate(world.cat, "transport-belt")
        for gt, gh in (world.goal_of.get(net, ()) if flow is not None and flow <= lane + 1e-9
                       else ()):
            got, t = set(), (gt[0] + _DX4[gh], gt[1] + _DY4[gh])
            for k in range(32):
                key = g.at.get(t)
                n = g.nodes.get(key) if key is not None else None
                if n is None or n.kind != "transport-belt" or key.startswith("~") \
                        or not n.net or not set(fkpmod.net_names(n.net)) <= my_names \
                        or (k == 0 and n.dir // 4 != gh) or t in poison:
                    break
                got.add(t)
                if t in picked:
                    break
                t = (t[0] + _DX4[n.dir // 4], t[1] + _DY4[n.dir // 4])
            if got:
                alias[(gt, gh)] = got
        if not open_ and not alias:
            return None
        ends = {t for t, names in world.goals.items() if t in tiles and not names & my_names}
        no_pick = {}
        for m in cons:
            bad = set()
            for t in tiles:
                for k in (0, 1):
                    other = lane_items[t][k] - mine
                    if not other:
                        continue
                    if any(world.accepts(m, i) and not any(
                            i in world.items.get(y, ()) and m in world.consumers.get(y, ())
                            for y in owner[t]) for i in other):
                        bad.add(t)
            if bad:
                no_pick[m] = bad
        hosts = ls.Hosts(rows, ends, poison, lent, no_pick, owner, spare, alias)
        hosts.key_at = {(int(t[0]), int(t[1])): key for key, n in g.nodes.items()
                        if n.kind in _BELTS for t in n.tiles}
        return hosts

    def mixes(self, net, placed):
        """What ``net``'s route ``placed`` (its own carriers) would mix where it rides, by the
        lane trace of the ground with it: its items on a lane of another net's carrier that
        holds something else, its items picked there by a hand into a machine that takes
        them and is no consumer of the net, its items on another net's belt end, another
        net's items on a belt of its own. -> [words]; [] where the ride is clean."""
        world = self.world
        mine = world.items_of(net)
        if not mine:
            return []
        _g0, have0, _b0 = self.trace()
        g, have, by_key = self._traced(placed)
        own = {e.key for e in placed}
        my_names = set(fkpmod.net_names(net)) | {net}
        cons = world.consumers_of(net)
        out, new = [], set()
        for (key, ln), items in sorted(have.items()):
            if ln not in ("L", "R"):
                continue
            if key in own:
                if items - mine:
                    out.append(f"{', '.join(sorted(items - mine))} would get onto {key}")
                continue
            got = items & mine
            if not got or got <= have0.get((key, ln), frozenset()):
                continue
            new.add(key)
            if items - mine:
                out.append(f"{', '.join(sorted(got))} would share a lane of {key} with "
                           f"{', '.join(sorted(items - mine))}")
        # pass 38 (F1, H1): past a belt end of the net's own its items are the end's (the
        # player's belts behind a consumer end carry them on into its machine)
        new -= _past_ends(g, world.goal_of.get(net, ()))
        tiles = {(int(t[0]), int(t[1])) for key in new for t in g.nodes[key].tiles}
        for t in sorted(tiles):
            names = world.goals.get(t)
            if names and not names & my_names:
                out.append(f"it would ride to the belt end of {', '.join(sorted(names))} at "
                           f"{t[0]},{t[1]}")
        poison, _lent, _picked = self._picks(g, by_key, net, mine, cons, tiles)
        for key, n in g.nodes.items():
            if n.kind == "inserter" and key not in own:
                pd = g.inserter_tiles(key)
                if pd is not None and tuple(pd[0]) in poison:
                    out.append(f"{key} would pick it off {pd[0][0]},{pd[0][1]} into "
                               f"{g.at.get(tuple(pd[1])) or 'nothing'}")
        return out


#: the routes remembered for a net (``UnitState.known``)
KNOWN_MAX = 6


class Found:
    """One route a search found for a net: ``got`` its carriers, ``how`` the search's line,
    ``ride`` what it rides (a ``Ride`` or None), ``lacks`` the machines it leaves short,
    ``shape`` its carriers by place (two searches that find one route find one ``Found``)."""

    def __init__(self, got, how="", ride=None, lacks=0):
        self.got, self.how, self.ride, self.lacks = got, how, ride, lacks
        self.shape = tuple(sorted((e.name, e.cell, e.dir or 0) for e in got))
        self._holds = None

    def holds(self, cat):
        if self._holds is None:
            self._holds = holds(cat, self.got, self.ride.tiles if self.ride else ())
        return self._holds


class Ground(list):
    """A ground ``UnitState.ground`` builds: the hard ground and the other nets' routes, with
    ``parts`` ((net, its route), ...) in order. ``key`` names it by the routes it holds (the
    route lists by identity, as the negotiation keeps them: a route is never changed in place),
    so a cache over grounds (``route.negotiate_unit``: the lane traces and the searches) keys
    on the few routes and holds them, not the whole layout (review, negotiation[2]: a tuple of
    every entity's id, and the ground itself kept with it, for every ground of a unit)."""

    def __init__(self, ents, parts):
        super().__init__(ents)
        self.parts = parts
        self.key = tuple((n, id(placed)) for n, placed in parts)


class UnitState:
    """One unit's negotiation: the routes as they stand and what they hold.

    ``hard``: the entities no net of the unit may move. ``routes`` {net: carriers}, ``how``
    {net: the search's line}, ``failed`` {net: why}. ``holds`` {net: ``holds()`` of its route};
    ``total`` {resource: how many nets' routes forbid it}. ``hist`` {tile: history price};
    ``pres`` the last round's price of a held tile; ``rounds`` the rounds run; ``settled`` the
    nets placed on hard ground after the last round; ``tightened`` the nets a last search on the
    others' ground made shorter."""

    def __init__(self, cat, hard=()):
        self.cat = cat
        self.hard = list(hard)
        self.routes, self.how, self.failed = {}, {}, {}
        self.holds, self.total = {}, {}
        #: per axis {tile: how many nets' tunnels of that axis pass under it}
        self.tunnels = ({}, {})
        self.hist, self.pres, self.rounds = {}, NEG_PRES, 0
        self.settled, self.tightened, self.in_order = [], [], False
        #: net -> the machines its route leaves short (``lacks(net)`` right after its search)
        self.short, self.lacks = {}, None
        #: net -> the ``Ride`` of its route (the finish, W11), where it rides
        self.rides = {}
        #: how many times a route was placed or taken up: the ground of every other net
        self.moves = 0
        #: net -> [``Found``] the routes its searches found, the shortest first (``learn``)
        self.known = {}
        self._at, self._hard_at = (-1, {}), None
        #: ``clean(net, carriers, ground) -> bool``: a route that rides mixes nothing on that
        #: ground (``HostView.mixes``), and the nets in their fixed order (``negotiate``)
        self.clean, self.order, self._clean = None, None, {}

    def riders_of(self, net):
        """The nets whose routes ride ``net``'s carriers."""
        return sorted(r for r, ride in self.rides.items() if net in ride.hosts)

    def stale(self):
        """The riders whose host was placed again (or taken up) since they rode it, and no
        longer has the carriers they ride as they were (``stands``)."""
        return sorted(r for r, ride in self.rides.items()
                      if any(self.routes.get(h) is not was for h, was in ride.seen.items())
                      and not (ride.need and self.stands(ride)))

    def unclean(self):
        """The riders whose route, as the routes stand, mixes where it rides (``clean``): a
        net that took a lane after the rider did (boarding upstream of it, where the lane
        was still empty) is one the rider's own search never saw."""
        if self.clean is None:
            return set()
        return {r for r, ride in self.rides.items() if ride.belts
                and not self.clean(r, self.routes[r], self.ground(r, self.order))}

    def _carrier(self, key):
        """The carrier ``key`` as it stands now: on the hard ground, or of a route."""
        if self._at[0] != self.moves:
            self._at = (self.moves, {e.key: e for placed in self.routes.values() for e in placed})
        e = self._at[1].get(key)
        if e is None:
            if self._hard_at is None:
                self._hard_at = {e.key: e for e in self.hard}
            e = self._hard_at.get(key)
        return e

    def stands(self, ride):
        """True where every carrier ``ride`` rides stands as it did when its route was
        searched (``Ride.need``; a ride that names none: every host of it has a route)."""
        if not ride:
            return True
        if not ride.need:
            return all(h in self.routes for h in ride.hosts)
        for key, was in ride.need.items():
            e = self._carrier(key)
            if e is None or (e.name, e.cell, e.dir) != was:
                return False
        return True

    def sound(self, net, found):
        """True where the route ``found`` of ``net`` can be taken as the routes stand now: the
        carriers it rides stand (``stands``), and riding them still mixes nothing
        (``clean``). A ride is judged on the lane trace when it is searched; a route
        remembered from an earlier search is judged again on the ground of now, where
        another net may have taken the lane since (line11: ``gw``'s ride on ``fe_``'s free
        lane, found before ``circ`` rode it, was taken again after, gears and circuits on
        one lane with no judge asked; the search itself refuses that lane)."""
        ride = found.ride
        if not self.stands(ride):
            return False
        if not ride or not ride.belts or self.clean is None:
            return True
        key = (net, id(found))
        got = self._clean.get(key)
        if got is None or got[0] != self.moves or got[2] is not self.routes.get(net):
            # (the ground of a net is every other route: it is the same while none moved
            # and the net's own route is the same)
            ok = bool(self.clean(net, found.got, self.ground(net, self.order)))
            got = self._clean[key] = (self.moves, ok, self.routes.get(net), found)
        return got[1]

    def learn(self, net, got, how="", ride=None, lacks=None):
        """A search of ``net`` found ``got``: remembered among its ``known`` routes (the
        ``KNOWN_MAX`` that leave the fewest machines short on the fewest carriers; one shape
        once) -> its ``Found``. The route just found is always kept, the worst other one going in
        its place: it is the one the caller takes next (``best``), and a route found on hard
        ground is by nature longer than the ones found alone (review, negotiation[1]: cut at
        once, its net was lifted as failed with the search's own line as the reason)."""
        if lacks is None:
            lacks = self.lacks(net) if self.lacks is not None else 0
        found = Found(got, how, ride, lacks)
        rows = self.known.setdefault(net, [])
        for old in rows:
            if old.shape == found.shape and bool(old.ride) == bool(ride):
                return old
        rows.append(found)
        rows.sort(key=lambda f: (f.lacks, len(f.got)))
        if rows.index(found) >= KNOWN_MAX:
            rows.remove(found)
            rows[KNOWN_MAX - 1:] = [found]
        del rows[KNOWN_MAX:]
        return found

    def longer(self, net):
        """True where ``net``'s route places more carriers than the shortest known for it."""
        rows = self.known.get(net)
        return bool(rows) and len(self.routes[net]) > min(len(f.got) for f in rows)

    def clear(self, net, found, ends_of):
        """True where the route ``found`` of ``net`` clashes with no other net's route as
        they stand (``clashes``' rule, for one route that is not placed)."""
        on, forbid, spans = found.holds(self.cat)
        mine = self.holds.get(net)
        own = mine[1] if mine is not None else ()
        own_spans = mine[2] if mine is not None else ((), ())
        ends = set(ends_of(net))
        total = self.total
        for res in on:
            t = (res[0], res[1])
            if t in ends:
                continue
            for r in ((res, t) if len(res) == 3 else (res,)):
                if total.get(r, 0) - (r in own) > 0:
                    return False
        for ax in (0, 1):
            tun = self.tunnels[ax]
            for t in spans[ax]:
                if tun.get(t, 0) - (t in own_spans[ax]) > 0:
                    return False
        return not self.blockers(net, found, ends_of, first=True, back_only=True)

    def blockers(self, net, found, ends_of, first=False, back_only=False):
        """The nets whose routes, as they stand, clash with the route ``found`` of ``net``
        (``clashes``' rule): the ones in its way. ``first``: the first one found is enough.
        ``back_only``: only the nets with a carrier on what ``found`` forbids (``clear`` has
        checked the other way round on the counts)."""
        on, forbid, spans = found.holds(self.cat)
        ends = set(ends_of(net))
        out = set()
        for other, (on2, forbid2, spans2) in self.holds.items():
            if other == net:
                continue
            hit = False
            if not back_only:
                for res in on:
                    t = (res[0], res[1])
                    if t not in ends and (res in forbid2 or t in forbid2):
                        hit = True
                        break
                if not hit:
                    hit = any(t in spans2[ax] for ax in (0, 1) for t in spans[ax])
            if not hit:
                ends2 = None
                for res in on2:
                    t = (res[0], res[1])
                    if res in forbid or t in forbid:
                        if ends2 is None:
                            ends2 = set(ends_of(other))
                        if t not in ends2:
                            hit = True
                            break
            if hit:
                out.add(other)
                if first:
                    break
        return out

    def cost(self):
        """(nets with no route, machines left short, carriers): what the unit's routes cost."""
        return (len(self.failed), sum(self.short.values()),
                sum(len(v) for v in self.routes.values()))

    def best(self, net, soft, ends_of=None, fresh=None):
        """The cheapest route known for ``net`` whose hosts stand: on the soft ground
        ``soft`` (fewest machines short, then what it pays there, ``_paid``); with
        ``ends_of`` instead (hard ground), of the ones that clash with no other route
        (``clear``; ``fresh``, what a search on this very ground just found, is clear), the
        fewest machines short on the fewest carriers. None: none."""
        out, cost = None, None
        for found in self.known.get(net, ()):
            if found is not fresh and not self.sound(net, found):
                continue
            if ends_of is not None:
                if found is not fresh and not self.clear(net, found, ends_of):
                    continue
                c = (found.lacks, float(len(found.got)))
            else:
                c = (found.lacks, _paid(self, found, soft))
            if cost is None or c < cost:
                out, cost = found, c
        return out

    def snapshot(self):
        return (dict(self.routes), dict(self.how), dict(self.failed), dict(self.holds),
                dict(self.total), list(self.settled), dict(self.short), dict(self.rides),
                (dict(self.tunnels[0]), dict(self.tunnels[1])), list(self.tightened))

    def restore(self, was):
        (self.routes, self.how, self.failed, self.holds, self.total, self.settled,
         self.short, self.rides, self.tunnels, self.tightened) = was
        self.moves += 1

    def _hold(self, net, h):
        old = self.holds.pop(net, None)
        total = self.total
        if old is not None:
            for t in old[1]:
                total[t] -= 1
                if not total[t]:
                    del total[t]
            for ax in (0, 1):
                tun = self.tunnels[ax]
                for t in old[2][ax]:
                    tun[t] -= 1
                    if not tun[t]:
                        del tun[t]
        if h is not None:
            self.holds[net] = h
            for t in h[1]:
                total[t] = total.get(t, 0) + 1
            for ax in (0, 1):
                tun = self.tunnels[ax]
                for t in h[2][ax]:
                    tun[t] = tun.get(t, 0) + 1

    def land(self, net, got, how="", ride=None, lacks=None):
        """``net``'s route is ``got`` now; ``ride``: what it rides (a ``Ride``), if anything;
        ``lacks``: the machines it leaves short (None: as its last search left them)."""
        self.failed.pop(net, None)
        self.moves += 1
        self.routes[net], self.how[net] = got, how
        if lacks is None:
            lacks = self.lacks(net) if self.lacks is not None else 0
        self.short[net] = lacks
        if ride:
            ride.seen = {h: self.routes.get(h) for h in ride.hosts}
            self.rides[net] = ride
        else:
            self.rides.pop(net, None)
        self._hold(net, holds(self.cat, got, ride.tiles if ride else ()))

    def lift(self, net, why=None):
        """``net`` has no route (``why``: it failed, for that reason)."""
        self.moves += net in self.routes
        self.routes.pop(net, None)
        self.how.pop(net, None)
        self.short.pop(net, None)
        self.rides.pop(net, None)
        self._hold(net, None)
        if why is not None:
            self.failed[net] = why

    def soft(self, net, pres, weight=1.0):
        """{tile: extra cost} for ``net`` this round: a tile other nets' routes forbid costs
        (1 + history) * (1 + pres * nets there) - 1, times ``weight`` (the net's
        ``ground.weight``)."""
        mine = self.holds[net][1] if net in self.holds else ()
        hist, out = self.hist, Soft()
        for res, n in self.total.items():
            if res in mine:
                n -= 1
            if n > 0:
                t = (res[0], res[1])
                c = ((1.0 + hist.get(t, 0.0)) * (1.0 + pres * n) - 1.0) * weight
                if c > out.get(t, 0.0):
                    out[t] = c
        own = self.holds[net][2] if net in self.holds else ((), ())
        for ax in (0, 1):
            span = out.spans[ax]
            for t, n in self.tunnels[ax].items():
                if t in own[ax]:
                    n -= 1
                if n > 0:
                    span[t] = ((1.0 + hist.get(t, 0.0)) * (1.0 + pres * n) - 1.0) * weight
        return out

    def ground(self, net, order=None):
        """The hard ground ``net`` is placed on when it may not share: ``hard`` and every other
        net's route (in ``order``, where given, so the ground reads the same in every run)."""
        nets = [n for n in (order if order is not None else self.routes) if n in self.routes]
        parts = tuple((n, self.routes[n]) for n in nets if n != net)
        return Ground(self.hard + [e for _n, placed in parts for e in placed], parts)

    def record(self):
        """(history, the last round's pres, rounds): what ``fk layout --from`` seeds its price
        field from (PLAN-ORGANIC R2)."""
        return dict(self.hist), self.pres, self.rounds


def clashes(state, ends_of):
    """(the nets that clash, the tiles they fight over). A clash: a net's carrier on a resource
    another net's route forbids (its own ends excepted: the ground frees those for it), or two
    nets' tunnels overlapping on one axis. ``ends_of(net)`` -> its end tiles."""
    owners, tunnels = {}, ({}, {})
    for net, (_on, forbid, spans) in state.holds.items():
        for res in forbid:
            owners.setdefault(res, []).append(net)
        for ax in (0, 1):
            for t in spans[ax]:
                tunnels[ax].setdefault(t, []).append(net)
    clash, bad = set(), set()
    for a, (on, _forbid, _spans) in state.holds.items():
        ends = set(ends_of(a))
        for res in on:
            t = (res[0], res[1])
            if t in ends:
                continue
            for b in owners.get(res, ()):
                if b != a:
                    clash.add(a)
                    clash.add(b)
                    bad.add(t)
            if len(res) == 3:
                for b in owners.get(t, ()):
                    if b != a:
                        clash.add(a)
                        clash.add(b)
                        bad.add(t)
    for ax in (0, 1):
        for t, nets in tunnels[ax].items():
            if len(set(nets)) > 1:
                clash.update(nets)
                bad.add(t)
    return clash, bad


def negotiate(state, order, route, ends_of, weight_of=None, progress=None, rounds=NEG_ROUNDS,
              prior=None, stuck=None, short_of=None, can_ride=None, clean=None):
    """Negotiate ``order`` (the unit's nets, in their fixed order) on ``state``; -> ``state``.

    Round by round the clashing nets (and the ones that failed) are routed again, ``pres``
    doubling and every contested tile's history growing, until none clashes or ``rounds`` are
    run. Then ``settle`` and ``tighten``.

    A net's turn in a round (the finish, W12) is the cheapest, at the round's prices, of the
    routes known for it (``UnitState.best``): what a search over the soft ground finds (the
    hard ground with every other net's tiles priced), what a search on the other nets' routes
    as they stand finds (they are its hosts: this is where a net rides in a round), and the
    routes its earlier searches found (``UnitState.known``) whose hosts still stand. So a net
    gives way where going round costs less than the price of staying, takes a ride where the
    ride is the cheaper, goes back to a route it had when what pushed it off has left, and
    keeps the route it has where a search finds nothing (a net that cannot move keeps its
    tiles and the others go round it).

    A rider whose host moved off the carriers it rides (``UnitState.stale``) clashes: it is
    routed again in the next round, and settled with the nets that still clash after the
    last. While a route changed in a round, the nets placed on more carriers than the shortest
    route known for them take their turn in the next one too (the net that pushed them off
    may have moved on).

    ``prior(net, routes) -> {tile: price}`` (the finish, W10): the static pre-price for the
    nets with no route in ``routes`` yet (``ring_price``), added to the round's soft ground:
    in round 0 it stands for the nets after ``net`` in the order, later for the ones that
    failed. ``stuck(net)``: the net cannot move (machine-to-machine hands and nothing else);
    ``settle`` places those first. ``short_of(net)``: the machines the net's last search left
    short of what their hands ask (``UnitState.short``): no route that leaves more machines
    short is taken for fewer carriers.

    ``route`` may answer ``(carriers, how, ride)`` (``Ride``: what the route rides).
    ``can_ride(net, ground) -> bool``: sharing is on, and whether a search of ``net`` on
    ``ground`` has anything to ride: then the net is searched on the others' routes in a
    round even where its route over the soft ground pays nothing, and a unit that settled in
    its first round is tightened over the nets with something to ride."""
    order = list(order)
    state.lacks = short_of
    state.clean, state.order = clean, order
    deaf = set()          # the nets a search over ground they may cross at a price found no route for

    def judged(changed):
        """(the nets that clash, the nets of the next round) as the routes stand."""
        clash, bad = clashes(state, ends_of)
        clash |= set(state.stale())
        for t in bad:
            state.hist[t] = state.hist.get(t, 0.0) + NEG_HIST
        return clash, [n for n in order if n in clash or n in state.failed
                       or (changed and n in state.routes and state.longer(n))]

    # round 1: every net as if it were alone on the hard ground (but for the pre-price of the
    # rings the others ask): what it places with nothing in its way, whatever the order. None
    # is placed before all are searched
    state.rounds, state.pres, alone = 1, NEG_PRES, []
    for k, net in enumerate(order):
        if progress is not None:
            progress(0, k, order, net, "negotiate")
        pre = prior(net, {}) if prior is not None else None
        got, why, ride = _answer(route(net, state.hard, pre or None))
        alone.append((net, state.learn(net, got, why, ride) if got is not None else None, why))
    for net, found, why in alone:
        if found is None:
            deaf.add(net)             # none over ground it pays for either
            state.lift(net, why)
        else:
            state.land(net, found.got, found.how, found.ride, found.lacks)
    clash, todo = judged(False)
    for rnd in range(1, rounds):
        if not clash and not (todo and any(n in state.routes for n in order)):
            break
        state.rounds = rnd + 1
        state.pres = pres = NEG_PRES * NEG_GROW ** rnd
        changed = False
        for k, net in enumerate(todo):
            if progress is not None:
                progress(rnd, k, todo, net, "negotiate")
            soft = state.soft(net, pres, weight_of(net) if weight_of is not None else 1.0)
            pre = prior(net, state.routes) if prior is not None else None
            for t, c in (pre or {}).items():
                soft[t] = soft.get(t, 0.0) + c
            why, paying = None, net in state.known
            if net not in deaf:
                got, why, ride = _answer(route(net, state.hard, soft))
                if got is None:
                    # (the search ran to its limit: none at a higher price either; the
                    # routes known for the net stand in)
                    deaf.add(net)
                else:
                    paying = _paid(state, state.learn(net, got, why, ride), soft) \
                        > len(got) + 1e-9
            if any(n != net for n in state.routes):
                ground = state.ground(net, order)
                # (a net no search has found a route for is searched on the others' routes
                # only where it has something to ride: they are otherwise only in its way)
                if paying or (can_ride is not None and can_ride(net, ground)):
                    got, why2, ride = _answer(route(net, ground, pre or None))
                    if got is not None:
                        state.learn(net, got, why2, ride)
                    elif why is None:
                        why = why2
            best = state.best(net, soft)
            if best is None:
                changed = changed or net in state.routes
                state.lift(net, why if why is not None else state.failed.get(net, ""))
            elif state.routes.get(net) is not best.got:
                changed = True
                state.land(net, best.got, best.how, best.ride, best.lacks)
        clash, todo = judged(changed)
        if not changed and not clash:
            break
    settle(state, order, clash, route, progress, prior, stuck, ends_of)
    if state.rounds > 1:
        tighten(state, order, route, progress, ends_of=ends_of)
        if give_way(state, order, route, ends_of, progress):
            tighten(state, order, route, progress, ends_of=ends_of)
        if not ordered(state, order, route, progress, prior, stuck, ends_of) \
                and give_way(state, order, route, ends_of, progress):
            tighten(state, order, route, progress, ends_of=ends_of)
    elif can_ride is not None:
        tighten(state, order, route, progress, can_ride, ends_of)
    if can_ride is not None and swap(state, order, route, ends_of, progress):
        tighten(state, order, route, progress, ends_of=ends_of)
    for _pass in range(2):
        late = set(state.stale()) | state.unclean()
        again = [n for n in order if n in late]
        for k, net in enumerate(again):
            if progress is not None:
                progress(state.rounds, k, again, net, "negotiate: riders")
            state.lift(net)
            _place(state, net, order, route, None, ends_of)
        if not again:
            break
    return state


def _answer(got):
    """A search's answer as (carriers, how, ride): ``route`` may leave the ride out."""
    return (got[0], got[1], got[2] if len(got) > 2 else None)


def _paid(state, found, soft):
    """What the route ``found`` costs on the soft ground ``soft``: a carrier each, the price
    of every tile it stands on and of every tile its tunnels cover on their axis."""
    cost = float(len(found.got))
    if not soft:
        return cost
    on, _forbid, spans = found.holds(state.cat)
    for t in {(r[0], r[1]) for r in on}:
        cost += soft.get(t, 0.0)
    sp = getattr(soft, "spans", None)
    if sp is not None:
        for ax in (0, 1):
            if sp[ax]:
                for t in spans[ax]:
                    cost += sp[ax].get(t, 0.0)
    return cost


def _place(state, net, order, route, soft, ends_of=None):
    """``net`` (it has no route) placed on hard ground with every other route standing: the
    shortest of what a search there finds and the routes known for it that stand clear of the
    others (``UnitState.clear``). ``soft``: the pre-price over the hard ground, or None."""
    got, why, ride = _answer(route(net, state.ground(net, order), soft))
    best = state.learn(net, got, why, ride) if got is not None else None
    if ends_of is not None:
        best = state.best(net, None, ends_of, best)
    if best is None:
        state.lift(net, why if why is not None else "")
    else:
        state.land(net, best.got, best.how, best.ride, best.lacks)


def settle(state, order, clash, route, progress=None, prior=None, stuck=None, ends_of=None):
    """The nets still clashing after the last round (``clash``: with them the riders whose
    host moved): taken up, and placed again on hard ground, each seeing what stands (the
    routes that clash with nothing, and the ones placed again before it). The order (the
    finish, W12): the net the most others ride first (its riders need it where it is), then
    the nets that cannot move (``stuck``: a hand in the one gap between its two machines is
    not what gives way to a belt that has another way), then the rest in order. ``prior``
    (``negotiate``): the pre-price for the nets still to be placed again, over the hard
    ground. Each is placed as ``_lay`` places it. ``tighten`` then goes over every net: what the
    nets left standing gave up in the rounds for a net that has now gone elsewhere comes
    back there."""
    ridden = {n: len(state.riders_of(n)) for n in clash}
    again = [n for n in order if n in clash and n in state.routes]
    again.sort(key=lambda n: (-ridden.get(n, 0), not (stuck is not None and stuck(n))))
    for net in again:
        state.lift(net)
    for k, net in enumerate(again):
        if progress is not None:
            progress(state.rounds, k, again, net, "negotiate: settle")
        _place(state, net, order, route,
             (prior(net, state.routes) or None) if prior is not None else None, ends_of)
    state.settled = again


def ordered(state, order, route, progress=None, prior=None, stuck=None, ends_of=None):
    """The whole unit placed once more, in order on hard ground, and kept where that fails fewer
    nets, leaves fewer machines short or places fewer carriers than the negotiated routes (in
    that order); else the negotiated routes stand as they were. -> True where the pass in
    order was kept (``state.in_order``)."""
    nets = [n for n in order if n in state.routes or n in state.failed]
    state.in_order = False
    if len(nets) < 2:
        return False
    was = state.snapshot()
    settle(state, order, set(nets), route, progress, prior, stuck, ends_of)
    cost = (len(state.failed), sum(state.short.values()),
            sum(len(v) for v in state.routes.values()))
    if cost < (len(was[2]), sum(was[6].values()), sum(len(v) for v in was[0].values())):
        state.in_order = True
        state.tightened = []
        return True
    state.restore(was)
    return False


def tighten(state, order, route, progress=None, can_ride=None, ends_of=None):
    """Each routed net once more, in order, on hard ground with every other route standing:
    the shortest of what a search there finds and the routes known for it that stand clear of
    the others is kept where it leaves fewer machines short than the route the net has, or as
    many on fewer carriers. A net priced off a tile in an early round keeps its detour after
    the net it gave way to has moved on; this is where it comes back. No route of another net
    moves, so nothing clashes that did not before. On hard ground every belt that stands is a
    host, so this is also where a net takes a ride that places fewer carriers; a net another
    rides is not moved (its riders would hang). ``can_ride(net, ground)``: only the nets with
    something to ride are searched (a unit whose rounds settled at once: nothing else can get
    shorter). Up to ``TIGHTEN_PASSES`` passes, the last one in which no net got shorter."""
    todo = [n for n in order if n in state.routes]
    seen = {}             # net -> ``state.moves`` at its last search here: the ground it saw
    for _pass in range(TIGHTEN_PASSES):
        moved = False
        for k, net in enumerate(todo):
            if state.riders_of(net) or seen.get(net) == state.moves:
                continue      # ridden; or no route moved since its last search (same answer)
            ground = state.ground(net, order)
            if can_ride is not None and not can_ride(net, ground):
                continue
            if progress is not None:
                progress(state.rounds, k, todo, net, "negotiate: tighten")
            got, why, ride = _answer(route(net, ground, None))
            best = state.learn(net, got, why, ride) if got is not None else None
            seen[net] = state.moves
            if ends_of is not None:
                best = state.best(net, None, ends_of, best)
            if best is not None and best.got is not state.routes[net] and \
                    (best.lacks, len(best.got)) < (state.short.get(net, 0),
                                                   len(state.routes[net])):
                state.land(net, best.got, best.how, best.ride, best.lacks)
                seen[net] = state.moves
                moved = True
                if net not in state.tightened:
                    state.tightened.append(net)
        if not moved or len(todo) < 2:
            break


#: ``give_way``: passes at most, and the most nets one try takes up. Two (router-tune, 12-08,
#: was four): a try places its whole group again, and the tries of three and four nets were most
#: of the pass's seconds and rarely kept. Measured: fuzz 190 designs 333 -> 287 s (2 worse, 2
#: better, nets at zero 143 -> 137); corpus route-only 1,297 -> 1,211 s with every entry at the
#: same round and shortfall (three: 6% and 2%)
YIELD_PASSES, YIELD_GROUP = 3, 2


def give_way(state, order, route, ends_of, progress=None):
    """A net placed on more carriers than a route known for it (or with no route at all) takes
    that route, the nets in its way (``UnitState.blockers``) and the riders left hanging are
    taken up and placed again on hard ground in order (``_lay``), and the try is kept where the
    unit then costs less (``UnitState.cost``: nets with no route, machines short, carriers);
    else everything is put back. ``tighten`` moves one net with the others standing, so it
    cannot give a net back the tiles another took while it was priced off them; this moves
    the two (or up to ``YIELD_GROUP`` + 1) together. No search for the net itself: its route
    is one a search already found. -> True where a try was kept."""
    tried, any_kept = set(), False
    for _pass in range(YIELD_PASSES):
        kept = False
        for k, net in enumerate(order):
            if net not in state.routes and net not in state.failed:
                continue
            for found in list(state.known.get(net, ())):
                cur = state.routes.get(net)
                if cur is not None and (found.lacks, len(found.got)) >= (
                        state.short.get(net, 0), len(cur)):
                    break
                if found.got is cur or not state.sound(net, found):
                    continue
                group = state.blockers(net, found, ends_of)
                hang = set(state.riders_of(net))
                for b in group:
                    hang.update(state.riders_of(b))
                group = (group | hang) - {net}
                if not group or len(group) > YIELD_GROUP or (
                        found.ride and group & set(found.ride.hosts)):
                    continue
                key = (net, id(found), tuple(sorted((b, id(state.routes.get(b))) for b in group)))
                if key in tried:
                    continue
                tried.add(key)
                if progress is not None:
                    progress(state.rounds, k, order, net, "negotiate: give way")
                was, cost = state.snapshot(), state.cost()
                again = [b for b in order if b in group]
                for b in again:
                    state.lift(b)
                state.land(net, found.got, found.how, found.ride, found.lacks)
                for b in again:
                    _place(state, b, order, route, None, ends_of)
                if state.cost() < cost:
                    kept = any_kept = True
                    if net not in state.tightened:
                        state.tightened.append(net)
                    break
                state.restore(was)
        if not kept:
            break
    return any_kept


#: ``swap``: passes at most, and the most nets one try takes up
SWAP_PASSES, SWAP_GROUP = 3, 5


def swap(state, order, route, ends_of, progress=None):
    """Host and rider change places. A net another rides is taken up together with the nets
    that ride it (and the ones that ride those), and they are placed again on hard ground
    (``_lay``) with a rider first and the host after it, so the host is the one that finds a
    belt standing: once per rider (that rider, the host, the other riders in order) and once
    with every rider before the host. The try is kept where the unit then costs less
    (``UnitState.cost``: nets with no route, machines short, carriers); else everything is
    put back. Which of two nets hosts is otherwise whichever was placed first: ``tighten``
    does not move a net another rides and ``give_way`` lifts riders only with a net in the
    way of a known route, so no other move turns a ride round. -> True where a try was
    kept."""
    tried, any_kept = set(), False
    for _pass in range(SWAP_PASSES):
        kept = False
        for k, host in enumerate(order):
            if host not in state.routes:
                continue
            group, todo = [], [host]
            while todo:
                n = todo.pop()
                for r in state.riders_of(n):
                    if r != host and r not in group:
                        group.append(r)
                        todo.append(r)
            if not group or len(group) + 1 > SWAP_GROUP:
                continue
            riders = [n for n in order if n in group]
            tries = [[r, host] + [n for n in riders if n != r] for r in riders]
            if len(riders) > 1:
                tries.append(riders + [host])
            mark = (host, tuple((n, id(state.routes[n])) for n in [host] + riders))
            if mark in tried:
                continue
            tried.add(mark)
            for again in tries:
                if progress is not None:
                    progress(state.rounds, k, order, host, "negotiate: swap")
                was, cost = state.snapshot(), state.cost()
                for n in again:
                    state.lift(n)
                for n in again:
                    _place(state, n, order, route, None, ends_of)
                if state.cost() < cost and not state.stale():
                    kept = any_kept = True
                    for n in again:
                        if n not in state.tightened:
                            state.tightened.append(n)
                    break
                state.restore(was)
        if not kept:
            break
    return any_kept


def fits(cat, placed, others, ends=()):
    """True when the negotiated route ``placed`` still stands beside ``others`` (carriers placed
    after the negotiation that were no part of it): neither on a resource the other forbids
    (``placed``'s own end tiles excepted), no tunnels overlapping on one axis."""
    if not others:
        return True
    on, forbid, spans = holds(cat, placed)
    on2, forbid2, spans2 = holds(cat, others)
    ends = set(ends)
    for res in on:
        t = (res[0], res[1])
        if t not in ends and (res in forbid2 or t in forbid2):
            return False
    for res in on2:
        t = (res[0], res[1])
        if t not in ends and (res in forbid or t in forbid):
            return False
    return not any(set(spans[ax]) & set(spans2[ax]) for ax in (0, 1))

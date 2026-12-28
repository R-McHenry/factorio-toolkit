"""fkcore.lanesearch: the lane-state search (PLAN-4.0 N1; docs/DESIGN-LANE-ROUTER.md).

Lanes are the search's resource. A state is ``(x, y, h, ex, L, R)``: steiner's belt state and
what the belt's two lanes hold, as small ids: ``EMPTY`` (0), one of the job's nets (1..k) or
``FOREIGN`` (a standing carrier's passenger). The moves are steiner's step, turn, jump and split
(the table says they keep the lanes) plus the lane moves, every one of them with the effect
``fkcore.lanephys`` gives (no rule is stated here):

- **side-load** into a belt of the net's own tree or of a host: both lanes onto the near lane;
  onto an underground end only the lane on the open side goes through, the other is blocked;
- **stub**: a side-load into a new empty belt with an empty belt behind it (today's join, found
  by the search: a belt fed from one side with nothing behind would turn and keep both lanes);
- **ride** a host's carriers: the state follows the host's chain, its own items on the lane it
  entered, at ``ride`` a tile; a host is a standing carrier (another net's, or a tree placed before
  in the same job) with its lane labels; the ride may leave at the chain's end when only the net
  itself is aboard;
- **drop** from a driver machine: an inserter onto a new belt or onto a belt of the tree or a
  host, filling the lane ``drop_lane`` names, ``turn_drop_lane`` onto a turn;
- **drop under** (the finish, W6): a source's first hand drops onto an underground entrance
  that runs under the hand and the source and comes up where a hand on the far side drops, so
  the source's second hand joins by a drop onto the exit and no belt goes round the source
  (``LaneJob.under``: tried beside the plain job, the cheaper kept);
- **mine** (the finish, W6): a driver that puts its output down on a tile itself (a drill, a
  recycler; ``LaneJob.mines``) starts as a belt on that tile, any heading but into the machine,
  or joins where that tile lies on the tree or a host; no inserter, the lane ``mine_lane`` names;
- **carry** (the finish, W6; on by default since 5.2.1, at the inserter's price): an
  inserter picking from a belt of the tree and dropping onto a new belt two tiles on, a root of
  its own with the lane ``drop_lane`` names: a branch off a belt in a splitter's place; a long
  hand (``long_carry``) the same four tiles on, over what lies between;
- **hop** (5.2.1, ``HOP``): in the middle of a leg the belt ends and a long hand two tiles on
  carries the net over what lies between (a gap tile taken: another net's belt, a pipe) onto a
  new belt two tiles beyond, in an underground pair's place;
- **tap** into a consumer: an inserter picking from both lanes, so the net's item must be on one.

Goals are stated in lanes: a ``Fixed`` goal (a belt end) wants ``need`` per lane (an id, EMPTY,
or ANY); a pair's consumer wants A on L and B on R; a wide net itself on both; a port what its
declaration says; a ``Tap`` wants the item on some lane. No join by accident: a belt tile is
entered only by a move the table prices, every entry checks what it would feed downstream (the
other nets' met goals, a lane two items would share, a lane the move blocks), and the tile a
host's chain ends into is entered only from that chain.

The search runs per net of a job (``route``): a tree per net, consumers first, then the other
drivers attached to the stem (the belts upstream of every consumer); each tree becomes a host
for the nets after it, and the job is routed in every order, the cheapest kept. One leg (one A*
from the tree's starts to the nearest goal) runs in the Rust kernel when ``fkroute.lane_astar``
is there, step for step with ``_leg_py`` (FK_NATIVE=check raises on a difference); the Python leg
is the fallback. The lane graph (``fkcore.lanes.reach``) stays the judge of what was placed.
Stdlib only.
"""
from __future__ import annotations

import heapq
import itertools
import os
import time

from fk.facts import arms as armsmod
from fk.physics import lanephys as phys
from . import steiner
from .steiner import DX, DY, INF, _ent, _fdir, _tap_ent

__all__ = ["EMPTY", "FOREIGN", "ANY", "COSTS", "Fixed", "Way", "Tap", "Host", "Hosts",
           "LaneJob", "LaneTree", "Result", "Standing", "route", "build_hosts", "lanes_ok",
           "native_on", "KernelMismatch"]

EMPTY, FOREIGN, ANY = 0, 255, -1
#: in a goal's need while a net still has drivers to attach: the net itself, or nothing yet
PENDING = -2
#: steiner's prices, plus a tile ridden on a host and a driver's inserter (``hand``).
COSTS = dict(steiner.COSTS, ride=0.15, hand=steiner.COSTS["tap"])
_VIA = {v: i for i, v in enumerate(phys.VIAS)}
#: the path's move codes (the kernel's too): how a state was reached
STEP, JUMP, STUB, ENTER, RIDE, LEAVE, ATTACH = range(7)
#: 5.0.2: a side-load into an underground entrance (``LaneJob.ug_side``): the table's
#: ``ug_side`` row passes only the lane on its open side, so a belt holding another net's items
#: on one lane hands on only its own; the entrance then tunnels. Python legs only (the kernel
#: has no such move yet: a job that offers it runs its legs in Python)
UGSIDE = 7
#: 5.2.1 (inserter moves): a long hand's hop in the middle of a leg: the belt the leg has placed
#: ends, a long-handed inserter two tiles on picks from it and drops onto a new belt two tiles
#: beyond, reaching over what lies between (a belt of another net, a pole: a crossing in an
#: underground pair's place). Offered only over something (a gap tile blocked), as a tunnel
#: is, only onto the lane the table's ``drop_lane`` names, and only where the leg's goals take
#: no more than one long hand passes (``_hop_for``); the kernel's too (0.5.14)
HOP = 8
_LI = {"L": 0, "R": 1}


# -- goals, hosts, jobs ---------------------------------------------------------------------------
class Fixed:
    """A belt end: a belt arrives on ``tile`` and leaves it flowing ``edir`` (0-3) holding
    ``need`` = (L, R), each an id that must be there, EMPTY (nothing) or ANY. ``nets``: the
    nets it is a goal of, where ``need`` names none (a plain net's end: ANY on both lanes)."""

    def __init__(self, name, tile, edir, need, nets=None):
        self.name, self.tile, self.edir, self.need = name, tuple(tile), int(edir), tuple(need)
        self._nets = None if nets is None else frozenset(nets)

    @property
    def nets(self):
        if self._nets is not None:
            return self._nets
        return frozenset(n for n in self.need if n not in (EMPTY, ANY, FOREIGN))

    def h(self, x, y):
        return abs(x - self.tile[0]) + abs(y - self.tile[1])


class Way:
    """A waypoint (PLAN-4.0 N3): the net's stem passes ``tile`` holding ``need`` = (L, R) as a
    Fixed goal's, with any heading, and goes on from there (a meet point for a pair: the first
    net stubs onto one lane here, the second enters from the other side). Routed before the
    net's other goals, so everything downstream carries what it gathers."""

    def __init__(self, name, tile, need, nets=None, edir=None):
        self.name, self.tile, self.need = name, tuple(tile), tuple(need)
        self._nets = None if nets is None else frozenset(nets)
        self.edir = -1 if edir is None else int(edir)     # the heading it must run, or any

    @property
    def nets(self):
        if self._nets is not None:
            return self._nets
        return frozenset(n for n in self.need if n not in (EMPTY, ANY, FOREIGN))

    def h(self, x, y):
        return abs(x - self.tile[0]) + abs(y - self.tile[1])


def _one_long(options, rates, ask):
    """One long hand alone is one of ``options`` and carries ``ask`` items/s (None: not known,
    so no)."""
    return ask is not None and any(
        len(o.hands) == 1 and o.hands[0][1] == 1 and armsmod.REACH.get(o.hands[0][0], 1) == 2
        and ask <= rates.get(o.hands[0][0], 0.0) + 1e-9 for o in options)


def _long_set(options, rates, ask):
    """A set of long hands alone (one, or several side by side) is one of ``options`` and
    carries ``ask`` items/s (None: not known, so no)."""
    return ask is not None and any(
        o.hands and all(armsmod.REACH.get(n, 1) == 2 for n, _c in o.hands)
        and ask <= sum(rates.get(n, 0.0) * c for n, c in o.hands) + 1e-9 for o in options)


class _Counted(dict):
    """A dict that counts its changes (``n``): ``LaneTree.states`` keeps its walk while the
    tree's moves and roots are as they were."""
    __slots__ = ("n",)

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.n = 0

    def __setitem__(self, k, v):
        self.n += 1
        dict.__setitem__(self, k, v)

    def __delitem__(self, k):
        self.n += 1
        dict.__delitem__(self, k)

    def pop(self, *a):
        self.n += 1
        return dict.pop(self, *a)

    def popitem(self):
        self.n += 1
        return dict.popitem(self)

    def setdefault(self, k, v=None):
        self.n += 1
        return dict.setdefault(self, k, v)

    def update(self, *a, **kw):
        self.n += 1
        dict.update(self, *a, **kw)

    def clear(self):
        self.n += 1
        dict.clear(self)

    def __ior__(self, other):
        self.n += 1
        dict.update(self, other)
        return self

    def copy(self):
        return _Counted(self)


def _carried_by(goal, have):
    """What ``have`` {hand name: count} carries at a machine end, items/s: each hand at its
    options' rate, a hand of a type no option names (one that stood before the search: the
    options keep only the types no other beats) at its own type's (``own_rates``), never 0.
    5.0.26 (exp10 route.txt:153: "gets 0.00/s of 0.02/s by 1 inserter")."""
    own = goal.own_rates
    return sum(goal.rates.get(n, own.get(n, 0.0)) * c for n, c in have.items())


def _met_by_rate(goal, have):
    """Do the hands in ``have`` carry the end's flow where one of them is of a type no option
    names (a standing hand)? A search that places only option types never reads it."""
    flow = goal.flow
    if not have or not flow or not goal.own_rates or all(n in goal.rates for n in have):
        return False
    return _carried_by(goal, have) >= flow - 1e-9


class Tap:
    """A machine (tile rect) fed by inserters of the nets in ``nets``, each picking off a belt
    of the job that holds its item on some lane. ``reject``: ids whose items the machine would
    take but must not get (no lane of the tapped tile may hold one).

    How many hands, and which: ``options`` (5.0 step 2.3, ``fkcore.handopts.options``) the hand
    sets that carry the machine's flow, cheapest first; the end is met when any one of them is
    placed. The search places them a leg at a time (``pick``): a leg ends where its last tiles give
    at least one hand an option still lacks, priced at what that option costs over the
    cheapest, and the net's next legs go on from the tree until one option is whole (``_fill``). ``prices``
    {hand name: price}, ``rates`` {hand name: items/s} and ``flow`` are the options' inputs, for
    the price of a leg and the report of a set that stays short. A hand on a tile another net
    holds this negotiation round pays that tile's soft price (the finish, W10: a machine's ring
    tiles are ground like any other, settled by price; the reserve ``leave`` is gone).
    ``options`` None: ``k`` hands of any of ``inserters``, all on one leg, at no
    price (a pair's and a wide net's taps, as before); ``options`` []: no set meets the flow on
    the machine's perimeter, so every hand that fits is placed."""

    def __init__(self, name, rect, nets, k=1, inserters=("inserter", "long-handed-inserter"),
                 reject=(), need=None, options=None, prices=None, rates=None, flow=None):
        self.name, self.rect, self.nets, self.k = name, tuple(rect), frozenset(nets), int(k)
        self.inserters, self.reject = tuple(inserters), frozenset(reject)
        #: lanes the tapped tile must hold, as a Fixed goal's (a wide net's taps want it on
        #: both, a pin's the other lane empty, a pair's both nets); None: the item on some lane
        self.need = None if need is None else tuple(need)
        self.options = None if options is None else list(options)
        self.prices, self.rates, self.flow = dict(prices or {}), dict(rates or {}), flow
        if self.options is not None:
            names = [n for o in self.options for n, _c in o.hands] or list(self.inserters)
            # the short hands first: a tile that takes either gets the short one
            self.inserters = tuple(sorted(dict.fromkeys(names),
                                          key=lambda n: armsmod.REACH.get(n, 1)))
            self.k = max([o.count for o in self.options] or [1])
        self._rings = None
        self._far_now = None
        #: the finish, W11 (``Hosts``): {host tile: (hand name, hand key)} where a hand of
        #: another net already picks into this machine: the net's item aboard on that tile is
        #: served by it (the shared hand), and it counts as one of the machine's hands
        self.lent = {}
        #: the host tiles no hand of this machine may pick from: a lane there holds an item of
        #: another net that the machine would take and is no consumer of
        self.no_pick = frozenset()
        #: items/s the machine can take of the net above what the design's rate model asks of
        #: it (``route._over_asks``: its output drains faster than the model runs it; INF: a
        #: chest with no rate=). The net's ends that take least above their asks are tapped
        #: first along its belt (``_first_ends``, ``_ahead``)
        self.over = 0.0

    def h(self, x, y):
        """The ring distance: belt steps at least from (x, y) to a tile a hand of this machine
        picks from (a long hand reaches 3 tiles from the footprint), 0 inside that ring."""
        x0, y0, x1, y1 = self.rect
        dx = max(x0 - x, 0, x - (x1 - 1))
        dy = max(y0 - y, 0, y - (y1 - 1))
        return max(0, dx + dy - 3)

    def hands_at(self, tile, free, names=None):
        """[(inserter tile, name, direction, None)] the hands of ``names`` (this machine's
        inserters) that pick off a belt on ``tile`` straight into the machine: per side of the
        tile, each name in order, on a ``free`` tile one (a long hand: two) away whose far side
        lies in the machine. (The finish, W16: the tile-state tree's ``steiner.TapSink`` did
        this for the lane search until it went.)"""
        return [row for row in self._reach(tile, names) if free(row[0])]

    def _reach(self, tile, names=None):
        """``hands_at``'s rows before ``free`` is asked: where they stand is the machine's
        shape alone, so it is worked out once a tile (review, empirical[5]: a leg's goal test
        asked it again for every path it tried)."""
        geo = self.__dict__.setdefault("_geo", {})
        names = tuple(self.inserters if names is None else names)
        key = (tile, names, tuple(self.rect))
        out = geo.get(key)
        if out is None:
            x0, y0, x1, y1 = self.rect
            out = []
            for h in range(4):
                for name in names:
                    r = 2 if name == "long-handed-inserter" else 1
                    q = (tile[0] + DX[h] * r, tile[1] + DY[h] * r)
                    p = (q[0] + DX[h] * r, q[1] + DY[h] * r)
                    if x0 <= p[0] < x1 and y0 <= p[1] < y1:
                        out.append((q, name, _fdir((h + 2) % 4), None))
            geo[key] = out
        return out

    def price(self, name):
        return float(self.prices.get(name, 1.0))

    def have(self, tree):
        """{hand name: count} this machine's hands in ``tree``: its own, the hands of a
        machine-to-machine link too short for its flow (``LaneTree.partial``: the belt legs
        bring the rest, so the link's hands are part of the option), and the hands of other
        nets that pick where the tree rides (``lent``: the shared hand)."""
        out = {}
        for _q, name, _d, sink, _arm in tree.taps:
            if sink == self.name:
                out[name] = out.get(name, 0) + 1
        if tree.partial:
            for _q, name, _g, _arm, sk, tk in tree.links:
                if tk == self.name and (sk, tk) in tree.partial:
                    out[name] = out.get(name, 0) + 1
        if self.lent and tree.rides:
            on = tree.ride_tiles()
            for t, (name, _key) in self.lent.items():
                if t in on:
                    out[name] = out.get(name, 0) + 1
        return out

    def borrowed(self, tree):
        """[(host tile, hand key)] the hands of other nets that serve this machine where
        ``tree`` rides (``lent``)."""
        if not self.lent or not tree.rides:
            return []
        on = tree.ride_tiles()
        return sorted((t, key) for t, (_name, key) in self.lent.items() if t in on)

    #: {hand name: items/s} every hand type's own rate (``lanejob``): a standing hand of a
    #: type no option names (a plain inserter the options dropped as beaten) is credited at it
    own_rates = {}

    def carried(self, have):
        return _carried_by(self, have)

    def done(self, have):
        """Is one option whole in ``have``, or do its hands of a type no option names carry
        the flow already?"""
        if self.options is None:
            return sum(have.values()) >= self.k
        return any(all(have.get(n, 0) >= c for n, c in o.hands) for o in self.options) \
            or _met_by_rate(self, have)

    def far_types(self):
        """Has an option a long hand (a hand of the far row)?"""
        return self.options is not None and any(
            armsmod.REACH.get(t, 1) == 2 for t in self.inserters)

    def far_now(self):
        """Is one long hand alone an option, and does it carry what the machine asks (its
        flow)? Then the long hand is priced
        against the short one and the belts a short one would cost in one search, whatever
        ``LaneJob.far_last`` says: short hands first is for the machine a long hand would
        leave short, and for one whose ask is not known."""
        if self._far_now is None:
            self._far_now = self.options is not None and _one_long(
                self.options, self.rates, self.flow)
        return self._far_now

    def want(self, have, far=True):
        """What ``have`` still lacks, per option it can still become, cheapest first: [(lack
        {hand name: count}, how many in all, what the option still costs)]. ``far`` False: only
        the options that need no more long hand."""
        n = sum(have.values())
        if self.options is None:
            return [({t: self.k - n for t in self.inserters}, self.k - n, 0.0)] if n < self.k \
                else []
        if not self.options:
            # no option meets the flow: every hand that fits, the dearest per item/s last
            return [({t: 1}, 1, self.price(t)) for t in sorted(
                self.inserters, key=lambda t: self.price(t) / (self.rates.get(t) or 1.0))
                if far or armsmod.REACH.get(t, 1) == 1]
        spent = sum(self.price(t) * c for t, c in have.items())
        out, seen = [], set()
        for o in self.options:
            od = o.as_dict()
            if any(c > od.get(t, 0) for t, c in have.items()):
                continue
            if not far and any(armsmod.REACH.get(t, 1) == 2 and c > have.get(t, 0)
                               for t, c in o.hands):
                continue
            lack = {t: c - have.get(t, 0) for t, c in o.hands if c > have.get(t, 0)}
            key = tuple(sorted(lack.items()))
            if not lack or key in seen:
                continue
            seen.add(key)
            out.append((lack, sum(lack.values()), round(max(0.0, o.price - spent), 6)))
        out.sort(key=lambda row: row[2])
        return out

    def rings(self):
        """{1: the tiles of the near ring, 2: of the far ring} (straight swings)."""
        if self._rings is None:
            self._rings = {r: sorted({q for q, _g in _ring(self.rect, r)}) for r in (1, 2)}
            near = set(self._rings[1])
            self._rings[2] = [q for q in self._rings[2] if q not in near]
        return self._rings

    def pick(self, path, tree, have=None, taken=(), far=True):
        """The hands the last tiles of ``path`` (states, newest last) give this machine towards
        the cheapest option that gets any: -> (hands [(tile, name, direction, machine, arm)],
        is an option whole with them, the price: what that option costs over the cheapest one
        the machine can still get, plus the soft price of the tiles the hands stand on) or
        None. One hand a belt tile, newest first, no tile of ``taken``; of a belt tile's hand
        tiles the one on the cheapest ground (a tile no other net holds before one another
        holds, ``LaneTree.soft_at``). The machine's first hand stands wherever the leg ends,
        at the tile's price; one more hand of a machine that has one does not stand on a tile
        that costs as much as the hand itself (its own price): there another net wants the
        tile more than this machine wants one more hand, and the set is left short, with its
        line. ``far`` False: no long hand (the short hands first, ``LaneJob.far_last``)."""
        have = self.have(tree) if have is None else have
        on = {(s[0], s[1]) for s in path}
        soft = getattr(tree.grid, "soft", None) or None
        more = sum(have.values()) > 0
        first = None
        rows = self.want(have, far)
        # the price is what the option costs over the cheapest one this machine could still
        # get: nothing where the cheapest hand fits (the leg ends there, as at a belt end)
        base = min([rest for _l, _t, rest in rows] or [0.0])
        clear = {}                     # tile -> may a hand stand there (but for ``used``)

        def ok(q):
            got_ = clear.get(q)
            if got_ is None:
                got_ = clear[q] = tree.free(q) and q not in on and q not in taken
            return got_
        for lack, total, rest in rows:
            rest = round(rest - base, 6)
            names = tuple(t for t in self.inserters if lack.get(t, 0) > 0)
            left, got, used = dict(lack), [], set()
            any_type = self.options is None
            paid = 0.0
            for s in reversed(path[-(6 + 4 * (total - 1)):]):
                if (s[0], s[1]) in self.no_pick:
                    continue           # a host's tile whose other lane this machine would take
                rows_at = self.hands_at(
                    (s[0], s[1]), lambda q: q not in used and ok(q), names)
                if soft:
                    rows_at = sorted(rows_at, key=lambda row: soft.get(row[0], 0.0))
                for q, name, direction, arm in rows_at:
                    if left.get(name, 0) <= 0:
                        continue
                    if soft and (more or got) and soft.get(q, 0.0) >= self.price(name):
                        continue
                    got.append((q, name, direction, self.name, arm))
                    used.add(q)
                    if soft:
                        paid += soft.get(q, 0.0)
                    for t in (left if any_type else (name,)):
                        left[t] -= 1
                    break
                if len(got) >= total:
                    break
            if len(got) >= total:
                return got, True, round(rest + paid, 6)
            if got and first is None and self.options is not None:
                first = (got, False, round(rest + paid, 6))
        return first


class Put:
    """A driver machine's hands onto the net (5.0 step 2.3): ``options`` the hand sets that
    carry what it puts out (``fkcore.handopts.options``, onto a belt), cheapest first, with
    their ``prices``, ``rates`` and the ``flow``. The first drop joins the machine to the tree;
    more are placed, one a join, until an option is whole, and one that does not fit is a
    shortfall of the route, not a failure."""

    def __init__(self, options, prices=None, rates=None, flow=None):
        self.options = list(options)
        self.prices, self.rates, self.flow = dict(prices or {}), dict(rates or {}), flow

    def price(self, name):
        return float(self.prices.get(name, 1.0))

    own_rates = {}                  # as ``Tap.own_rates``

    def carried(self, have):
        return _carried_by(self, have)

    def done(self, have):
        return any(all(have.get(n, 0) >= c for n, c in o.hands) for o in self.options) \
            or _met_by_rate(self, have)

    def far_now(self):
        """Is a set of long hands alone an option that carries all the machine puts out (one
        long hand as ``Tap.far_now``, or several side by side: two carry 2.4/s)? Then its
        drop is offered every hand at once, each at its price: the long one at its own and at
        what its set costs over the cheapest option (``offers``), against the short one and
        the belts that one would need. A set is taken whole: where its other hands do not
        fit, the net is routed again with this machine's short hands first
        (``_route_tree``'s ``short``)."""
        return _long_set(self.options, self.rates, self.flow)

    def long_part(self, have):
        """Is ``have`` {hand: count} a set of long hands that is not yet a whole option: the
        start of a long set that did not fit whole?"""
        return bool(have) and not self.done(have) and \
            all(armsmod.REACH.get(n, 1) == 2 for n in have)

    def offers(self, have):
        """{hand name: price} the hands the next drop may be: each at its own price, plus what
        the cheapest option that still takes one more of it costs over the cheapest option
        still open."""
        spent = sum(self.price(t) * c for t, c in have.items())
        out = {}
        for o in self.options:
            od = o.as_dict()
            if any(c > od.get(t, 0) for t, c in have.items()):
                continue
            rest = round(max(0.0, o.price - spent), 6)
            for t, c in o.hands:
                if c > have.get(t, 0) and rest < out.get(t, INF):
                    out[t] = rest
        if not self.options:
            return {t: self.price(t) for t in self.rates}
        # a hand's own price, and what its option costs over the cheapest one still open
        base = min(out.values() or [0.0])
        return {t: round(self.price(t) + rest - base, 6) for t, rest in out.items()}

    def share(self, have):
        """The items/s one more drop is counted at on its lane: the flow over the hands of the
        cheapest option ``have`` can still become."""
        if not self.flow:
            return None
        for o in self.options:
            od = o.as_dict()
            if all(c <= od.get(t, 0) for t, c in have.items()):
                return self.flow / max(1, o.count)
        return self.flow / max(1, sum(have.values()) + 1)


class Host:
    """One tile of a standing carrier: ``kind`` belt | ug_in | ug_out | splitter, its heading
    (0-3), its lanes (L, R) as ids, ``next`` the tiles its items flow on to (its chain), ``feeds``
    [(heading 0-3, (L, R))] every carrier that feeds it, ``leave`` the free tile its chain ends
    into (or None).

    The finish, W11 (another net's carrier as a host, ``Hosts``): ``owner`` the nets its
    ``net=`` names, ``spare`` (L, R) items/s each lane still takes, ``ends``: the belt is a
    belt end of another net (what rides to it leaves with that net: a port, a template's
    feed), ``poison``: a hand picks here into a machine that takes this net's item and is no
    consumer of it. No entry lands this net's items on a tile with ``ends`` or ``poison``
    (``_down_ok``)."""

    def __init__(self, tile, heading, kind, lanes, next=(), feeds=(), leave=None):
        self.tile, self.heading, self.kind = tuple(tile), int(heading), kind
        self.lanes, self.next, self.feeds, self.leave = tuple(lanes), list(next), list(feeds), leave
        self.owner, self.spare, self.ends, self.poison = (), None, False, False

    def via_of(self, src, extra=()):
        """How a feed moving ``src`` (0-3) enters this carrier, with its feeds and ``extra``."""
        return _entry(self.kind, self.heading, src, [h for h, _ln in self.feeds] + list(extra))


class Hosts(list):
    """The finish, W11: the host rows ``route`` takes ([(tile, heading 0-3, kind, (L, R))]) for
    one net, with what the search must know of carriers that are other nets' (built by
    ``fkcore.unitroute.hosts_for`` from the lane trace of what stands in the unit):

    - ``ends``: the tiles that are another net's belt end (``Host.ends``);
    - ``poison``: the tiles a hand picks from into a machine that takes this net's item and is
      no consumer of it (``Host.poison``);
    - ``lent`` {machine key: {tile: (hand name, hand key)}}: the hands that pick into a
      consumer of this net (``Tap.lent``: the shared hand);
    - ``no_pick`` {machine key: tiles}: where a consumer of this net would take another net's
      item (``Tap.no_pick``);
    - ``owner`` {tile: nets}, ``spare`` {tile: (L, R) items/s};
    - ``alias`` {(goal tile, heading): tiles}: the belts of this net's own that stand behind a
      belt end of it (a template's feed belt, upstream of its first hand): the net's items
      aboard there meet that end (``_alias_of``)."""

    def __init__(self, rows=(), ends=(), poison=(), lent=None, no_pick=None, owner=None,
                 spare=None, alias=None):
        super().__init__(rows)
        self.ends, self.poison = frozenset(ends), frozenset(poison)
        self.lent = {k: dict(v) for k, v in (lent or {}).items()}
        self.no_pick = {k: frozenset(v) for k, v in (no_pick or {}).items()}
        self.owner, self.spare = dict(owner or {}), dict(spare or {})
        self.alias = {k: frozenset(v) for k, v in (alias or {}).items()}


class Standing:
    """5.0 step 3 (PLAN-ROUTER, "what stands is a host"): what stands of one net of a job, given
    to the search as that net's own tree (``_seed``). ``belts`` [(tile, heading 0-3, kind)] with
    kind belt | ug_in | ug_out | splitter (a splitter: one row per half); ``hands`` [(tile, name,
    direction (16-way), arm (pick, drop) or None, pickup tile, drop tile)] its inserters. The
    job's ends that stand in it are met (a belt end, a tapped machine, a linked pair) or attached
    (a driver belt end, a machine that drops onto it); the search places only what the other ends
    need, off the tree and into it, by the moves it places any net with.

    The finish, W9. ``lanes`` {tile: (L, R)}: what a belt of it holds that no driver of this
    tree puts there, as ids (``FOREIGN``: the other net of a lane pair, whose own belts and
    hands are no part of this tree): the tree's lanes hold it there whatever feeds the tile, so
    a new driver never joins that lane and a new consumer of both nets branches off where both
    are aboard. ``must_keep``: a seed (``fk seed``): the player's carriers, none of them taken
    up (a tail of it stays), and a splitter of it that nothing feeds yet is fed by one belt
    behind a half, for the drivers to come in by."""

    def __init__(self, belts=(), hands=(), lanes=None, must_keep=False, partial=False,
                 feeds=None):
        self.belts = [(tuple(t), int(h), kind) for t, h, kind in belts]
        self.hands = [tuple(r) for r in hands]
        self.lanes = {tuple(t): tuple(ln) for t, ln in (lanes or {}).items()}
        self.must_keep = bool(must_keep)
        #: one net of a lane pair: a hand of the pair that joins no end of this net stands as
        #: it is (its tile taken), where a plain net's tree would be no tree to go on from
        self.partial = bool(partial)
        #: {tile: [heading 0-3]} the belts outside the tree that run into a belt of it (the
        #: other net of a lane pair coming onto the belt they share): how the tree's own feeds
        #: enter that belt hangs on them (a side-load, where alone it would be a turn)
        self.feeds = {tuple(t): [int(h) for h in hs] for t, hs in (feeds or {}).items()}
        #: {(goal tile, heading 0-3): tiles} the belts of the net's own that stand on the
        #: ground behind a belt end of it (a row's feed belt, no part of the tree): a leaf of
        #: the tree that points onto one meets that end (``_seed``; ``route._end_runs``)
        self.behind = {}
        #: the tiles of ``belts`` that are no carriers of the net (such a feed belt the route
        #: runs along and leaves again, stood in the tree so the tree is whole): the search
        #: places nothing in their place (``LaneTree.lent``)
        self.lent = frozenset()

    def used(self):
        """The tiles its inserters pick from and drop onto; every belt tile of a seed."""
        out = {tuple(t) for r in self.hands for t in r[4:6]}
        if self.must_keep:
            out |= {t for t, _h, _k in self.belts}
        return out


class LaneJob:
    """What one job routes: ``nets`` the net names (ids 1..k by position), ``starts`` {id:
    [(tile, heading, (L, R))]} the driver belt ends with what they carry, ``sources`` {id:
    [(key, rect)]} the driver machines (drops), ``goals`` [Fixed | Tap]."""

    #: the search's deltas (``lanejob.Delta``; set by the builder, kept by
    #: ``with_goals``). ``spread`` (rung 2, a lane at capacity with the net's own items): a
    #: plain net's drops are kept off the lane that has no room for one more, counted over
    #: every driver of the net and not only over one machine's own hands (``_full_lanes``).
    #: ``branch`` (rung 3): None the search's own rule (a splitter's branch is placed where it
    #: carries its hands' share, ``_thin``); True: a thin branch is placed too and the unit
    #: judge says whether it helped; False: no leg starts at a splitter (the consumers in a
    #: row on one belt, nothing halved)
    #: ``legs`` (rung 1, the finish's target 2): a machine-to-machine link with fewer hands
    #: than its flow asks also gets belt legs for the rest, from another side of the driver
    #: to another side of the consumer (``_direct_links``). Off in a first search: the legs
    #: stand where the unit's other nets have their belts and hands, and what they cost
    #: those is the unit judge's to weigh. (12-08: only the router's climb set ``spread``,
    #: ``branch`` True and ``legs``; they stay at their defaults, a balance net's branch False.)
    #: ``thru`` (the finish's target 2): items/s the net's one belt end brings in from outside
    #: the unit (a stack cell's through belt), on lanes the unit cannot know, where that and
    #: what its machines put on are more than one lane carries and each alone is not: None
    #: otherwise. The machines then come first and the belt end joins their tree last, kept
    #: off the lane their drops are on (a side-load squeezes it onto the other), and counted
    #: whole on every lane it lands on. Set by the builder (``lanejob.thru_of``), which takes
    #: the tree only where the two ended on a lane each (``thru_apart``) and else places the
    #: net as any plain net (``mixed``: the through flow of that job, for the report)
    spread = False
    branch = None
    legs = False
    thru = None
    mixed = None
    #: 5.0.2: the leg may side-load into an underground entrance (``UGSIDE``): set for a net that
    #: starts on a paired belt holding another net's items on one lane
    ug_side = False
    #: exp10: the ids whose net is `any` (``elaborate.Net.any``): a driver of one joins the
    #: tree wherever its items reach some consumer (``LaneTree.stem``)
    any_ids = frozenset()
    #: {(driver key, consumer key): hand names} the kinds a machine-to-machine link's hands may
    #: be, in the order they are tried (``route._link_hands``: the net's allowed kinds, the one
    #: that carries the link's flow first); a pair not listed takes ``hands``
    link_hands = {}
    #: {belt end tile: items/s} what each belt end asks, where the design works it out
    #: (``NetJob.goal_flow``): a leg starts where the lanes above it carry the ends below
    #: (``_lane_room``)
    end_flow = {}
    #: the net pays ``LATE`` for every tile it runs on one lane, so it is put onto one lane near
    #: the end that asks it (``_route_net``: a tree that went onto one lane too early)
    late = False

    def __init__(self, nets, starts=None, sources=None, goals=(), hands=None, hands_of=None,
                 rates=None, cap=None, no_stub=False, straight=False, rounds=0, arms=None,
                 link_k=None, shared=(), direct=False, standing=None, puts=None,
                 far_last=True, mines=None, flow=None, under=()):
        self.nets = list(nets)
        #: the finish, W6: the source machines whose first hand drops onto a tunnel under the
        #: machine where one fits (``_under_starts``): its second hand then drops onto the
        #: tunnel's exit. The builder offers the job with and without (``lanejob``)
        self.under = frozenset(under)
        #: the finish, W6: what flows through the net as the design asks, items/s, or None; a
        #: carry hop (one hand) is offered only where what it must pass fits its rate, and a
        #: belt end counts as taking this much (none known: no hop upstream of a belt end)
        self.flow = flow
        #: the finish, W6: {source key: (drop tile, heading 0-3 from the machine to it, a hand
        #: may empty it instead)} the driver machines that put their output down on a tile
        #: themselves (a drill; a recycler, which an inserter empties where no belt can lie on
        #: its tile): a belt of the net on that tile takes it, on the lane ``mine_lane`` names
        self.mines = {k: (tuple(v[0]), int(v[1]), bool(v[2]) if len(v) > 2 else False)
                      for k, v in (mines or {}).items()}
        #: 5.0 step 3: {id: Standing} what stands of a net: its tree is seeded with it and only
        #: the ends that do not stand in it are searched (a recompile that grows the net)
        self.standing = dict(standing or {})
        #: 5.0 step 2.3: a leg is searched with the short hands first, and with the long ones
        #: too only where no short one routes (the rule: fast ones; a hand of the far row
        #: where the near row does not carry the flow or does not fit); False: every hand an
        #: option names in one search, each at its price. The finish, target 3: short first
        #: holds for the machine one long hand would leave short; a machine one long hand
        #: serves (``Tap.far_now``, ``Put.far_now``) has it priced against the short one and
        #: the belts in one search either way (short first at any belt price placed a belt
        #: round a machine row where a long hand over the belt already there did it)
        self.far_last = bool(far_last)
        #: 5.0 step 2.3: {source key: Put} a driver machine's hand options: it gets drops until
        #: one is whole, and with ``cap`` (one lane's items/s) its second and later drops go
        #: onto the lane its own earlier ones left room on (``_full_lanes``)
        self.puts = dict(puts or {})
        #: 5.0 step 2: machine-to-machine links (``_direct_links``): on for a plain net; ``arms``
        #: the force's inserter vectors (``fkcore.arms``) or None, ``link_k`` {(driver key,
        #: consumer key): inserters} a link's count, ``shared`` the (driver, consumer) pairs
        #: another net's hand already joins (it carries this net too: places nothing)
        self.direct = bool(direct)
        self.arms = arms
        self.link_k = dict(link_k or {})
        self.shared = frozenset(shared)
        #: 5.0 step 1c: reroute rounds after a net's consumer legs (``_reroute``, steiner's
        #: rip-up and re-route): each goal's own branch searched again against the rest of the
        #: tree, kept where the tree's cost falls; at most this many rounds (0: none)
        self.rounds = int(rounds)
        #: 5.0 (PLAN-ROUTER D4): the net is straight, a property the search honours: no state
        #: turns, no stub, no splitter, a belt end met only heading the way it leaves, and a
        #: machine driver hands onto the belt (no belt of its own); the judge still checks it
        self.straight = bool(straight)
        #: 5.0: no stub anywhere in the job: a plain net's goals take it on either lane, so a
        #: stub (an empty belt placed to squeeze the net onto one lane) buys nothing but a
        #: placement (the search took it as a cheap double turn: two belts against two turns)
        self.no_stub = bool(no_stub)
        self.starts = {i: list(v) for i, v in (starts or {}).items()}
        self.sources = {i: list(v) for i, v in (sources or {}).items()}
        self.goals = list(goals)
        #: {source key: hands} a driver whose flow any of them carries: offered all at once
        self.hands_of = dict(hands_of or {})
        #: {source key | belt end tile: items/s} what each driver puts on, and what one lane
        #: carries: a driver attaches onto a lane with room where one lane is full already (a
        #: wide net's drivers spread over both lanes; 2.0.54's two groups by rate)
        self.rates = dict(rates or {})
        self.cap = cap

        #: the inserters a driver machine's drop may use, best first (a source listed k times
        #: gets k drops: ``route._link_k``'s sizing); the short hands are tried alone first, a
        #: long hand only where no short one routes (``route._passes``' rungs: a long hand
        #: moves less than the sizing assumed)
        self.hands = tuple(hands) if hands else ("inserter", "long-handed-inserter")

    def with_goals(self, goals):
        new = LaneJob(self.nets, self.starts, self.sources, goals, self.hands, self.hands_of,
                      self.rates, self.cap, self.no_stub, self.straight, self.rounds, self.arms,
                      self.link_k, self.shared, self.direct, self.standing, self.puts,
                      self.far_last, self.mines, self.flow, self.under)
        new.spread, new.branch, new.legs = self.spread, self.branch, self.legs
        new.thru, new.mixed = self.thru, self.mixed
        new.ug_side = self.ug_side
        new.any_ids = self.any_ids
        new.link_hands = self.link_hands
        new.end_flow, new.late = self.end_flow, self.late
        return new

    def rungs(self, key=None):
        """[hands] to try in turn for a driver: the short ones, then all of them; a source in
        ``hands_of`` gets its own list at once."""
        if key is not None and key in self.hands_of:
            return [tuple(self.hands_of[key])]
        short = tuple(n for n in self.hands if n != "long-handed-inserter")
        return [short, self.hands] if short and short != self.hands else [self.hands]

    def ids(self):
        return list(range(1, len(self.nets) + 1))

    def goals_of(self, me):
        return [i for i, g in enumerate(self.goals) if me in g.nets]


def lanes_ok(need, L, R, me):
    """Does a belt holding (L, R) meet ``need`` for net ``me``: an id must be there (another
    job net may still be missing: its lane EMPTY until it is routed), EMPTY must be empty, ANY
    is any, PENDING the net itself or EMPTY (a driver still to attach fills it)."""
    for n, have in ((need[0], L), (need[1], R)):
        if n == ANY:
            continue
        if n == EMPTY:
            if have != EMPTY:
                return False
        elif n == me:
            if have != me:
                return False
        elif n == PENDING:
            if have not in (EMPTY, me):
                return False
        elif have not in (EMPTY, n):
            return False
    return True


def _pending(need, me):
    """``need`` with the net's own lanes PENDING (more of its drivers are still to come)."""
    return tuple(PENDING if n == me else n for n in need)


def _entry(kind, hn, src, feed_headings):
    """lanephys.entry on the router's headings (0-3): how a feed moving ``src`` enters a
    carrier of ``kind`` heading ``hn`` fed from ``feed_headings`` (``src`` among them)."""
    return phys.entry(kind, hn * 4, src * 4, [(h * 4,) for h in feed_headings])


def _step(t, h, k=1):
    return (t[0] + DX[h] * k, t[1] + DY[h] * k)


def _towards(a, b):
    """The heading from tile ``a`` to tile ``b`` (any distance along one axis)."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    if dx == 0 and dy == 0:
        return a[2] if len(a) > 2 else 0
    if abs(dx) >= abs(dy):
        return E_ if dx > 0 else W_
    return S_ if dy > 0 else N_


N_, E_, S_, W_ = 0, 1, 2, 3


def _lane_sets(lanes):
    return {"L": frozenset() if lanes[0] == EMPTY else frozenset((lanes[0],)),
            "R": frozenset() if lanes[1] == EMPTY else frozenset((lanes[1],))}


_FED, _TUNNEL = {}, {}


def _fed_ids(kind, d, feeds):
    """``lanephys.fed(kind, d, feeds)`` for feeds [(heading * 4, (L, R) ids)]: one answer a
    carrier, heading and set of feeds (``propagate`` asks the same few again and again; the
    review of 5.0, empirical[5]). -> ({lane: frozenset}, lost): the caller's to read, not to
    change."""
    key = (kind, d, feeds)
    try:
        got = _FED.get(key)
    except TypeError:                       # (lanes not held as a tuple: asked, not kept)
        return phys.fed(kind, d, [(h, _lane_sets(ln)) for h, ln in feeds])
    if got is None:
        if len(_FED) > 200000:
            _FED.clear()
        got = _FED[key] = phys.fed(kind, d, [(h, _lane_sets(ln)) for h, ln in feeds])
    return got


def _tunnel_ids(held):
    """``lanephys.carry("tunnel", ...)`` of a feed holding ``held`` (L, R), kept as ``_fed_ids``
    keeps its answers."""
    try:
        got = _TUNNEL.get(held)
    except TypeError:
        return phys.carry("tunnel", _lane_sets(held))
    if got is None:
        got = _TUNNEL[held] = phys.carry("tunnel", _lane_sets(held))
    return got


def _merge(moves, via, src, dst, ug, lanes, content, me):
    """(L, R) after a feed holding ``lanes`` enters a carrier holding ``content`` by move
    ``via`` (the table's codes; ``moves`` {(via, src, dst, ug): (edges, blocked)}): the edges
    move the feed's lanes; None where a lane would hold two ids, ``me`` lands nowhere, or the
    move blocks a lane that carries something (an underground's closed side: those items stop,
    which the judge calls a dropped lane)."""
    edges, blocked = moves[(via, src, dst, ug)]
    if blocked >= 0 and lanes[blocked] != EMPTY:
        return None
    out = list(content)
    mine = False
    for a, b in edges:
        v = lanes[a]
        if v == EMPTY:
            continue
        if out[b] not in (EMPTY, v):
            return None
        out[b] = v
        if v == me:
            mine = True
    return tuple(out) if mine else None


_MOVES = {}


def _moves_of(table=None):
    """{(via code, src 0-3, dst 0-3, ug 0 in / 1 out): (((src lane, dst lane), ...), blocked
    lane or -1)} from ``lanephys.table()`` (the kernel's rows: names, 16-way directions, lanes
    by letter); the module's own table cached."""
    if table is None:
        if not _MOVES:
            _MOVES.update(_moves_of(phys.table()))
        return _MOVES
    vias = list(table["vias"])
    out = {}
    for via, s, d, ug, edges, blocked in table["moves"]:
        out[(vias.index(via), s // 4, d // 4, 0 if ug == "in" else 1)] = (
            tuple((_LI[a], _LI[b]) for a, b, _r in edges), -1 if blocked is None else _LI[blocked])
    return out


def _children(mv):
    """The child states of a move: a split's two, a two-way ride's two, else the one."""
    if mv[0] == "split":       # 5.0 step 3: a standing splitter may have one output (None)
        return tuple(c for c in mv[2:] if c is not None)
    if mv[0] == "ride2":
        return mv[1:]
    return (mv[1],)


def _from_ends(succ, carried, start, done):
    """(state, the states it hands on to by its move and by carry hands) for ``start`` and
    all below it that ``done`` does not hold, each after those it hands on to, so a caller sums a tree up from
    its ends. No call per tile: a belt may be thousands long. States that form a loop come once each, the loop
    cut where the walk closes it."""
    def down(s):
        mv = succ.get(s)
        return [c for c in (_children(mv) if mv is not None else ()) if c is not None] \
            + list(carried.get(s, ()))
    if start in done:
        return
    seen, rows = {start}, down(start)
    open_ = [(start, rows, iter(rows))]
    while open_:
        s, rows, left = open_[-1]
        for c in left:
            if c not in seen and c not in done:
                seen.add(c)
                more = down(c)
                open_.append((c, more, iter(more)))
                break
        else:
            open_.pop()
            yield s, rows


def _ids(sets):
    """{lane: set of ids} -> (L, R) ids, or None where a lane holds two."""
    out = []
    for ln in phys.LANES:
        s = sets.get(ln, frozenset())
        if len(s) > 1:
            return None
        out.append(next(iter(s)) if s else EMPTY)
    return tuple(out)


# -- the inserter move (5.0 step 2) -----------------------------------------------------------------
def _inside(t, rect):
    return rect[0] <= t[0] < rect[2] and rect[1] <= t[1] < rect[3]


def hand_moves(src, dst, free, hands=("inserter", "long-handed-inserter"), arms=None):
    """The inserters that may stand between hold ``src`` (a tile rect it picks from: a machine,
    a chest, a belt tile as a 1x1 rect) and hold ``dst`` (the rect it drops into), best first:
    (tile, name, facing 0-3 towards its pickup, arm). ``free(tile)``: the tile may take one.
    The short hands swinging straight, then a short hand with the force's vectors (``arms``,
    ``fkcore.arms``: round a corner, further out; arm = (pick, drop) offsets), then the long
    ones. One move for every inserter link (DESIGN-LANE-ROUTER section 7): a generator, so a
    caller takes as many as its link needs."""
    short = [n for n in hands if armsmod.REACH.get(n, 1) == 1]
    long_ = [n for n in hands if n not in short]
    cells = [(x, y) for x in range(src[0], src[2]) for y in range(src[1], src[3])]

    def straight(names):
        for name in names:
            r = armsmod.REACH.get(name, 1)
            for x, y in cells:
                for g in range(4):
                    q = (x - DX[g] * r, y - DY[g] * r)
                    drop = (q[0] - DX[g] * r, q[1] - DY[g] * r)
                    if _inside(drop, dst) and not _inside(q, src) and not _inside(q, dst) \
                            and free(q):
                        yield q, name, g, None
    yield from straight(short)
    if arms is not None and short:
        for pick, drop in armsmod.pairs(arms, straight=False):
            for x, y in cells:
                q = (x - pick[0], y - pick[1])
                d = (q[0] + drop[0], q[1] + drop[1])
                if _inside(d, dst) and not _inside(q, src) and not _inside(q, dst) and free(q):
                    yield q, short[0], armsmod.heading(pick) // 4, (pick, drop)
    yield from straight(long_)


def hand_link(src, dst, free, k=1, hands=("inserter", "long-handed-inserter"), arms=None,
              soft=None):
    """Up to ``k`` inserters from hold ``src`` into hold ``dst`` (``hand_moves``), each on a tile
    of its own: [] where none fits, fewer than k where only those fit. ``soft`` {tile: price}
    (a negotiation round's ground): the tiles no other net holds first, in ``hand_moves``'
    order, then the others, the cheapest first (the finish, W10: a link's hand may stand on a
    tile another net holds; the clash is the negotiation's to settle)."""
    got, tiles = [], set()
    moves = hand_moves(src, dst, lambda q: q not in tiles and free(q), hands, arms)
    if soft:
        moves = sorted(moves, key=lambda mv: soft.get(mv[0], 0.0))
    for mv in moves:
        if mv[0] in tiles:
            continue
        got.append(mv)
        tiles.add(mv[0])
        if len(got) >= max(1, k):
            break
    return got


def hand_plan(mv, link=None):
    """A link's inserter (``hand_moves``' tuple) as a plan entity, facing its pickup."""
    q, name, g, arm = mv
    e = {"name": name, "cell": (q[0], q[1]), "direction": g * 4, "role": "ins"}
    if link is not None:
        e["link"] = link
    if arm:
        e["direction"] = armsmod.heading(arm[0])
        e.update(armsmod.canon(name, e["direction"], arm[0], arm[1]))
    return e


def _direct_links(grid, job, me, drivers, blocked=(), have=(), extend=False):
    """The machine-to-machine links of net ``me`` (5.0 step 2: the inserter move from a driver
    hold straight into a consumer hold, zero belts). A link costs only its hands, and every belt
    leg costs a hand, a belt and a tap more, so it is the cheapest leg wherever it fits: every
    pair of a driver machine and a consumer machine gets one when its hands fit (``link_k`` of
    them), or rides a hand another net placed (``job.shared``). The belt tree then serves the
    rest: the drivers some consumer is still apart from, the consumers some driver is still
    apart from (a belt driver and a belt end are never linked). A link between two ends the
    tree joins anyway is not placed. -> (links [(tile, name, facing, arm, driver key, consumer
    key)], ridden [(driver key, consumer key)], linked goal indexes, the drivers left for the
    tree) or None where no link is placed or ridden. ``have``: the (driver key, consumer key)
    pairs a hand of the net's own standing route joins (5.0 step 3): they count as joined and
    place nothing, like a ridden pair.

    A link too short for its flow (the finish, target 2): where fewer hands fit between the two
    machines than the pair asks (``link_k``) and they leave the consumer short of every hand
    option, the link is placed as it fits **and** both machines stay on the tree: a belt leg
    from another side of the driver to another side of the consumer brings the rest, sized by
    the consumer's and the driver's own options with the link's hands counted in
    (``LaneTree.partial``, ``Tap.have``, ``_puts_of``). Such pairs are the fifth value,
    {(driver key, consumer key)}; ``extend`` False: none (the link alone, as it fits)."""
    goals = job.goals
    srcs, seen = [], set()
    # a machine no inserter takes from (a drill: ``LaneJob.mines``) links to nothing
    mined = {k for k, mn in job.mines.items() if not mn[2]}
    for d in drivers:
        if d[0] == "source" and d[1] not in seen and d[1] not in mined:
            seen.add(d[1])
            srcs.append(d)
    taps = [i for i in job.goals_of(me) if isinstance(goals[i], Tap)]
    if not job.direct or not srcs or not taps:
        return None
    ends = {t for rows in job.starts.values() for t, _h, _ln in rows} | \
        {g.tile for g in goals if isinstance(g, Fixed)} | set(blocked)
    held, hands, ridden = set(), {}, []
    names = job.hands if job.hands else ("inserter", "long-handed-inserter")
    for i in taps:
        g = goals[i]
        for _s, sk, srect in srcs:
            if (sk, g.name) in job.shared or (sk, g.name) in have:
                ridden.append((sk, i))
                continue
            got = hand_link(srect, g.rect, lambda q: not grid.blocked(q) and q not in held
                            and q not in ends, job.link_k.get((sk, g.name), 1),
                            job.link_hands.get((sk, g.name)) or names, job.arms,
                            soft=getattr(grid, "soft", None))
            if got:
                hands[(sk, i)] = got
                held |= {mv[0] for mv in got}
    if not hands and not ridden:
        return None
    short = set()
    if extend and not job.rates:
        for i in taps:
            g = goals[i]
            if g.options is None or not g.flow or any(p[1] == i for p in ridden):
                continue
            mine = {}
            for (sk, j), got in hands.items():
                if j == i:
                    for mv in got:
                        mine[mv[1]] = mine.get(mv[1], 0) + 1
            if g.done(mine):
                continue
            short |= {(sk, j) for (sk, j), got in hands.items() if j == i and sk in job.puts
                      and len(got) < job.link_k.get((sk, g.name), 1)}
    joined = (set(hands) | {p for p in ridden}) - short
    keys = [s[1] for s in srcs]
    # a belt driver, or a machine no inserter may take from (a drill dropping onto a belt): it
    # reaches every consumer by the belt, so every consumer stays on the tree
    belt_drivers = any(d[0] != "source" or d[1] in mined for d in drivers)
    belt_ends = any(isinstance(goals[j], Fixed) for j in job.goals_of(me))
    rest_t = {i for i in taps if belt_drivers or any((sk, i) not in joined for sk in keys)}
    rest_s = {sk for sk in keys if belt_ends or any((sk, i) not in joined for i in taps)}

    def keep(p):
        return p in short or not (p[0] in rest_s and p[1] in rest_t)
    links = [mv + (sk, goals[i].name) for (sk, i), got in hands.items() if keep((sk, i))
             for mv in got]
    ridden = [(sk, goals[i].name) for sk, i in ridden if keep((sk, i))]
    if not links and not ridden:
        return None
    left = [d for d in drivers if d[0] != "source" or d[1] in rest_s or d[1] in mined]
    return links, ridden, set(taps) - rest_t, left, {(sk, goals[i].name) for sk, i in short}


# -- the tree -------------------------------------------------------------------------------------
class LaneTree:
    """One net's carriers: own states (steiner's 4-tuples: x, y, the heading it arrived with,
    exited an underground) with their outgoing move, ``roots`` (a driver belt end, a drop, a
    stub) with what they put on, ``rides`` (states on a host's tiles, placed by nobody), ``taps``
    and ``drops`` (inserters), and ``lanes`` {state: (L, R)} what each belt holds, from
    ``propagate`` (own states, by the table) or the search (rides). A belt's real heading is its
    ``out_heading``: where its move goes (a step may turn it; a Fixed end turns into its
    consumer)."""
    any_reach = False      # the tree's net is `any` (``stem``)
    #: {state: heading} the seed's belts (``Standing.must_keep``): a leg from one of them runs on
    #: the way the player placed it (no turn, no tunnel down), so the seed stands as placed
    kept = {}


    #: the review of 5.0, empirical[6]: whether ``_first_ends`` narrowed a leg of the tree
    #: (``_route_tree``; ``_route_net`` searches a tree that did not route again without)
    ordered = False

    def __init__(self, grid, me, costs=None, table=None):
        self.grid, self.me, self.costs = grid, me, dict(COSTS, **(costs or {}))
        self.moves = _moves_of(table)
        self.succ = _Counted()  # state -> ("step"|"jump"|"side"|"enter"|"ride", child) | ("split", side, c1, c2)
        self.roots = _Counted()  # state -> ((L, R) initial, ("start", h) | ("drop", q) | ("stub",))
        self._states = None
        self.rides = set()    # states on host tiles
        #: the tiles of the tree whose belts are not the net's to change (``Standing.lent``:
        #: a row's own feed belt the route runs along): no splitter is cut in there and no
        #: driver turns one into a curve
        self.lent = frozenset()
        self.ride_edges = {}  # ride state -> (via, src, dst, ug, the host's (L, R)) it is entered by
        #: (own state, ride state) -> the same, for each ``enter`` move: a ride state fed twice
        #: (along its host, and from the side by the tree's own belt) has one ``ride_edges`` entry,
        #: and the side-load's own move is what blocks a lane (an underground's closed side)
        self.enter_edges = {}
        self.lanes = {}       # state -> (L, R)
        self.sink_at = {}     # state -> goal index
        # 5.0: goal index -> state, a tap met on a state that already meets another goal (two
        # machines tapping one belt tile; a chest tapped from a belt end's own tile)
        self.also = {}
        self.joined = {}      # 5.0 step 1c: driver index -> what its join placed (_joined_part)
        self.leads = ()       # target 3: the drivers that may lead in place of the first (_leads)
        self.apart = ()       # the drivers that could not reach the tree (_route_net: they lead)
        self.terminal = {}    # state -> the goal there ends the belt (a Fixed end)
        self.edir_at = {}     # state -> the heading a Fixed end leaves with
        self.taps = []        # (q, name, direction, goal name, arm)
        self.drops = []       # (q, name, facing 0-3, source key, tile)
        # the finish, W6: (source key, tile, the heading 0-3 from the machine to the tile): the
        # machines that drop onto a belt of the tree themselves (a drill), no inserter
        self.mines = []
        # 5.0 step 2: machine-to-machine links (``_direct_links``): (q, name, facing 0-3, arm,
        # driver key, consumer key); the pairs another net's hand carries; the goals they serve
        self.links = []
        self.ridden = []
        self.linked = set()
        # the finish, target 2: the (driver key, consumer key) pairs whose link carries less
        # than the pair asks: their hands count towards both machines' hand options, and the
        # tree's belt legs bring the rest (``_direct_links``)
        self.partial = set()
        self.reserved = set()
        self.blocked_extra = set()   # the job's other trees' inserters: no tile of ours there
        self.feeds_in = {}    # state -> [(heading, (L, R))] another net's belt feeding it (a joint)
        self.loads = [0.0, 0.0]  # items/s the drivers attached so far put on each lane
        #: ``LaneJob.thru``: the lanes (0, 1) the through belt's end lands its flow on where
        #: it joined, or None: not joined (the flow is counted whole on each of them)
        self.thru_at = None
        self.src_loads = {}   # 5.0 step 2.3: source key -> [L, R] items/s its own drops put on
        # 5.0 step 2.3: the machine ends no option was placed whole at: goal index (a consumer) or
        # source key (a driver) -> {"have": {hand: n}, "carried": items/s, "rings": ...}
        self.short = {}
        # the finish, W10: the machines a splitter cut into the tree left with less than their
        # hands had (no other start reached the goal it was cut in for)
        self.starved = []
        self.lost = False
        self.pending = False  # drivers still to attach: a lane of the net's own may be EMPTY yet
        # 5.0 step 3: what each leg placed, in order: ("goal", goal index, the start it left
        # from, counts added), ("tap", goal index, the state tapped, counts added), ("driver",
        # the driver, its start, counts added, its last two states, the goal it met or -1)
        self.legs = []
        # 5.0 step 3: states that are a splitter's own half, no belt (a splitter cut into the
        # tree whose other half stands on a belt end's tile and feeds its consumer: ``split_end``)
        self.under = set()
        # the finish, W9: {own state: (L, R)} what stands on a belt of a tree that stands from
        # carriers that are no part of the tree (``Standing.lanes``: a lane pair's other net)
        self.also_on = {}
        self._tiles = None

    def copy(self):
        t = LaneTree.__new__(LaneTree)
        t.grid, t.me, t.costs, t.moves = self.grid, self.me, self.costs, self.moves
        t.lost, t._tiles = False, None
        t.pending, t.blocked_extra = self.pending, self.blocked_extra
        t.feeds_in = dict(self.feeds_in)
        t.loads = list(self.loads)
        t.thru_at = self.thru_at
        t.src_loads = {k: list(v) for k, v in self.src_loads.items()}
        t.short = dict(self.short)
        t.starved = list(self.starved)
        t.ride_edges = dict(self.ride_edges)
        t.enter_edges = dict(self.enter_edges)
        t.lent = self.lent
        t.succ, t.roots, t.rides = _Counted(self.succ), _Counted(self.roots), set(self.rides)
        t._states = None
        t.lanes, t.sink_at = dict(self.lanes), dict(self.sink_at)
        t.also = dict(self.also)
        t.joined = dict(self.joined)
        t.terminal, t.edir_at = dict(self.terminal), dict(self.edir_at)
        t.taps, t.drops, t.reserved = list(self.taps), list(self.drops), set(self.reserved)
        t.mines = list(self.mines)
        t.links, t.ridden, t.linked = list(self.links), list(self.ridden), set(self.linked)
        t.partial = set(self.partial)
        t.legs = list(self.legs)
        t.under = set(self.under)
        t.also_on = self.also_on
        t.any_reach = self.any_reach
        t.kept = self.kept
        return t

    def states(self):
        """Every state, roots first (sorted), each before its children. Kept while no move and
        no root changes (``_Counted``): a leg's set-up and every propagation asked for it
        again (review, empirical[5])."""
        succ, roots = self.succ, self.roots
        if not (isinstance(succ, _Counted) and isinstance(roots, _Counted)):
            return self._walk()
        got = self.__dict__.get("_states")
        if got is None or got[0] is not succ or got[1] is not roots \
                or got[2] != (succ.n, roots.n):
            got = self._states = (succ, roots, (succ.n, roots.n), self._walk())
        return list(got[3])

    def _walk(self):
        out, seen, stack = [], set(), sorted(self.roots, reverse=True)
        while stack:
            s = stack.pop()
            if s in seen:
                continue
            seen.add(s)
            out.append(s)
            mv = self.succ.get(s)
            if mv is None:
                continue
            stack.extend(reversed(_children(mv)))
        return out

    def own(self):
        return [s for s in self.states() if s not in self.rides]

    def tiles(self):
        """tile -> owners (own states, splitter halves, inserters)."""
        if self._tiles is None:
            own = {}
            for s in self.own():
                own.setdefault((s[0], s[1]), []).append(s)
                mv = self.succ.get(s)
                if mv and mv[0] == "split":
                    for t in steiner.split_tiles(s, mv[1]):
                        own.setdefault(t, []).append(("splitter", s))
            for q, *_r in self.taps + self.drops + self.links:
                own.setdefault(q, []).append(("ins", q))
            self._tiles = own
        return self._tiles

    def touch(self):
        self._tiles = None

    def overlaps(self):
        """The tiles two of the tree's own carriers share (a belt, an underground end, a
        splitter's half, an inserter): a tree may place nothing over itself. A state under a
        splitter's half (``under``, 5.0 step 3: the half that feeds a consumer's belt itself,
        or a standing splitter's) is that half, no carrier of its own. -> sorted tiles."""
        return sorted(t for t, owners in self.tiles().items()
                      if len({o for o in owners if o not in self.under}) > 1)

    def free(self, t):
        """May a carrier of the tree stand on ``t``? Not on the hard ground, the tree's own
        tiles or a reserved one. A tile only another net's route holds this negotiation round
        (the grid's ``soft``) is free at a price (``soft_at``): the finish, W10, a hand or a
        splitter's half pays for it as a belt does, where before it was refused."""
        return (not self.grid.blocked(t) and t not in self.tiles() and t not in self.reserved
                and t not in self.blocked_extra)

    def soft_at(self, *tiles):
        """The soft price of ``tiles`` together (0.0 on hard ground alone)."""
        soft = getattr(self.grid, "soft", None)
        if not soft:
            return 0.0
        return sum(soft.get(t, 0.0) for t in tiles)

    def spans(self):
        out = {0: set(), 1: set()}
        for s in self.own():
            mv = self.succ.get(s)
            if mv and mv[0] == "jump":
                c = mv[1]
                k = abs(c[0] - s[0]) + abs(c[1] - s[1])
                out[c[2] % 2] |= {(s[0] + DX[c[2]] * j, s[1] + DY[c[2]] * j) for j in range(k + 1)}
        return out

    def out_heading(self, s):
        """The heading the carrier at ``s`` runs: a step's child heading, a side-load's or
        entry's direction, a Fixed end's ``edir``, else its own."""
        mv = self.succ.get(s)
        if mv is None:
            return self.edir_at.get(s, s[2])
        if mv[0] in ("step", "side", "enter"):
            return _towards(s, mv[1])       # a step's child arrived that way; a driver
        return s[2]                         # attached straight into a tree belt did not

    def fronts(self):
        """{tile: the tile of the tree's open end that points at it} (review, sink-driver 3):
        the tile ahead of every own belt or exit nothing leaves yet (a leaf that is no Fixed
        end: a tap's belt beside its machine, a waypoint) and of a splitter's output nothing
        takes. A belt placed there is fed by that end in the game, so the search places one only
        as that end's own continuation (``_leg_py``; the tile's value is where it comes from).
        A tile two ends point at maps to itself: a belt there is no one end's continuation."""
        out = {}

        def add(f, t):
            out[f] = t if out.get(f, t) == t else f
        for s in self.own():
            if s in self.under:
                continue
            mv = self.succ.get(s)
            if mv is None:
                if not self.terminal.get(s):
                    add(_step((s[0], s[1]), self.out_heading(s)), (s[0], s[1]))
            elif mv[0] == "split" and None in mv[2:]:
                for idx, o in enumerate(steiner.split_tiles(s, mv[1])):
                    if mv[2 + idx] is None:
                        add(_step(o, s[2]), o)
        return out

    def preds(self):
        """state -> [(the heading it is fed in, feeder)] over own and ride states."""
        out = {}
        for s, mv in self.succ.items():
            if mv[0] in ("split", "ride2"):
                for c in _children(mv):
                    out.setdefault(c, []).append((s[2], s))
            elif mv[0] in ("jump", "ride"):
                out.setdefault(mv[1], []).append((s[2], s))
            else:                                   # side, enter: pointing at the child's tile
                out.setdefault(mv[1], []).append((_towards(s, mv[1]), s))
        return out

    def carrier(self, s):
        if s[3]:
            return "ug_out"
        mv = self.succ.get(s)
        return "ug_in" if mv and mv[0] == "jump" else "belt"

    def feed_headings(self, s, preds):
        """The headings (0-3) of what feeds own state ``s``: its predecessors and, for a driver
        belt end, the belt behind it."""
        out = [h for h, _p in preds.get(s, ())]
        if s in self.roots and self.roots[s][1][0] == "start":
            out.append(self.roots[s][1][1])
        out += [h for h, _ln in self.feeds_in.get(s, ())]
        return out

    def is_turn(self, s, preds):
        """Is own belt ``s`` a curve: fed from one side only, nothing behind."""
        hd = self.out_heading(s)
        fs = self.feed_headings(s, preds)
        return self.carrier(s) == "belt" and len(fs) == 1 and fs[0] != hd and \
            _entry("belt", hd, fs[0], fs) == "turn"

    def drop_lane_at(self, s, q, preds):
        """The lane an inserter at ``q`` dropping onto own carrier ``s`` fills (the table)."""
        ddir = _towards(q, s)
        hd = self.out_heading(s) if self.carrier(s) == "belt" else s[2]
        if self.is_turn(s, preds):
            come = self.feed_headings(s, preds)[0]
            return phys.turn_drop_lane(come * 4, hd * 4, ((ddir + 2) % 4) * 4)
        return phys.drop_lane(ddir * 4, hd * 4)

    def mine_lane_at(self, s, m):
        """The lane a drill facing ``m & 3`` (0-3) drops onto own carrier ``s`` fills (the
        native kernel's ``mine_lane_at``)."""
        hd = self.out_heading(s) if self.carrier(s) == "belt" else s[2]
        return phys.mine_lane((m & 3) * 4, hd * 4)

    def carried(self):
        """{own state: [root states]} the roots a carry hand feeds from each state (the finish,
        W6): a carry is a drop whose source is a belt of the tree, ``drops`` rows keyed
        ("carry", the tile picked from), and its root's kind is ("carry", the hand's tile)."""
        rows = [d for d in self.drops if isinstance(d[3], tuple)]
        if not rows:
            return {}
        at = {}
        for st in self.own():
            at.setdefault((st[0], st[1]), st)
        out = {}
        for q, _name, _g, key, tile in rows:
            src = at.get(key[1])
            root = next((r for r, (_i, how) in self.roots.items()
                         if how == ("carry", q) and (r[0], r[1]) == tile), None)
            if src is not None and root is not None:
                out.setdefault(src, []).append(root)
        return out


    def _mined(self):
        """{own or ride state: [m]} the machines that drop onto each (``mines``), and whether
        one drops onto no belt of the tree."""
        out, orphan = {}, False
        if not self.mines:
            return out, orphan
        at = {}
        for s in self.states():
            at.setdefault((s[0], s[1]), []).append(s)
        for key, tile, m in self.mines:
            held = at.get(tile, ())
            for s in held:
                out.setdefault(s, []).append((m, key))
            orphan = orphan or not held
        return out, orphan

    def propagate(self, extra=(), plan=None):
        """``lanes`` of every state from the roots by the table: own belts by ``lanephys.fed``,
        ride states by the move that entered them (``ride_edges``); ``extra`` [(state, heading,
        (L, R))] phantom feeds for a trial. -> False when a lane would hold two ids or a feed of
        the net's own items is lost. ``plan``: ``_prop_plan`` of a tree this one is an unchanged
        copy of (a trial's: ``_tree_entries``), else worked out here; kept as ``last_plan``."""
        me = self.me
        if plan is None:
            plan = self._prop_plan()
        self.last_plan = plan
        every, pos, early, rows, orphan = plan
        content = {s: self.lanes[s] for s in self.rides if s in self.lanes}
        extra_at = {}
        for st, h, ln in extra:
            extra_at.setdefault(st, []).append((h * 4, tuple(ln)))
        ok = True
        EE = (EMPTY, EMPTY)
        lanes_get = self.lanes.get

        def _seen(s):
            # what a reader of ``s`` read of it before ``s`` was done this round
            return content[s] if s in content else lanes_get(s, EE)
        for _round in range(len(every) + 3):
            changed, ok = False, True      # judged at the fixpoint: a state fed before its
            stale = False                  # (a state changed after a reader read it)
            for row in rows:               # feeders have content looks lost for a round
                s = row[0]
                if row[1] == "check":
                    continue                   # read once at the fixpoint, below
                if row[1]:
                    via, src, dst, ug, host = row[2]
                    p = row[3]
                    held = content[p] if p in content else lanes_get(p, EE)
                    got = _merge(self.moves, via, src, dst, ug, held, host, me)
                    if got is None:
                        ok = False
                        got = content[s] if s in content else lanes_get(s, EE)
                    if content.get(s) != got:
                        stale = stale or (early.get(s, len(every)) <= pos[s]
                                          and got != _seen(s))
                        content[s] = got
                        changed = True
                    continue
                _s, _r, kind, hd4, pins, fixed, drs, mls, also = row
                feeds, tunnel = [], []
                for h4, p, jump in pins:
                    held = content[p] if p in content else lanes_get(p, EE)
                    if jump:
                        tunnel.append(held)
                    else:
                        feeds.append((h4, held))
                if s in extra_at:
                    fixed = fixed + tuple(extra_at[s])
                out, lost = _fed_ids(kind, hd4, tuple(feeds) + fixed)
                sets = {ln: set(v) for ln, v in out.items()}
                for held in tunnel:
                    for ln, v in _tunnel_ids(held).items():
                        sets.setdefault(ln, set()).update(v)
                if me in lost:
                    ok = False
                for p, lane in drs:
                    if p is not None and me not in (content[p] if p in content
                                                    else lanes_get(p, EE)):
                        continue           # a carry hand passes on only what its belt holds
                    sets.setdefault(lane, set()).add(me)
                for lane in mls:
                    sets.setdefault(lane, set()).add(me)
                for ln, v in also:
                    sets.setdefault(ln, set()).add(v)
                ids = _ids({ln: frozenset(v) for ln, v in sets.items()})
                if ids is None:
                    ok = False
                    ids = EE
                if content.get(s) != ids:
                    stale = stale or (early.get(s, len(every)) <= pos[s] and ids != _seen(s))
                    content[s] = ids
                    changed = True
            if not changed or not stale:
                break
        for row in rows:
            if row[1] == "check":
                # 5.0.1: an own belt's side-load onto a ride state fed along its host too, by
                # its own move, on what its feeder holds at the fixpoint
                via, src, dst, ug, host = row[2]
                held = content[row[3]] if row[3] in content else lanes_get(row[3], EE)
                if me in held and _merge(self.moves, via, src, dst, ug, held, host, me) is None:
                    ok = False
        for s in every:
            self.lanes[s] = content.get(s, self.lanes.get(s, (EMPTY, EMPTY)))
        ok = ok and not orphan
        self.lost = not ok
        return ok

    def _prop_plan(self):
        """What ``propagate`` reads of the tree's shape, worked out once a call, not once a
        round (review, empirical[5]): (every state, its place, the earliest place a reader of
        each holds, the rows, a hand drops or picks off no belt of the tree). A row: (state,
        True, the ride edge, its feeder) or (state, False, kind, heading * 4, [(feed heading *
        4, feeder, is a tunnel)], ((heading * 4, (L, R)), ...) the feeds that are no state,
        [(the carry's belt state or None, drop lane)], [mine lanes], [(lane, id)])."""
        preds = self.preds()
        drops = {}
        ride_tiles = {(s[0], s[1]) for s in self.rides}
        orphan = False
        picked = {}                        # a carry hand's tile -> the own state it picks from
        for q, _n, _d, _k, tile in self.drops:
            held = [s for s in self.tiles().get(tile, ()) if isinstance(s, tuple)]
            for s in held:
                drops.setdefault(s, []).append(q)
            if tile not in ride_tiles and not any(s[0] != "ins" for s in held):
                orphan = True              # a hand dropping onto no belt of the tree
            if isinstance(_k, tuple):
                src = [s for s in self.tiles().get(_k[1], ())
                       if len(s) == 4 and not isinstance(s[0], str)]
                if not src:
                    orphan = True          # a carry hand picking from no belt of the tree
                else:
                    picked[q] = src[0]
        mined, lone = self._mined()
        orphan = orphan or lone
        every = self.states()
        # who reads each state's content: its children, a carry hand's drop from it. A round
        # in which no state changed after one of its readers read it is the fixpoint already:
        # the round after it would read and write the same, so it is not run (review,
        # empirical[5]: the round that only confirmed was half of every propagation)
        pos = {s: k for k, s in enumerate(every)}
        early = {}                         # state -> the earliest place a reader of it holds
        for s in every:
            if s in self.rides:
                ps = preds.get(s, ())
                deps = [ps[0][1]] if self.ride_edges.get(s) is not None and len(ps) == 1 \
                    else []
            else:
                deps = [p for _h, p in preds.get(s, ())] + [
                    picked[q] for q in drops.get(s, ()) if q in picked]
            for p in deps:
                if pos[s] < early.get(p, len(every)):
                    early[p] = pos[s]
        rows = []
        pending = self.pending
        for s in every:
            if s in self.rides:
                edge = self.ride_edges.get(s)
                ps = preds.get(s, ())
                if edge is not None and len(ps) == 1:
                    rows.append((s, True, edge, ps[0][1]))
                elif len(ps) > 1:
                    # 5.0.1 (fuzz z1_26): a ride state fed along its host and from the side by
                    # an own belt (``enter``): its lanes stay the host's, but the side-load is
                    # checked by its own move, which blocks a lane onto an underground's closed
                    # side (the game stops those items there)
                    for _h, p in ps:
                        if self.succ.get(p, ("",)) == ("enter", s) and (p, s) in self.enter_edges:
                            rows.append((s, "check", self.enter_edges[(p, s)], p))
                continue                      # a drop onto a host: its lanes are its own
            kind = self.carrier(s)
            hd = self.out_heading(s) if kind == "belt" else s[2]
            pins = [(h * 4, p, self.succ.get(p, ("",))[0] == "jump")
                    for h, p in preds.get(s, ())]
            fixed = []
            if s in self.roots and self.roots[s][1][0] == "start":
                fixed.append((self.roots[s][1][1] * 4, tuple(self.roots[s][0])))
            for h, ln in self.feeds_in.get(s, ()):
                fixed.append((h * 4, tuple(ln)))
            drs = [(picked[q] if q in picked and not pending else None,
                    self.drop_lane_at(s, q, preds)) for q in drops.get(s, ())]
            mls = [self.mine_lane_at(s, m) for m, _key in mined.get(s, ())]
            also = [(ln, v) for ln, v in zip("LR", self.also_on[s]) if v != EMPTY] \
                if s in self.also_on else []
            rows.append((s, False, kind, hd * 4, pins, tuple(fixed), drs, mls, also))
        return every, pos, early, rows, orphan

    def tokens(self):
        """{state: {lane: frozenset(driver tokens)}}: where each driver's items run, by the same
        rows as ``propagate`` (``lanephys.fed``, ``carry``, the drop lanes, the ride edges), each
        driver its own label: a drop's source key, a driver belt end's tile. ``propagate`` says
        which net a lane holds; this says whose flow it carries (a wide net's lane loads)."""
        preds = self.preds()
        none = {"L": frozenset(), "R": frozenset()}
        drops = {}
        for q, _n, _d, key, tile in self.drops:
            for s in self.tiles().get(tile, ()):
                if isinstance(s, tuple):
                    drops.setdefault(s, []).append((q, key))
        mined, _lone = self._mined()
        at = {}
        for s in self.own():
            at.setdefault((s[0], s[1]), s)

        def of(key):
            # a carry hand passes on what the belt it picks from carries, off both its lanes
            if not isinstance(key, tuple):
                return {key}
            held = content.get(at.get(key[1]), none)
            return held["L"] | held["R"]
        content = {}
        every = self.states()
        for _round in range(len(every) + 3):
            changed = False
            for s in every:
                if s in self.rides:
                    edge = self.ride_edges.get(s)
                    ps = preds.get(s, ())
                    got = {"L": set(), "R": set()}
                    if edge is not None and len(ps) == 1:
                        via, src, dst, ug, _host = edge
                        held = content.get(ps[0][1], none)
                        for a, b in self.moves[(via, src, dst, ug)][0]:
                            got[phys.LANES[b]] |= held[phys.LANES[a]]
                    for q, key in drops.get(s, ()):
                        got[self.drop_lane_at(s, q, preds)].update(of(key))
                    for m, key in mined.get(s, ()):
                        got[phys.mine_lane(m * 4, s[2] * 4)].add(key)
                else:
                    kind = self.carrier(s)
                    hd = self.out_heading(s) if kind == "belt" else s[2]
                    feeds, tunnel = [], []
                    for h, p in preds.get(s, ()):
                        held = content.get(p, none)
                        if self.succ.get(p, ("",))[0] == "jump":
                            tunnel.append(held)
                        else:
                            feeds.append((h * 4, held))
                    if s in self.roots and self.roots[s][1][0] == "start":
                        tok = frozenset(((s[0], s[1]),))
                        init = self.roots[s][0]
                        feeds.append((self.roots[s][1][1] * 4,
                                      {ln: tok if init[i] == self.me else frozenset()
                                                 for i, ln in enumerate(phys.LANES)}))
                    out, _lost = phys.fed(kind, hd * 4, feeds)
                    got = {ln: set(out.get(ln, ())) for ln in phys.LANES}
                    for held in tunnel:
                        for ln, v in phys.carry("tunnel", held).items():
                            got[ln] |= set(v)
                    for q, key in drops.get(s, ()):
                        got[self.drop_lane_at(s, q, preds)].update(of(key))
                    for m, key in mined.get(s, ()):
                        got[self.mine_lane_at(s, m)].add(key)
                frozen = {ln: frozenset(v) for ln, v in got.items()}
                if content.get(s) != frozen:
                    content[s] = frozen
                    changed = True
            if not changed:
                break
        return content

    def _edge_lanes(self, a, c, ln, preds):
        """The lanes (0, 1) of child ``c`` that items on lane ``ln`` of ``a`` move onto, by the
        table (``lanephys.fed`` with every feed of ``c`` as it stands, a ride's edge, a tunnel)."""
        if c in self.rides:
            # 5.0.1 (fuzz z1_26): the move from ``a`` itself where ``a`` enters ``c`` from the
            # side; the ride edge is the host's own feed (a tunnel, a step), whose lanes all pass
            edge = self.enter_edges.get((a, c)) if self.succ.get(a, ("",)) == ("enter", c) \
                else None
            edge = edge or self.ride_edges.get(c)
            if edge is None:
                return []
            via, src, dst, ug, _host = edge
            return sorted({b for x, b in self.moves[(via, src, dst, ug)][0] if x == ln})
        mark = frozenset(("*",))
        held = {"L": mark if ln == 0 else frozenset(), "R": mark if ln == 1 else frozenset()}
        if self.succ.get(a, ("",))[0] == "jump":
            got = phys.carry("tunnel", held)
            return [i for i, n in enumerate(phys.LANES) if "*" in got.get(n, ())]
        none = frozenset()
        feeds = []
        for h, p in preds.get(c, ()):
            if self.succ.get(p, ("",))[0] == "jump":
                continue
            feeds.append((h * 4, held if p == a else {"L": none, "R": none}))
        if c in self.roots and self.roots[c][1][0] == "start":
            feeds.append((self.roots[c][1][1] * 4, {"L": none, "R": none}))
        for h, _ln in self.feeds_in.get(c, ()):
            feeds.append((h * 4, {"L": none, "R": none}))
        kind = self.carrier(c)
        hd = self.out_heading(c) if kind == "belt" else c[2]
        out, _lost = phys.fed(kind, hd * 4, feeds)
        return [i for i, n in enumerate(phys.LANES) if "*" in out.get(n, ())]

    def lane_map(self):
        """{state: (L bits, R bits)}: for each lane of each state, the lanes (bit 1 L, 2 R) its
        items hold at the goals met downstream (the table's moves, edge by edge)."""
        preds = self.preds()
        out = {}
        for root in self.states():
            stack = [(root, False)]
            while stack:
                s, done = stack.pop()
                if s in out:
                    continue
                kids = _children(self.succ[s]) if s in self.succ else ()
                if not done:
                    stack.append((s, True))
                    stack.extend((c, False) for c in kids if c not in out)
                    continue
                m = [1, 2] if s in self.sink_at else [0, 0]
                for c in kids:
                    mc = out.get(c, (0, 0))
                    for ln in (0, 1):
                        for l2 in self._edge_lanes(s, c, ln, preds):
                            m[ln] |= mc[l2]
                out[s] = tuple(m)
        return out

    def drop_lanes(self, key, lmap=None, preds=None):
        """[[lane (0, 1), ...]] for each drop source ``key`` has in the tree as it stands: the
        lanes its items hold at the goals met downstream (``lane_map``), or the lane it drops
        onto where no goal is downstream of it yet. The lane is read off the belt as it is now
        (``drop_lane_at``): a belt that became a curve since the hand was placed (a later
        driver's belt turned into it) has moved its drop to the other lane. None where a drop
        stands on no state of the tree."""
        lmap = self.lane_map() if lmap is None else lmap
        preds = self.preds() if preds is None else preds
        tiles = self.tiles()
        out = []
        for q, _n, _d, k, tile in self.drops:
            if k != key:
                continue
            s = next((o for o in tiles.get(tile, ()) if isinstance(o, tuple)), None)
            if s is None:
                return None
            ln = phys.LANES.index(self.drop_lane_at(s, q, preds))
            bits = lmap.get(s, (0, 0))[ln]
            out.append([i for i in (0, 1) if bits >> i & 1] or [ln])
        return out

    def lost_lanes(self, preds=None):
        """{state: bits (1 L, 2 R)} the lanes whose items are lost downstream: a move on the way
        blocks them (a side-load onto an underground end, the table's ``blocked``). What a
        trial propagation of a tree of the net alone finds, in one pass (``_tree_entries``)."""
        preds = self.preds() if preds is None else preds
        out = {}
        for root in self.states():
            stack = [(root, False)]
            while stack:
                s, done = stack.pop()
                if s in out:
                    continue
                kids = _children(self.succ[s]) if s in self.succ else ()
                if not done:
                    stack.append((s, True))
                    stack.extend((c, False) for c in kids if c not in out)
                    continue
                bits = 0
                for c in kids:
                    for ln in (0, 1):
                        to = self._edge_lanes(s, c, ln, preds)
                        if not to or any(out.get(c, 0) >> l2 & 1 for l2 in to):
                            bits |= 1 << ln
                out[s] = bits
        return out

    def end_loads(self, rates):
        """[L, R] items/s at the goals met so far (the most at any of them): each driver's rate
        (``rates`` {token: items/s}) split over the lanes its items reach there."""
        tok = self.tokens()
        loads = [0.0, 0.0]
        for s in self.sink_at:
            sets = tok.get(s)
            if not sets:
                continue
            here = [0.0, 0.0]
            for t in sets["L"] | sets["R"]:
                on = [i for i, ln in enumerate(phys.LANES) if t in sets[ln]]
                for i in on:
                    here[i] += (rates.get(t) or 0.0) / len(on)
            loads = [max(a, b) for a, b in zip(loads, here)]
        return loads

    def end_lanes(self, token):
        """The lanes (0, 1) ``token``'s items reach at the goals met so far."""
        tok = self.tokens()
        return sorted({i for s in self.sink_at for i, ln in enumerate(phys.LANES)
                       if token in tok.get(s, {}).get(ln, ())})

    def meet_end(self, s, need, preds):
        """A Fixed end reached by a turn, the net on both lanes, where ``need`` puts another net
        of the job on the other lane: that net's belt into the free flank makes the turn a
        two-sided side-load (the table), this net then on its lane alone. Met provisionally;
        the other net's entry (``_host_entries``, a chain's end) or the job's problems settle it."""
        me = self.me
        if self.lanes.get(s) != (me, me) or not self.is_turn(s, preds):
            return False
        if not any(n not in (me, EMPTY, ANY, PENDING, FOREIGN) for n in need):
            return False
        come = self.feed_headings(s, preds)[0]
        got = _merge(self.moves, _VIA["side"], come, self.out_heading(s), 1, (me, me),
                     (EMPTY, EMPTY), me)
        if got is None or not lanes_ok(need, got[0], got[1], me):
            return False
        return self.free(_step((s[0], s[1]), come))

    def met(self):
        """The goal indexes met so far (``sink_at`` and ``also``, and the consumers every driver
        links into by hand)."""
        return set(self.sink_at.values()) | set(self.also) | self.linked

    def goals_ok(self, goals, strict=False):
        """Every goal met so far still holds on the lanes as propagated (``strict``: as
        declared; else a lane of the net's own may still be EMPTY while drivers are pending)."""
        preds = None
        for s, i in list(self.sink_at.items()) + [(s, i) for i, s in self.also.items()]:
            g = goals[i]
            L, R = self.lanes.get(s, (EMPTY, EMPTY))
            if isinstance(g, (Fixed, Way)) or g.need is not None:
                need = _pending(g.need, self.me) if self.pending and not strict else g.need
                if not lanes_ok(need, L, R, self.me):
                    if not isinstance(g, Fixed) or s in self.rides:
                        return False
                    preds = self.preds() if preds is None else preds
                    if not self.meet_end(s, need, preds):
                        return False
                if isinstance(g, Tap) and {L, R} & g.reject:
                    return False
            elif (self.me not in (L, R) and not (self.pending and not strict)) or {L, R} & g.reject:
                return False
        return True

    def stem(self, skip=(), rides=False):
        """The own states upstream of every goal met so far (where a driver may attach), less
        the goals in ``skip`` (5.0: a machine that drives and takes from one net needs none of
        its own items back, so the belt past its own tap is stem for it). ``rides``: the states
        it rides on a host too (a hand may drop onto the host belt there, on the tree's lane)."""
        # a state where a second machine's tap is met (``also``) is an end as much as its
        # ``sink_at`` one: whichever was met first, the other still needs the items there
        ends = {s for s, i in self.sink_at.items() if i not in skip} | \
            {s for i, s in self.also.items() if i not in skip}
        mine = list(self.states()) if rides else self.own()
        if not ends:
            return set(mine)
        desc = {}
        carried = self.carried()

        def below(s):
            for q, down in _from_ends(self.succ, carried, s, desc):    # and past a carry hand
                desc[q] = {q}.union(*(desc.get(c, ()) for c in down))
            return desc[s]
        if self.any_reach:
            # a net `any` (``LaneJob.any_ids``): a driver joins wherever its items reach some
            # consumer, as the judge has it (``connect.Dealt``: each driver reaches one, each
            # consumer is reached). exp10: IronStart's first furnace stands past the gear
            # makers' picks on the plate trunk, and was placed a loop back below them
            return {s for s in mine if ends & below(s)}
        return {s for s in mine if ends <= below(s)}

    def trunk(self):
        """The own states every driver's items pass (5.0 step 3: where a new consumer may branch
        off a tree that stands): downstream of every root that puts items on and of every belt
        a hand drops onto. All of them where nothing feeds the tree yet."""
        tiles = self.tiles()
        srcs = {s for s, (_init, how) in self.roots.items()
                if how[0] in ("start", "drop", "mine")}
        # (5.2.1: not a carry hand's drop: it passes on what is already the net's)
        for tile in [d[4] for d in self.drops if not isinstance(d[3], tuple)] + \
                [mn[1] for mn in self.mines]:
            srcs |= {s for s in tiles.get(tile, ()) if len(s) == 4 and not isinstance(s[0], str)}
        out = None
        carried = self.carried()
        for r in srcs:
            got, todo = set(), [r]
            while todo:
                s = todo.pop()
                if s in got:
                    continue
                got.add(s)
                mv = self.succ.get(s)
                if mv is not None:
                    todo.extend(_children(mv))
                todo.extend(carried.get(s, ()))
            out = got if out is None else out & got
        own = set(self.own())
        return own if out is None else out & own

    # -- views ------------------------------------------------------------------------------------
    def entities(self, net="net"):
        """Plan entities of the tree (steiner's format): own belts, undergrounds, splitters and
        the inserters; rides place nothing."""
        ents, split_at = [], set()
        for s in self.own():
            x, y, d, ex = s
            mv = self.succ.get(s)
            if s in self.under:
                continue
            if mv is not None and mv[0] == "jump":
                ents.append(_ent("underground-belt", x, y, d, net, "input"))
                continue
            if mv is not None and mv[0] == "split" and \
                    frozenset(steiner.split_tiles(s, mv[1])) not in split_at:
                n, m = steiner.split_tiles(s, mv[1])
                split_at.add(frozenset((n, m)))        # a merge: one splitter, two feeds
                ents.append({"name": "splitter", "cell": steiner.split_cell(n, m, d),
                             "direction": _fdir(d), "role": "spine", "net": net})
            if ex:
                ents.append(_ent("underground-belt", x, y, d, net, "output"))
            else:
                ents.append(_ent("transport-belt", x, y, self.out_heading(s), net))
                if s in self.roots and self.roots[s][1][0] == "stub":
                    # the empty belt behind a join: it carries nothing and makes the join a
                    # side-load (``route._is_stub`` keeps it while the net has a route)
                    ents[-1]["role"] = "stub"
        for q, name, direction, sink, arm in self.taps:
            ents.append(_tap_ent(name, q, direction, arm, f"{net}~{sink}"))
        for q, name, g, key, _tile in self.drops:
            ents.append(_tap_ent(name, q, _fdir(g), None,
                                 f"{net}->{net}" if isinstance(key, tuple) else f"{key}->{net}"))
        for q, name, g, arm, sk, tk in self.links:
            ents.append(hand_plan((q, name, g, arm), f"{sk}->{tk}"))
        return ents

    def counts(self):
        c = {"belts": 0, "turns": 0, "undergrounds": 0, "splitters": 0, "taps": len(self.taps),
             "drops": len(self.drops), "rides": len(self.rides), "links": len(self.links),
             "carries": sum(1 for d in self.drops if isinstance(d[3], tuple))}
        for s in self.own():
            mv = self.succ.get(s)
            if s in self.under:
                continue
            if s[3]:
                c["undergrounds"] += 1
            if mv is not None and mv[0] == "jump":
                c["undergrounds"] += 1
                continue
            if not s[3]:
                c["belts"] += 1
            if mv is not None and mv[0] == "split":
                c["splitters"] += 1
            elif mv is not None and mv[0] == "step" and mv[1][2] != s[2] and s not in self.roots:
                c["turns"] += 1
        return c

    def cost(self):
        c, k = self.counts(), self.costs
        return round(c["belts"] * k["belt"] + c["turns"] * k["turn"] + c["undergrounds"] / 2 * k["ug"]
                     + c["splitters"] * k["split"] + c["rides"] * k["ride"]
                     + sum(k["long_tap"] if n == "long-handed-inserter" else k["tap"]
                           for _q, n, _d, _s, _a in self.taps)
                     + sum(_carry_price(k, n) if isinstance(src, tuple) else
                           k["long_tap"] if n == "long-handed-inserter" else k["hand"]
                           for _q, n, _d, src, _t in self.drops)
                     + sum(k["long_tap"] if n == "long-handed-inserter" else k["tap"]
                           for _q, n, *_r in self.links), 3)


    def ride_tiles(self):
        return {(s[0], s[1]) for s in self.rides}

    def stub_targets(self):
        """The belts a stub side-loads: each keeps the heading the stub gave it (its next step is
        straight), across legs too."""
        return {mv[1] for s, mv in self.succ.items()
                if mv[0] == "step" and s in self.roots and self.roots[s][1][0] == "stub"}

    def behind(self):
        """{tile: (heading, (L, R))} the driver belts behind the tree's start roots."""
        return {(s[0], s[1]): (how[1], init) for s, (init, how) in self.roots.items()
                if how[0] == "start"}

    def hosts(self):
        """The own carriers as host items: [(tile, heading, kind, (L, R))]."""
        out = []
        for s in self.own():
            mv = self.succ.get(s)
            if mv is not None and mv[0] == "split":
                for t in steiner.split_tiles(s, mv[1]):
                    out.append((t, s[2], "splitter", self.lanes.get(s, (EMPTY, EMPTY))))
            if s in self.under:
                continue
            kind = self.carrier(s)
            h = self.out_heading(s) if kind == "belt" else s[2]
            out.append(((s[0], s[1]), h, kind, self.lanes.get(s, (EMPTY, EMPTY))))
        return out


# -- hosts ----------------------------------------------------------------------------------------
class _HostMap(dict):
    """{tile: Host} with the ``Hosts``' ``alias`` (``_spec``)."""
    alias = None


def _usable(hosts, info, me, goals, met):
    """The finish, W11: ``hosts`` with what ``info`` (a ``Hosts``) says of other nets'
    carriers put on them, less every tile this net can make no use of: only a tile an entry
    may land the net's items on (``_down_ok``) and the chain on from it are hosts to the
    search. Where no tile can be entered there are none: the search is the one of a net alone
    (its heuristic and its reroute rounds as they are without hosts). -> _HostMap."""
    for t, h in hosts.items():
        h.ends, h.poison = t in info.ends, t in info.poison
        h.owner, h.spare = info.owner.get(t, ()), info.spare.get(t)
    own = set().union(*info.alias.values()) if info.alias else set()
    # where a ride can end: a tile a hand of one of the job's machines may pick from (within
    # a long hand's reach of the machine), a hand of another net that serves one (``lent``),
    # a belt of the net's own behind its belt end (``alias``). A chain that passes none is
    # no host: the net could only ride it to its end and walk on
    rects = [g.rect for g in goals if isinstance(g, Tap)]
    lent = {t for g in goals if isinstance(g, Tap) for t in info.lent.get(g.name, ())}
    # pass 38 (F1, H1): a belt end of the net's own that another net's belt stands on (a shared
    # end: the other net placed it, this one side-loads onto its own lane of it)
    shared = {g.tile for g in goals if isinstance(g, Fixed) and FOREIGN in g.need}
    use = {t for t in hosts if t in own or t in lent or t in shared or any(
        r[0] - 3 <= t[0] < r[2] + 3 and r[1] - 3 <= t[1] < r[3] + 3 for r in rects)}
    reach = {}

    def useful(t):
        """The chain from ``t`` on passes a tile of ``use``."""
        seen, todo = set(), [t]
        while todo:
            u = todo.pop()
            if u in seen:
                continue
            seen.add(u)
            if u in use or reach.get(u):
                for v in seen:
                    reach[v] = reach.get(v) or v == t
                reach[t] = True
                return True
            todo += hosts[u].next
        reach[t] = False
        return False
    bad = _down_bad(hosts, me, goals, met) if use else ()
    todo = [t for t, h in sorted(hosts.items()) if h.kind != "splitter"
            and any((h.lanes[ln] == EMPTY or t in own) and (t, ln) not in bad
                    for ln in (0, 1)) and useful(t)] if use else []
    keep = set()
    while todo:
        t = todo.pop()
        if t not in keep:
            keep.add(t)
            todo += hosts[t].next
    out = _HostMap((t, h) for t, h in hosts.items() if t in keep)
    out.alias = {k: v & keep for k, v in info.alias.items() if v & keep}
    return out


def build_hosts(items, free, riders=None, behind=None):
    """{tile: Host} from ``items`` [(tile, heading 0-3, kind, (L, R))]: each tile's chain (where
    its items flow on: the belt ahead it feeds, an entrance's exit, both halves' fronts of a
    splitter), its feeds and the free tile its chain ends into (``free(tile)``). ``riders``
    {tile: (L, R)}: what rides there already (a net placed before), over the item's own lanes.
    ``behind`` {tile: (heading, (L, R))}: a belt that is no item feeds the tile from behind (a
    driver's belt end), so the tile is no curve for a side feed to make."""
    at = {tuple(t): (int(h), kind, tuple(lanes)) for t, h, kind, lanes in items}
    if riders:
        for t, ln in riders.items():
            if t in at:
                h, kind, _old = at[t]
                at[t] = (h, kind, tuple(ln))
    hosts = {t: Host(t, h, kind, lanes) for t, (h, kind, lanes) in at.items()}
    for t, (h, lanes) in (behind or {}).items():
        if t in hosts:
            hosts[t].feeds.append((h, tuple(lanes)))
    for t, (h, kind, lanes) in at.items():
        host = hosts[t]
        if kind == "ug_in":
            for k in range(1, 12):
                u = _step(t, h, k)
                if u in at and at[u][0] == h and at[u][1] in ("ug_in", "ug_out"):
                    if at[u][1] == "ug_out":
                        host.next.append(u)
                        hosts[u].feeds.append((h, lanes))
                    break
            continue
        fronts = [_step(t, h)]
        if kind == "splitter":
            for side in (1, 3):
                m = _step(t, (h + side) % 4)
                if m in at and at[m][1] == "splitter" and at[m][0] == h:
                    fronts.append(_step(m, h))
        for k, f in enumerate(fronts):
            if f in at:
                fh, fk, _fl = at[f]
                if _entry(fk, fh, h, [h]) is not None:
                    host.next.append(f)
                    if k == 0:          # the other half's front is fed by that half, once
                        hosts[f].feeds.append((h, lanes))
            elif kind != "splitter" and free(f) and host.leave is None:
                host.leave = f
    return hosts


def _hop_via(host, nh):
    """The move kind of one step of a chain, from ``host`` into ``nh`` (tunnel from an entrance
    to its exit)."""
    if host.kind == "ug_in" and nh.kind == "ug_out":
        return "tunnel"
    return nh.via_of(host.heading)


def _shared_ends(goals):
    """The tiles of the job's belt ends that another net's lane shares (pass 38: a ``Fixed``
    whose need holds ``FOREIGN``): what a host carries past one goes into the end, which takes
    it; the chain is not followed on from there."""
    return {g.tile for g in goals if isinstance(g, Fixed) and FOREIGN in g.need}


def _down_ok(hosts, tile, lane, me, goals, met, content=None):
    """May ``me`` enter host ``tile`` on ``lane`` (0 L, 1 R): along the chain from there its
    items land on no lane another id holds and break no met goal of another net (``met``
    {tile: goal index}). Where the table blocks a lane the items stop (the entry then serves
    nothing past it, which the goal test finds). ``content``: the first tile's lanes where the
    entry itself moves the host's items (a turn made a side-load)."""
    todo, seen = [(tile, lane)], set()
    stops = _shared_ends(goals)
    while todo:
        t, ln = todo.pop()
        if (t, ln) in seen:
            continue
        seen.add((t, ln))
        host = hosts[t]
        lanes = content if (content is not None and t == tile) else host.lanes
        if lanes[ln] not in (EMPTY, me):
            return False
        if host.ends or host.poison:
            # the finish, W11: the items would leave with another net's belt end, or a hand
            # here would take them into a machine that is no consumer of this net
            return False
        if t in met:
            g = goals[met[t]]
            have = list(lanes)
            have[ln] = me
            if isinstance(g, Fixed) and not lanes_ok(g.need, have[0], have[1], me):
                return False
            if isinstance(g, Tap) and me in g.reject:
                return False
        if t in stops:
            continue
        for u in host.next:
            nh = hosts[u]
            via = _hop_via(host, nh)
            if via is None:
                return False
            edges, _blocked = phys.moves(via, host.heading * 4, nh.heading * 4,
                                         "in" if nh.kind == "ug_in" else "out")
            for a, b, _r in edges:
                if _LI[a] == ln:
                    todo.append((u, _LI[b]))
    return True


def _down_bad(hosts, me, goals, met):
    """{(tile, lane)} of every host where ``_down_ok`` says no, in one pass over the hosts:
    a place fails where the walk from it reaches a place that fails by itself (a lane another
    id holds, another net's belt end or a poisoned pick, a met goal it would break, a step the
    table has no move for). ``_down_ok`` walked the chain from every tile and lane again, which
    on a long host was most of every leg's set-up (review, empirical[5])."""
    bad, back = [], {}
    stops = _shared_ends(goals)
    for t, host in hosts.items():
        for ln in (0, 1):
            lanes = host.lanes
            fail = lanes[ln] not in (EMPTY, me) or bool(host.ends or host.poison)
            if not fail and t in met:
                g = goals[met[t]]
                have = list(lanes)
                have[ln] = me
                fail = (isinstance(g, Fixed) and not lanes_ok(g.need, have[0], have[1], me)) \
                    or (isinstance(g, Tap) and me in g.reject)
            if not fail and t not in stops:
                for u in host.next:
                    nh = hosts[u]
                    via = _hop_via(host, nh)
                    if via is None:
                        fail = True
                        break
                    edges, _blocked = phys.moves(via, host.heading * 4, nh.heading * 4,
                                                 "in" if nh.kind == "ug_in" else "out")
                    for a, b, _r in edges:
                        if _LI[a] == ln:
                            back.setdefault((u, _LI[b]), []).append((t, ln))
            if fail:
                bad.append((t, ln))
    out = set()
    while bad:
        x = bad.pop()
        if x not in out:
            out.add(x)
            bad += back.get(x, ())
    return out


def _host_entries(hosts, me, goals, met, taken):
    """Entries into the hosts: {(tile, src heading): (hn, ex, via, ug, (L, R), down_ok bits,
    kind 1)} for every side of every host tile a belt may enter (an unfed empty belt turns; a
    curve is entered only where a second feed, which makes the host's own a side-load, leaves
    the host's items on the lane they are on)."""
    out = {}
    bad = _down_bad(hosts, me, goals, met)
    stops = _shared_ends(goals)
    for t, host in hosts.items():
        if t in taken or host.kind == "splitter":
            continue
        heads = [h for h, _ln in host.feeds]
        if any(_entry(host.kind, host.heading, h, heads) == "turn" for h in heads):
            # a curve is not entered: a second feed would make it a side-load and move the
            # host's own items. At a chain's end of the job's own nets that is the point
            # (``LaneTree.meet_end``): the entry from the other flank puts the host's items on
            # its lane alone (the table), and nothing downstream changes. A shared end
            # (F1, H1) is one too: the other net turned onto it with its items on its own lane,
            # and this net joins from the other flank or from behind, a T junction
            # TEST: F1 H1 tests/test_router_end_lanes.py (four tiles apart in a small box)
            shared = t in stops
            if host.kind != "belt" or len(host.feeds) != 1 or not shared and (
                    host.next or not all(v == EMPTY or 0 < v < FOREIGN for v in host.lanes)):
                continue
            fh, fl = host.feeds[0]
            for src in range(4):
                if src in (fh, (host.heading + 2) % 4) or src == host.heading and not shared:
                    continue
                via = host.via_of(src, [src])
                if via != "side" and not (shared and via == "straight"):
                    continue
                out_, lost = phys.fed("belt", host.heading * 4, [(fh * 4, _lane_sets(fl)),
                                                               (src * 4, _lane_sets((EMPTY, EMPTY)))])
                content = _ids({ln: frozenset(v) for ln, v in out_.items()})
                if lost or content is None or shared and any(
                        c != EMPTY and c != was for c, was in zip(content, host.lanes)):
                    continue
                ok = sum(1 << ln for ln in (0, 1)
                         if _down_ok(hosts, t, ln, me, goals, met, content))
                if ok:
                    out[(t, src)] = (host.heading, 0, _VIA[via], 1, content, ok, 1)
            continue
        ok = sum(1 << ln for ln in (0, 1) if (t, ln) not in bad)
        if not ok:
            continue
        for src in range(4):
            if src == (host.heading + 2) % 4:
                continue
            via = host.via_of(src, [src])
            if via is None:
                continue
            if via == "turn" and host.lanes != (EMPTY, EMPTY):
                continue        # fed by a hand or a drill: a turn would move its drop
            if via == "straight" and host.heading in heads:
                continue        # something is behind it already
            if via == "straight" and any(v not in (EMPTY, me) and not 0 < v < FOREIGN
                                         for v in host.lanes):
                # the finish, W11: never into a foreign root (the first belt of another
                # net's run, which a hand or a drill feeds): a side-load or nothing
                continue
            out[(t, src)] = (host.heading, 1 if host.kind == "ug_out" else 0, _VIA[via],
                             0 if host.kind == "ug_in" else 1, host.lanes, ok, 1)
    return out


def _hops(hosts):
    """{tile: [(next, via, hn, ug, ex, (L, R))]} the ride's steps along every chain."""
    out = {}
    for t, host in hosts.items():
        rows = []
        for u in host.next:
            nh = hosts[u]
            via = _hop_via(host, nh)
            if via is None:
                continue
            rows.append((u, _VIA[via], nh.heading, 0 if nh.kind == "ug_in" else 1,
                         1 if nh.kind == "ug_out" else 0, nh.lanes))
        out[t] = rows
    return out


def _own_taps(goals, driver):
    """The goal indexes a driver needs none of its items at: a Tap of its own machine."""
    if driver is None or driver[0] != "source":
        return frozenset()
    return frozenset(i for i, g in enumerate(goals) if isinstance(g, Tap) and g.name == driver[1])


def _tree_entries(tree, goals, skip=()):
    """Entries into the tree's own stem for a driver attaching: {(tile, src heading): (hn, ex,
    via, ug, (L, R), down_ok bits, kind 0)}; each lane's validity by a trial propagation, one
    per tile and lane, and none where nothing can break: the tree holds the net alone and every
    goal met takes it on either lane (a wide net)."""
    out = {}
    preds = tree.preds()
    me = tree.me
    simple = all(v in (EMPTY, me) for ln in tree.lanes.values() for v in ln) and all(
        (isinstance(goals[i], (Fixed, Way)) and all(n in (me, ANY, PENDING) for n in goals[i].need))
        or (isinstance(goals[i], Tap) and not goals[i].reject) for i in tree.sink_at.values())
    # 5.0: even then a lane is lost where a side-load onto an underground end blocks it (the
    # mall's mall_out: a driver entering the back of a drop root filled the lane lost there), so
    # the states upstream of such a side-load are tried like any other
    lossy = set()
    if simple:
        todo = [a for a, mv in tree.succ.items() if mv[0] == "side" and tree.carrier(mv[1]) != "belt"
                or mv[0] == "enter" and tree.moves[tree.enter_edges[(a, mv[1])][:4]][1] >= 0
                if mv[0] != "enter" or (a, mv[1]) in tree.enter_edges]
        while todo:
            s = todo.pop()
            if s not in lossy:
                lossy.add(s)
                todo += [p for _h, p in preds.get(s, ())]
    trials = {}
    lost = None
    shape = [None]

    def ok_on(s, src, ln):
        # 5.0: per feed side too (keyed by state and lane only, a safe entry from one side
        # vouched for a lossy one from the other: the mall's mall_out)
        key = (s, src, ln)
        if key not in trials:
            ln_in = [EMPTY, EMPTY]
            ln_in[ln] = me
            trial = tree.copy()
            # (every trial is a copy of the one tree, unchanged here: the shape the first
            # one's propagation read is every other one's, review, empirical[5])
            trials[key] = trial.propagate([(s, src, tuple(ln_in))], plan=shape[0]) \
                and trial.goals_ok(goals)
            shape[0] = trial.last_plan
        return trials[key]
    for s in tree.stem(skip):
        t = (s[0], s[1])
        kind = tree.carrier(s)
        hn = tree.out_heading(s) if kind == "belt" else s[2]
        heads = tree.feed_headings(s, preds)
        for src in range(4):
            if src == (hn + 2) % 4 or (src == hn and hn in heads):
                continue
            via = _entry(kind, hn, src, heads + [src])
            if via is None or (via == "turn" and t in tree.lent):
                continue
            if via == "turn" and tree.lanes.get(s, (EMPTY, EMPTY)) != (EMPTY, EMPTY) and \
                    not (simple and s not in lossy):
                # a belt nothing feeds but a hand's drop, entered from the side, becomes a
                # curve and the drop's lane moves with it (``drop_lane_at``). Where the tree
                # holds the net alone and every goal takes it on either lane that breaks
                # nothing (the finish, W5: a chest's second hand joins the first one's belt
                # by a turn into it; ``_attach`` propagates the curve); else no entry
                continue
            if simple and s in lossy and not tree.is_turn(s, preds):
                # (a curve's feed changes when a second one comes in: a trial says what then)
                # 5.0 step 2: a tree of the net alone breaks only where a lane is lost, which
                # one pass over the tree says for every state (``LaneTree.lost_lanes``), not a trial
                # propagation per state, side and lane (spm10's mall_out: 29k trials, 38 s)
                lost = lost if lost is not None else tree.lost_lanes(preds)
                edges, blocked = tree.moves[(_VIA[via], src, hn, 0 if kind == "ug_in" else 1)]
                ok = 0
                for a in (0, 1):            # the feed's lanes, as a trial's bits are
                    tos = [b for x, b in edges if x == a]
                    if a != blocked and tos and not any(lost.get(s, 0) >> b & 1 for b in tos):
                        ok |= 1 << a
            else:
                ok = 3 if simple and s not in lossy else \
                    sum(1 << ln for ln in (0, 1) if ok_on(s, src, ln))
            if ok:
                out[(t, src)] = (hn, s[3], _VIA[via], 0 if kind == "ug_in" else 1,
                                 tree.lanes.get(s, (EMPTY, EMPTY)), ok, 0)
    return out


# -- the leg: one A* --------------------------------------------------------------------------------
class _Spec:
    """What one leg searches over: the ground, the tree's own tiles, the hosts' entries and
    hops, the goals, the prices and the table."""

    def __init__(self, tree, hosts, goals, entries, hops, leaves, table, attach, no_turn=(),
                 tapped=None):
        self.tree, self.hosts, self.goals = tree, hosts, goals
        self.entries, self.hops, self.leaves, self.table = entries, hops, leaves, table
        self.me = tree.me
        self.no_turn = set(no_turn)      # start states whose belt heading the lanes depend on
        self.no_jump = set()             # start states that must stay plain belts (a stub's target)
        self.no_stub = False             # no stub this leg (a net that must keep both lanes)
        self.ug_side = False             # 5.0.2: side-loads into an underground entrance (UGSIDE)
        self.skip = frozenset()          # goals the driver attaching needs nothing at (_own_taps)
        self.straight = False            # a straight net (LaneJob.straight): no state turns
        # a forward leg never rides into a tile the net rides already (its items are there); a
        # driver attaching may (it joins the net's flow there)
        self.taken = set() if attach else tree.ride_tiles()
        # {goal index: tiles} where another net of the job already picks for that machine: a
        # belt there with the item aboard meets the tap with no inserter of its own
        self.tapped = {i: set(ts) for i, ts in (tapped or {}).items()}
        # {goal index: {hand: n}} the hands each machine has in the tree already
        self.have = {i: g.have(tree) for i, g in enumerate(goals) if isinstance(g, Tap)}
        self.far = True                  # this leg's taps may take long hands (``_far_rungs``)
        self.room = {}                   # {how: items/s} the starts a carry hop limits (``_leg_room``)
        self.hop = None                  # 5.2.1: a long hand's hop in the leg, its price (``HOP``)
        # the heuristic's price of a tile: with a host to ride, a ride's (else it over-estimates)
        # 5.0: and a tunnel's share of a tile (``ug / max_ug``), so the heuristic stays a lower
        # bound whatever ``route --cost`` sets: at belt=2 a yellow pair over 5 tiles is 1.2 a
        # tile, and a heuristic of 2 a tile made the A* greedy (redgreen at belt=2 placed iron as
        # 17 tunnels). At the default prices it is the belt's 1.0 as before
        k = tree.costs
        per = min(k["belt"], k["ug"] / max(1, int(k["max_ug"])))
        # the finish, W11 (kernel 0.5.6): the belt price with hosts too. A host's tiles are
        # somewhere the leg may head for (the heuristic's nearest of goals, entries and the
        # tiles beside a host), so no tile is cheaper than a belt until it is on one; the
        # ride price for every tile, as it was, made a search with hosts near enough a flood
        self.hscale = per
        # the tile ahead of a belt end is its consumer's own belt
        self.fronts = {_step(g.tile, g.edir) for g in goals if isinstance(g, Fixed)}
        # a Fixed (or Way) goal's need for this leg: the net's own lanes PENDING while drivers
        # remain
        self.needs = [(_pending(g.need, tree.me) if tree.pending else g.need)
                      if isinstance(g, (Fixed, Way)) or g.need is not None else None for g in goals]
        self.attach_tiles = ({t for t, owners in tree.tiles().items()
                              if any(isinstance(o, tuple) for o in owners)} | tree.ride_tiles()) \
            if attach else set()
        self.extra = set(tree.tiles()) | set(tree.reserved) | set(hosts) | set(leaves) \
            | set(tree.blocked_extra) | self.fronts
        self.tspans = tree.spans()
        #: {tile: the tile it is placed from} the tiles ahead of the tree's own open ends
        #: (``LaneTree.fronts``): a new belt there only as that end's own next step
        self.own_fronts = tree.fronts()
        self.k = tree.costs
        self.moves = tree.moves
        self.host_ok = {t: e[5] for (t, _s), e in entries.items() if e[6] == 1}
        #: the finish, W11: {goal index: host tiles} this net's own belts that stand behind a
        #: belt end of it (``Hosts.alias``): the net aboard there meets the end (kernel 0.5.10
        #: takes it too)
        self.alias = {}

    def merge(self, via, src, dst, ug, lanes, content):
        return _merge(self.moves, via, src, dst, ug, lanes, content, self.me)


def _tap_goal(sp, i, path6):
    """The tap goal test (both legs): -> the price of meeting goal ``i`` at the path's end, or
    None. On a tile another net's inserter already picks from for this machine, the item aboard
    is enough (one inserter picks both lanes: 0.0); else the hands the path's last tiles give
    (``Tap.pick``) with the lanes: the net's item on a lane of the last tile, nothing rejected
    there, the belt's front no host's tile. The price is what the option those hands belong to
    still costs (5.0 step 2.3: the leg weighs a long hand here against a short one a belt
    further), 0.0 for a tap with a plain count."""
    g = sp.goals[i]
    x, y, d, ex, L, R = path6[-1]
    if {L, R} & g.reject:
        return None
    if sp.needs[i] is not None:
        if not lanes_ok(sp.needs[i], L, R, sp.me):
            return None
    elif sp.me not in (L, R) and not sp.tree.pending:
        return None
    if (x, y) in sp.tapped.get(i, ()):
        return 0.0
    if (x, y) in g.no_pick:
        return None                     # (W11) the machine would take the host's other item
    front = (x + DX[d], y + DY[d])
    if front in sp.hosts and (x, y) not in sp.hosts:
        # (a belt of the net's own never ends pointing into a host; a hand that picks off a
        # host the net rides, the finish, W11, stands beside the host's own chain)
        return None
    if ex and sp.tree.grid.blocked(front):
        return None
    if _feeds_own(sp, path6, front):
        return None
    path4 = [p[:4] for p in path6]
    got = g.pick(path4, sp.tree, sp.have.get(i), far=sp.far or g.far_now())
    if got is None:
        return None
    if sp.hop is not None:
        held = _hop_tiles(path6)
        if held and {h[0] for h in got[0]} & set(held):
            return None                     # (5.2.1) a hand on a hop's hand or front tile
    k = _tail_from(path4, got[0])
    if k is not None:
        # the belt past the last pickup is a tail ``_attach`` takes up: the leg ends where that
        # hand picks, and that end is asked what the leg's own end is (the review of 5.0,
        # empirical[3]: placed without the tail, an end pointed into the tree's own belt)
        x, y, d, ex = path6[k][:4]
        front = (x + DX[d], y + DY[d])
        if (front in sp.hosts and (x, y) not in sp.hosts) or \
                (ex and sp.tree.grid.blocked(front)) or _feeds_own(sp, path6[:k + 1], front):
            return None
    return float(got[2])


def _tail_from(path4, hands):
    """The index in ``path4`` (a tap leg's states) of the state where the last of ``hands``
    (``Tap.pick``'s) picks, where the states after it are a tail of plain steps the hands do not
    use (a long hand reaches one further than the ring ``Tap.h`` asks); else None."""
    picked = [k for k, s in enumerate(path4)
              if any(_picks_at(q, name, (s[0], s[1])) for q, name, *_r in hands)]
    if not picked or picked[-1] == len(path4) - 1:
        return None
    k = picked[-1]
    if any(abs(a[0] - b[0]) + abs(a[1] - b[1]) != 1 for a, b in zip(path4[k:], path4[k + 1:])):
        return None
    return k


def _picks_at(q, name, tile):
    """Does the hand ``name`` on ``q`` (``Tap.hands_at``: its reach off, in a line) pick off
    ``tile``?"""
    r = armsmod.REACH.get(name, 1)
    dx, dy = q[0] - tile[0], q[1] - tile[1]
    return (dx == 0) != (dy == 0) and abs(dx + dy) == r


def _feeds_own(sp, path6, front):
    """Would a belt the leg ends with, at a tap, feed a carrier of the net's own that has no
    such move (review, sink-driver 3, the end's side of ``LaneTree.fronts``)? ``front`` is
    the tile the leg's last belt points at: a belt, an entrance or a splitter of the tree, or
    an earlier belt of this leg, that does not face it. The game runs the leaf's leftovers
    into that carrier (a loop, or a second side feed) and the tree's lanes know nothing of
    it. Not asked of a tap on a belt that stands (``_tap_standing``: its move is placed)."""
    x, y, d = path6[-1][:3]
    own = sp.tree.tiles()
    if (x, y) in own:
        return False
    back = (d + 2) % 4
    for o in own.get(front, ()):
        if o[0] == "ins":
            continue
        if o[0] == "splitter":
            if o[1][2] == d:
                return True                 # into the splitter's back: an input of its
            continue
        if o in sp.tree.under:
            continue
        kind = sp.tree.carrier(o)
        hd = sp.tree.out_heading(o) if kind == "belt" else o[2]
        if hd != back and not (kind == "ug_out" and hd == d):
            return True
    for j, p in enumerate(path6[:-1]):
        if (p[0], p[1]) == front:
            n = path6[j + 1]
            hd = _towards(p, n) if abs(n[0] - p[0]) + abs(n[1] - p[1]) == 1 else p[2]
            if hd != back:
                return True
    return False


def _leg_py(sp, starts, targets, limit):
    """One A* from ``starts`` [(state6, g0)] to the nearest of ``targets`` (goal indices), or
    into the tree (a tile of ``attach_tiles``: a driver attaching) -> ([(state6, the move that
    reached it)], goal index or -1, cost) or None. steiner._astar_py's discipline: heap (f, -g,
    state), strict improvement, moves in a fixed order, costs summed in order; the kernel
    mirrors it. A tap goal has a price (``_tap_goal``): met at no price it ends the leg like a
    belt end; at a price the hit goes on the heap as a terminal entry (f, -f, state, goal) and
    the leg ends when that is popped, so a dearer hand near by loses to a cheaper one a few
    belts on."""
    k, grid, me = sp.k, sp.tree.grid, sp.me
    extra, tspans, hops, entries, leaves = sp.extra, sp.tspans, sp.hops, sp.entries, sp.leaves
    # whether a hit was refused because its path ran over itself (``_tiles_apart``): the states
    # that path went through are closed, so "no leg" from these starts together does not say
    # that none of them has one (``_leg_clear``). The word of a search that found no leg
    sp.refused = False
    soft = getattr(grid, "soft", None) or None
    # (the finish, W12) what a tunnel pays per tile it passes under that another net's tunnel of
    # its axis covers this round (``unitroute.Soft.spans``)
    sspans = getattr(soft, "spans", None)
    if sspans is not None and not (sspans[0] or sspans[1]):
        sspans = None
    goals = sp.goals
    fixed_tiles = {goals[i].tile for i in range(len(goals)) if isinstance(goals[i], Fixed)}
    attach_tiles = sp.attach_tiles
    entry_tiles = sorted({t for (t, _s), e in entries.items() if e[6] == 0})
    # (kernel 0.5.6, the finish's W11) the tiles beside a host are somewhere to head for too
    host_h = sorted(hops)

    def blocked(t):
        return grid.blocked(t) or t in extra

    hscale, no_turn, no_jump, no_stub = sp.hscale, sp.no_turn, sp.no_jump, sp.no_stub
    straight = sp.straight
    # the tiles ahead of the tree's own open ends (review, sink-driver 3; kernel 0.5.9): a
    # belt there is fed by that end in the game, so a step places one only from the end itself
    # (its continuation, a move of the tree), and no stub's empty belt and no exit stands there
    fronts = sp.own_fronts

    def hh(x, y):
        best = INF
        for i in targets:
            v = goals[i].h(x, y)
            if v < best:
                best = v
        for t in entry_tiles:
            v = abs(x - t[0]) + abs(y - t[1])
            if v < best:
                best = v
        for t in host_h:
            v = abs(x - t[0]) + abs(y - t[1]) - 1
            if v < best:
                best = v if v > 0 else 0
        return float(best) * hscale if best < INF else 0.0

    heap, g, parent = [], {}, {}
    for st, g0 in starts:
        if g0 < g.get(st, INF):
            g[st] = g0
            parent[st] = None
            heapq.heappush(heap, (g0 + hh(st[0], st[1]), -g0, st, -1))
    done = set()
    refused_at = None
    jumps = range(2, int(k["max_ug"]) + 1)
    ug_open = bool(k.get("ug_open"))         # 4.0.17 route --cost: tunnels over open ground too
    late = k["belt"] * LATE if getattr(sp, "late", False) else 0.0

    def thin(L, R, tiles=1):
        """What ``tiles`` tiles with the net on one lane pay (``LaneJob.late``)."""
        return late * tiles if late and (L == me) != (R == me) else 0.0
    # 5.2.1: a long hand's hop over open ground too, where it is cheaper than the belts
    hop_open = sp.hop is not None and carry_open(k, 2)
    while heap:
        _f, ng, st, term = heapq.heappop(heap)
        gs = -ng
        if term >= 0:
            return _trace(parent, st), term, gs
        if st in done or gs > g.get(st, INF):
            continue
        done.add(st)
        if sp.refused and refused_at is None:
            refused_at = len(done)
        if len(done) > limit or (LEG_CUT and refused_at is not None
                                 and len(done) > refused_at + LEG_CUT):
            return None
        x, y, d, ex, L, R = st
        path = None
        if (x, y) in attach_tiles:
            if sp.ug_side and FOREIGN in (L, R):
                continue          # pass 38: a lane that goes no further stops before the tree
            # an attachment, as a goal: no two pieces of the leg on one tile (a drop root's leg
            # that loops back over its own first tile would place two belts there)
            path = _trace(parent, st)
            if _tiles_apart(path):
                return path, -1, gs
            sp.refused = True
            continue
        came = parent[st][1] if parent[st] is not None else -1
        for i in (targets if came != UGSIDE else ()):
            goal = goals[i]
            if isinstance(goal, Fixed):
                hit = (x, y) == goal.tile and d != (goal.edir + 2) % 4 and (not ex or d == goal.edir) \
                    and (came != STUB or d == goal.edir) and (not straight or d == goal.edir) and \
                    (lanes_ok(sp.needs[i], L, R, me) or _meet_hit(sp, goal, sp.needs[i], st, came))
                if not hit and came in (ENTER, RIDE) and (x, y) in sp.alias.get(i, ()):
                    hit = lanes_ok(sp.needs[i], L, R, me)
            elif isinstance(goal, Way):
                hit = (x, y) == goal.tile and (goal.edir < 0 or d == goal.edir) \
                    and lanes_ok(sp.needs[i], L, R, me)
            elif goal.h(x, y) > 0:
                hit = False
            else:
                path = path or _trace(parent, st)
                price = _tap_goal(sp, i, [p for p, _how in path])
                hit = price is not None
                if hit and price > 0.0:
                    if _tiles_apart(path):
                        heapq.heappush(heap, (gs + price, -(gs + price), st, i))
                    else:
                        sp.refused = True
                    hit = False
            if hit:
                path = path or _trace(parent, st)
                if _tiles_apart(path):
                    return path, i, gs
                sp.refused = True
        riding = (x, y) in hops
        if riding and hops[(x, y)]:
            for nt, via, hn, ug, nex, content in hops[(x, y)]:
                if nt in sp.taken:
                    continue
                lanes = sp.merge(via, d, hn, ug, (L, R), content)
                if lanes is None:
                    continue
                _push(heap, g, parent, (nt[0], nt[1], hn, nex, lanes[0], lanes[1]), st, RIDE,
                      gs + k["ride"] + thin(*lanes), hh)
            continue
        if riding:
            if L not in (EMPTY, me) or R not in (EMPTY, me):
                continue                            # passengers aboard: the ride ends here
            n = (x + DX[d], y + DY[d])
            if leaves.get(n) == (x, y):
                cost = gs + k["belt"]
                if soft:
                    cost += soft.get(n, 0.0)
                _push(heap, g, parent, (n[0], n[1], d, 0, L, R), st, LEAVE, cost, hh)
            continue
        if (x, y) in fixed_tiles and parent[st] is not None:
            continue   # nothing continues through a port's link tile
        # an exit runs straight on; so does a drop root (its lane hangs on its heading) and a
        # belt a stub side-loads (the stub behind it fixes which way it runs)
        fixed_heading = straight or ex or came in (STUB, UGSIDE, HOP) or st in no_turn
        for nd in range(4):
            if fixed_heading and nd != d:
                continue
            if nd == (d + 2) % 4:
                continue
            nx, ny = x + DX[nd], y + DY[nd]
            n = (nx, ny)
            ent = entries.get((n, nd))
            if came == UGSIDE:
                pass                     # an entrance fed from its side only tunnels on
            elif ent is not None:
                hn, nex, via, ug, content, ok, kind = ent
                lanes = sp.merge(via, nd, hn, ug, (L, R), content)
                # the entry's lanes (its ``ok`` bits) must take every lane the move lands the
                # net's items on
                if lanes is not None and all(ok >> b & 1 for b in
                                             _received(sp.moves, via, nd, hn, ug, (L, R), me)):
                    cost = gs + (0.0 if kind == 0 else k["ride"]) + thin(*lanes)
                    _push(heap, g, parent, (nx, ny, hn, nex, lanes[0], lanes[1]), st,
                          ATTACH if kind == 0 else ENTER, cost, hh)
            elif not blocked(n) and fronts.get(n, (x, y)) == (x, y):
                step = k["belt"] + (k["turn"] if nd != d else 0.0)
                cost = gs + step
                if soft:
                    cost += soft.get(n, 0.0)
                if late:
                    cost += thin(L, R)
                _push(heap, g, parent, (nx, ny, nd, 0, L, R), st, STEP, cost, hh)
                # a stub: the next belt across, with an empty belt behind it, so this one
                # side-loads it (both lanes onto the near lane)
                for hn in (() if no_stub else ((nd + 1) % 4, (nd + 3) % 4)):
                    b = (nx - DX[hn], ny - DY[hn])
                    if blocked(b) or b in fixed_tiles:
                        continue
                    if b in fronts:
                        continue
                    lanes = sp.merge(_VIA["side"], nd, hn, 1, (L, R), (EMPTY, EMPTY))
                    if lanes is None:
                        continue
                    cost = gs + 2 * k["belt"]
                    if soft:                   # one tile's price at a time, as the kernel adds
                        cost += soft.get(n, 0.0)   # them: (n + b) first is another float
                        cost += soft.get(b, 0.0)
                    _push(heap, g, parent, (nx, ny, hn, 0, lanes[0], lanes[1]), st, STUB, cost, hh)
                # 5.0.2: the next tile across an underground entrance fed from its side: only
                # the lane on its open side goes in (``ug_side``), so a lane of another net's
                # items stops here; it tunnels on (``UGSIDE``)
                for hn in (((nd + 1) % 4, (nd + 3) % 4) if sp.ug_side and not straight else ()):
                    if n in fixed_tiles or n in fronts:
                        continue
                    # the closed side stops the lane that is not the net's (it backs up at its
                    # own net's last end); the net's own lane must be the one that goes in
                    _e, shut = sp.tree.moves[(_VIA["ug_side"], nd, hn, 0)]
                    if shut < 0 or (L, R)[shut] != FOREIGN:
                        continue
                    feed = (EMPTY, R) if shut == 0 else (L, EMPTY)
                    lanes = sp.merge(_VIA["ug_side"], nd, hn, 0, feed, (EMPTY, EMPTY))
                    if lanes is None or FOREIGN in lanes:
                        continue
                    cost = gs + k["belt"] + k["ug"]
                    if soft:
                        cost += soft.get(n, 0.0)
                    _push(heap, g, parent, (nx, ny, hn, 0, lanes[0], lanes[1]), st, UGSIDE, cost,
                          hh)
            # a belt a stub side-loads stays a plain belt: an entrance side-loaded passes only
            # its open side's lane (the table), which is not what the stub was for
            if ex or nd != d or came in (STUB, HOP) or (st in no_jump and came != UGSIDE):
                continue
            seen_block = False
            first_blocked = blocked((x + DX[d], y + DY[d]))
            for j in jumps:
                mx, my = x + DX[d] * (j - 1), y + DY[d] * (j - 1)
                if (mx, my) in fixed_tiles:
                    break
                m_blocked = blocked((mx, my))
                if m_blocked:
                    seen_block = True
                tx, ty = x + DX[d] * j, y + DY[d] * j
                span = {(x + DX[d] * q, y + DY[d] * q) for q in range(j + 1)}
                if span & grid.spans[d % 2] or span & tspans[d % 2]:
                    break
                # a straight net's tunnel goes down on the tile before what it passes under and
                # comes up on the tile after, so every tile it can surface on stays for a hand
                # (the blue stack: one tunnel past a pole onto the end tile left its machine no
                # tile to pick from)
                if (seen_block or ug_open or came == UGSIDE) and not blocked((tx, ty)) and \
                        (tx, ty) not in fronts and \
                        (not straight or (m_blocked and first_blocked)):
                    cost = gs + k["ug"]
                    if soft:
                        cost += soft.get((tx, ty), 0.0)
                    if sspans is not None:
                        ss = sspans[d % 2]
                        for q in sorted(span):
                            cost += ss.get(q, 0.0)
                    if late:
                        cost += thin(L, R, j)
                    _push(heap, g, parent, (tx, ty, d, 1, L, R), st, JUMP, cost, hh)
        # 5.2.1: a long hand's hop (``HOP``): the belt here ends, its front stays empty, and a
        # long hand two tiles on carries the net over what lies between onto a new belt
        hop = sp.hop
        if hop is not None and not ex and came != UGSIDE and me in (L, R) \
                and L in (EMPTY, me) and R in (EMPTY, me):
            f = (x + DX[d], y + DY[d])
            if not blocked(f) and f not in fixed_tiles:
                for u in (d, (d + 1) % 4, (d + 3) % 4):
                    g1 = (x + DX[u], y + DY[u])
                    q = (x + 2 * DX[u], y + 2 * DY[u])
                    g3 = (x + 3 * DX[u], y + 3 * DY[u])
                    t = (x + 4 * DX[u], y + 4 * DY[u])
                    if not (hop_open or blocked(g1) or blocked(g3)):
                        continue                   # a hop crosses something, as a tunnel does
                    if blocked(q) or q in fixed_tiles or q in fronts or q in leaves:
                        continue
                    if blocked(t) or t in fixed_tiles or t in fronts or t in leaves:
                        continue
                    cost = gs + hop
                    if soft:
                        cost += soft.get(q, 0.0)
                        cost += soft.get(t, 0.0)
                    for h in range(4):
                        if h == (u + 2) % 4:
                            continue               # not back into the hand
                        lanes = [EMPTY, EMPTY]
                        lanes[_LI[phys.drop_lane(u * 4, h * 4)]] = me
                        _push(heap, g, parent, (t[0], t[1], h, 0, lanes[0], lanes[1]), st, HOP,
                              cost, hh)
    return None


def _meet_hit(sp, goal, need, st, came):
    """``LaneTree.meet_end`` in the leg: the state turns into a Fixed end holding the net on
    both lanes, ``need`` names another net of the job, a side-load from the free flank would
    put this net on its lane alone (the table), and nothing stands behind the end to feed it."""
    x, y, d, ex, L, R = st
    me = sp.me
    if came != STEP or d == goal.edir or ex or L != me or R != me:
        return False
    if not any(n not in (me, EMPTY, ANY, PENDING, FOREIGN) for n in need):
        return False
    got = sp.merge(_VIA["side"], d, goal.edir, 1, (L, R), (EMPTY, EMPTY))
    if got is None or not lanes_ok(need, got[0], got[1], me):
        return False
    flank = (x + DX[d], y + DY[d])
    behind = (x - DX[goal.edir], y - DY[goal.edir])
    grid = sp.tree.grid
    return not (grid.blocked(flank) or flank in sp.extra) and behind not in sp.hosts


def _tiles_apart(path):
    """No two pieces of ``path`` on one tile: its states' tiles and the stubs' (the empty belt
    behind a state a stub side-load reached)."""
    tiles = [(p[0], p[1]) for p, _how in path]
    tiles += [(p[0] - DX[p[2]], p[1] - DY[p[2]]) for p, how in path if how == STUB]
    for (a, _m), (b, how) in zip(path, path[1:]):
        if how == HOP:                     # its hand, and the tile ahead of the belt it picks
            tiles.append(((a[0] + b[0]) // 2, (a[1] + b[1]) // 2))
            tiles.append((a[0] + DX[a[2]], a[1] + DY[a[2]]))
    return len(set(tiles)) == len(tiles)


def _push(heap, g, parent, st, prev, how, cost, hh):
    if cost < g.get(st, INF):
        g[st] = cost
        parent[st] = (prev, how)
        heapq.heappush(heap, (cost + hh(st[0], st[1]), -cost, st, -1))


def _trace(parent, st):
    """[(state, how it was reached)] from the start (how -1) to ``st``."""
    out = []
    while True:
        p = parent[st]
        if p is None:
            out.append((st, -1))
            break
        out.append((st, p[1]))
        st = p[0]
    out.reverse()
    return out


# -- the native kernel (optional) -------------------------------------------------------------------
class KernelMismatch(RuntimeError):
    """The fkroute found is not the kernel ``KERNEL`` names."""


def native_on():
    """True when the leg runs in fkroute: its ``lane_astar`` with the physics taken and its
    version ``KERNEL`` exactly; False with FK_NATIVE=0 or no fkroute at all (the legs run in
    Python). Any other fkroute (an older one pip left on the path, one not rebuilt, a newer one
    from another tree) raises ``KernelMismatch`` naming the rebuild: the leg is mirrored step
    for step, so a kernel is right for one ``_leg_py`` only, and a quiet fall back to Python
    legs is a route ~3x slower that nothing reports."""
    if os.environ.get("FK_NATIVE", "1") == "0":
        return False
    n = steiner._native if steiner._native is not None else steiner._found
    if n is None:
        return False
    v = str(getattr(n, "__version__", "?"))
    if v != KERNEL or not hasattr(n, "lane_astar"):
        raise KernelMismatch(
            f"fkroute {v} found ({getattr(n, '__file__', '?')}), the lane search is written for "
            f"{KERNEL}: rebuild it with 'python tools/native_build.py' in this tree (or set "
            f"FK_NATIVE=0 to run every leg in Python)")
    return n.physics_ready()


#: the one fkroute version whose ``lane_astar`` mirrors ``_leg_py`` as it stands here (the
#: crate's version in native/fkroute/Cargo.toml: raise both together, and rebuild with
#: tools/native_build.py). 0.5.4 took a tap goal's price (5.0 step 2.3), 0.5.5 says that it
#: refused a hit whose path ran over itself (``_leg_clear``), 0.5.7 makes a jump pay the price
#: of a tunnel under another net's tunnel on its axis (the finish's W12: ``unitroute.Soft.spans``),
#: 0.5.8 (the finish's W16) is the same leg in the kernel that lost the tile-state searches,
#: 0.5.9 keeps a new belt off the tile ahead of the tree's own open ends (``fronts``),
#: 0.5.10 meets a belt end on a host tile of its ``alias`` (the finish's W17: no leg is left to
#: Python), 0.5.11 works the heuristic out once a tile (the same legs, faster), 0.5.12
#: gives up a leg ``LEG_CUT`` states after its first refused hit, and 0.5.13 keeps a state's
#: cost, parent and closed mark in one record and asks the leg's tile questions (blocked, an
#: entry, a host, a belt end, an attachment, a front) of one array over the grid's box (the
#: same legs, faster), and 0.5.14 takes the long hand's hop (``hop``: its price and drop lanes;
#: 5.2.1, ``HOP``).
#: tests/test_lane_parity.py holds the two legs together; any other version found is an error
#: (``native_on``)
KERNEL = "0.5.14"

#: The states a leg closes after its first refused hit (a path that ran over itself,
#: ``_tiles_apart``) before it gives up with the refusal (kernel 0.5.12; 0: on to the limit).
#: A refused hit closes the states its path went through, and the search went on to the limit
#: (60,000 states) where another path rarely came: on the corpus's chain-puchain those legs were
#: 1,135 of 4,903 and two thirds of the time in legs. ``_leg_clear`` then asks each start alone.
#: Swept on the corpus (route-only, 32 entries, paired): 300, 1000 and 2000 leave every entry's
#: result as it was and save 10-13% of its seconds
LEG_CUT = 1000


def _leg_native(sp, starts, targets, limit):
    ng = steiner._native_grid(sp.tree.grid, sp.tree.costs)
    if ng is None:
        return steiner._UNSUPPORTED
    goals = sp.goals
    sinks = []
    for i, gl in enumerate(goals):
        if isinstance(gl, Fixed):
            need = sp.needs[i]
            sinks.append((0, gl.tile[0], gl.tile[1], gl.edir, need[0], need[1]))
        elif isinstance(gl, Way):
            need = sp.needs[i]
            sinks.append((2, gl.tile[0], gl.tile[1], gl.edir, need[0], need[1]))
        else:
            x0, y0, x1, y1 = gl.rect
            sinks.append((1, x0, y0, x1, y1, 0))
    entries = [(t, s, e[0], e[1], e[2], e[3], e[4][0], e[4][1], e[5], e[6])
               for (t, s), e in sp.entries.items()]
    hops = [(t, u, via, hn, ug, ex, ln[0], ln[1]) for t, rows in sp.hops.items()
            for u, via, hn, ug, ex, ln in rows]
    leaves = list(sp.leaves.items())
    k = sp.k

    def tap_goal(i, path):
        return _tap_goal(sp, i, [tuple(p) for p in path])
    # ``straight`` only where set: a kernel older than 0.5.3 has no such argument, raises
    # TypeError, and the leg runs in Python (``_leg``)
    more = {"straight": True} if sp.straight else {}
    if sp.hop is not None:
        # 0.5.14: the long hand's hop, its price and the lane its drop fills by (u, heading):
        # u * 4 + heading -> 0 L, 1 R, -1 back into the hand
        more["hop"] = (float(sp.hop), [
            -1 if h == (u + 2) % 4 else _LI[phys.drop_lane(u * 4, h * 4)]
            for u in range(4) for h in range(4)], carry_open(k, 2))
    got = steiner._native.lane_astar(
        ng, list(sp.extra), list(sp.tspans[0]), list(sp.tspans[1]), list(starts), entries,
        sorted(sp.hops), hops, leaves, sinks, list(targets), sorted(sp.attach_tiles),
        sorted(sp.no_turn), sorted(sp.no_jump), sorted(sp.taken), int(sp.me),
        (float(k["belt"]), float(k["turn"]), float(k["ug"]), float(k["ride"]), int(k["max_ug"]),
         float(sp.hscale)), int(limit), bool(sp.no_stub), tap_goal,
        fronts=sorted(sp.own_fronts.items()),
        alias=sorted((i, sorted(ts)) for i, ts in sp.alias.items() if ts), cut=LEG_CUT, **more)
    # 0.5.5: no leg, with a hit refused on the way, is an empty path with goal -2
    sp.refused = False
    if got is None:
        return None
    path, i, gs = got
    if i == -2:
        sp.refused = True
        return None
    return [(tuple(p), how) for p, how in path], i, gs


def _on_front(sp, st, how):
    """Does the start ``st`` (``how``) place a belt, an underground end or a splitter's half on
    the tile ahead of an open end of the tree (``LaneTree.fronts``)? The game would feed it
    from that end, and the tree has no such move (review, sink-driver 3). A leaf's own start
    places nothing, and the belt ahead of a splitter's free output is that output's own."""
    fronts = getattr(sp, "own_fronts", None)
    if not fronts or not how or how[0] not in ("drop", "mine", "carry", "drop_under", "split",
                                               "split_end", "out"):
        return False
    t = (st[0], st[1])
    if how[0] == "out":
        return fronts.get(t, t) != steiner.split_tiles(how[1], sp.tree.succ[how[1]][1])[how[2]]
    if how[0] == "drop_under":
        return t in fronts or tuple(how[5]) in fronts
    if how[0] == "split":
        return t in fronts or steiner.split_tiles(how[1], how[2])[1] in fronts
    return t in fronts


def _hows(rows):
    """{start state: how} of start rows [(state6, g0, how)]: where two rows give one state
    (two hands of one reach on one tile: the state names the tile, the heading and the lanes,
    not the hand; two hands' tiles that drop onto one belt of the tree on one lane), the row
    the leg is searched at: the cheapest, and of equals the last, as the rows come. The leg
    keeps the lowest g0 of a state (``_leg_py``), so the start placed is the start priced: a
    dict by state alone kept the last row whatever its price, the hand that sorts last by
    name (or the hand on a tile another net holds this round) at the other's price."""
    out, best = {}, {}
    for st, g0, how in rows:
        if st not in out or g0 <= best[st]:
            out[st], best[st] = how, g0
    return out


#: The states a leg may close where the player states no bound (``Options.work``), and for each tile
#: between its nearest start and target where that comes to more: at 60,000 flat a trunk of some
#: seven hundred tiles through broken ground "could not reach" an end that a way led to.
WORK, WORK_PER_TILE = 60000, 400


def span_work(limit, tiles):
    """The bound of a search over ``tiles``: the router's own grows with them, a stated one stands."""
    return max(limit, int(WORK_PER_TILE * tiles)) if limit == WORK else limit


def _leg_tiles(starts, goals, targets):
    """The tiles between the nearest start and the farthest target (each by its nearest start)."""
    at = [(st[0], st[1]) for st, _g in starts]
    far = 0
    for i in targets:
        g = goals[i]
        x0, y0, x1, y1 = g.rect if isinstance(g, Tap) else (*g.tile, *g.tile)
        far = max(far, min((max(x0 - x, 0, x - x1) + max(y0 - y, 0, y - y1) for x, y in at), default=0))
    return far


def _leg_clear(sp, starts, hows, targets, limit=60000):
    """``_leg``, refusing a path that runs over its own start's inserter (a drop's hand tile is
    not placed until the leg is: the mall's mall_out looped back over it, a belt and an inserter
    on one tile). Such a start is dropped and the leg searched again; the kernel and Python
    return the same path, so they drop the same starts. The same for a splitter cut into the
    tree (``_tree_starts``): its half beside the belt is not placed until the leg is either, and a
    leg out of it that turns back over that half placed a belt and a splitter on one tile
    (redgreen's iron once template frames were ground)."""
    limit = span_work(limit, _leg_tiles(starts, sp.goals, targets) if limit == WORK else 0)
    starts = [s for s in starts if not _on_front(sp, s[0], hows.get(s[0]))]

    def over(got):
        """Whether the leg ``got`` runs over what its own start holds."""
        path = got[0]
        how = hows.get(path[0][0], ())
        held = None
        also = None
        if how and how[0] in ("drop", "drop_attach", "drop_host", "drop_under"):
            held = tuple(how[1])
            if how[0] == "drop_under":
                also = tuple(how[5])       # its entrance is not placed until the leg is either
        elif how and how[0] == "carry":
            held = tuple(how[2])
        elif how and how[0] == "split":
            held = steiner.split_tiles(how[1], how[2])[1]
        if held is not None:
            tiles = {(p[0], p[1]) for p, _m in path}
            tiles |= {(p[0] - DX[p[2]], p[1] - DY[p[2]]) for p, m in path if m == STUB}
            # a tap met on the way may pick from that hand's tile too, which the leg could not
            # see taken (bench mall_cell's cue: ki's tap "met" with no inserter placed)
            goal = sp.goals[got[1]] if got[1] >= 0 else None
            picked = goal.pick([p[:4] for p, _m in path], sp.tree, sp.have.get(got[1]),
                               far=sp.far or goal.far_now()) if isinstance(goal, Tap) else None
            return held in tiles or also in tiles or \
                bool(picked and {held, also} & {g[0] for g in picked[0]})
        return False

    while starts:
        got = _leg(sp, starts, targets, limit)
        if got is None:
            break
        if not over(got):
            return got
        starts = [s for s in starts if s[0] != got[0][0][0]]
    if not starts or not sp.refused:
        return None                              # no leg was refused: no leg
    # 5.0 integ: the search from every start at once found no leg and refused one on the way
    # (``sp.refused``, kernel 0.5.5). That does not say that no start has a leg. A leg is
    # refused at its end when it runs over itself (``_tiles_apart``), and by then the states
    # it went through are closed to every other start: one start's cheap loop hides another's
    # clean leg (redgreen's gear kept off a box, its cable net standing: the legs out of the
    # west halves looped back over themselves through the row of assemblers, and the east
    # half's leg went the same way after them). Each start on its own, the cheapest leg
    # kept; the first of equals, in the starts' order. (Asked whenever the search found none,
    # refused or not, it cost a whole search a start where there was none to find: bench
    # sink_bound 0.3 -> 1.8 s, corridor_bound 0.9 -> 2.0 s.)
    # Each start on its own steps back onto its own tile no more (review, balancers): a leg
    # that does is refused at its end anyway, and its loop closed the states a clean leg
    # needed (a ribbon's loose belt from its tail, one start, turned back over its first
    # tile on the way to a tunnel under it, and the clean way round was never popped). The
    # tile is shut to steps and tunnel exits only; a tunnel still passes under it.
    best = None
    # 5.2.1: the carry hands' starts are asked together, once, after the others one by one
    # (each is a root of its own, a tile apart from the tree: one search for each of them was
    # most of the legs a dense unit's refusals cost)
    carry = [x for x in starts if (hows.get(x[0]) or ("",))[0] == "carry"]
    rest = [x for x in starts if (hows.get(x[0]) or ("",))[0] != "carry"]
    for one in [[x] for x in rest] + ([carry] if carry else []):
        tile = (one[0][0][0], one[0][0][1])
        shut = len(one) == 1 and tile not in sp.extra
        if shut:
            sp.extra.add(tile)
        try:
            got = _leg(sp, one, targets, limit)
        finally:
            if shut:
                sp.extra.discard(tile)
        if got is not None and not over(got) and (best is None or got[2] < best[2] - 1e-9):
            best = got
    return best


def _leg(sp, starts, targets, limit=60000):
    mode = os.environ.get("FK_NATIVE", "1")
    if native_on() and not sp.ug_side and not getattr(sp, "late", False):
        try:
            got = _leg_native(sp, starts, targets, limit)
        except (TypeError, OverflowError):
            got = steiner._UNSUPPORTED
        if got is not steiner._UNSUPPORTED:
            if mode == "check":
                said = sp.refused
                py = _leg_py(sp, starts, targets, limit)
                # (``refused`` is the word of a search that found no leg)
                if py != got or (got is None and sp.refused != said):
                    raise AssertionError(f"fkroute.lane_astar differs from _leg_py: {got!r} "
                                         f"(refused {said}) != {py!r} (refused {sp.refused})")
            return got
    return _leg_py(sp, starts, targets, limit)


# -- starts and attaching ------------------------------------------------------------------------------
def _ring(rect, r):
    """[(q, g)] the tiles ``r`` away round ``rect`` with the heading g from q into it."""
    x0, y0, x1, y1 = rect
    out = []
    for g in range(4):
        for p in [(x, y) for x in range(x0, x1) for y in range(y0, y1)]:
            q = (p[0] - DX[g] * r, p[1] - DY[g] * r)
            if not (x0 <= q[0] < x1 and y0 <= q[1] < y1) and (q, g) not in out:
                out.append((q, g))
    return out


def _mine_starts(tree, sp, key, rect, mine):
    """The start states of a driver machine that drops on a tile itself (``LaneJob.mines``:
    a drill): a new belt on its drop tile, any heading but into the machine (``mine``); the
    tile on the tree's stem (``mine_attach``) or on a host (``mine_host``), at once an
    attachment; the lane the table's ``mine_lane`` gives. No inserter and no choice of tile.
    -> [(state6, g0, how)], how = (kind, None, None, m, key, tile[, lane])."""
    k, me = tree.costs, tree.me
    t, m = mine[0], mine[1]
    own = [s for s in tree.tiles().get(t, ()) if len(s) == 4 and not isinstance(s[0], str)]
    if own:
        s = own[0]
        stem = (set(tree.own()) if sp.straight else tree.stem(sp.skip)) if sp.attach_tiles \
            else set()
        if s not in stem:
            return []
        li = _LI[tree.mine_lane_at(s, m)]
        if tree.lanes.get(s, (EMPTY, EMPTY))[li] not in (EMPTY, me):
            return []
        trial = tree.copy()
        trial.mines.append((key, t, m))
        if not (trial.propagate() and trial.goals_ok(sp.goals)):
            return []
        new = trial.lanes[s]
        return [((s[0], s[1], s[2], s[3], new[0], new[1]), 0.0,
                 ("mine_attach", None, None, m, key, t, li))]
    if any(o[0] in ("ins", "splitter") for o in tree.tiles().get(t, ())):
        return []
    host = sp.hosts.get(t)
    if host is not None:
        if host.kind == "splitter" or t not in sp.host_ok:
            return []
        li = _LI[phys.mine_lane(m * 4, host.heading * 4)]
        if host.lanes[li] not in (EMPTY, me) or not sp.host_ok[t] >> li & 1:
            return []
        new = list(host.lanes)
        new[li] = me
        ex = 1 if host.kind == "ug_out" else 0
        return [((t[0], t[1], host.heading, ex, new[0], new[1]), k["ride"],
                 ("mine_host", None, None, m, key, t, li))]
    if tree.grid.blocked(t) or t in sp.extra:
        return []
    out = []
    for h in range(4):
        if _inside((t[0] + DX[h], t[1] + DY[h]), rect):
            continue                       # a belt does not run into the machine
        lanes = [EMPTY, EMPTY]
        lanes[_LI[phys.mine_lane(m * 4, h * 4)]] = me
        out.append(((t[0], t[1], h, 0, lanes[0], lanes[1]), k["belt"] + tree.soft_at(t),
                    ("mine", None, None, m, key, t)))
    return out


def _under_starts(tree, sp, key, rect, inserters, prices):
    """The first drop of a source as a tunnel under it (``LaneJob.under``): a hand on a free
    tile beside the machine drops onto an underground entrance that heads back under the hand
    and the machine, and the exit comes up two tiles past the machine's far side, where a
    short hand on that side drops. The start is the exit (it runs straight on, as every exit),
    the entrance its root. Only where the far hand's tile is free too and the tunnel is within
    an underground's reach and crosses no other on its axis.
    -> [(state6, g0, ("drop_under", q, name, g, key, entrance tile, exit tile))]."""
    k, me = tree.costs, tree.me
    x0, y0, x1, y1 = rect
    spans, tspans = tree.grid.spans, tree.spans()
    out = []
    for name in inserters:
        r = armsmod.REACH.get(name, 1)
        hand = prices[name] if prices is not None else k["long_tap"] if r == 2 else k["hand"]
        for q, g in _ring(rect, r):
            if not tree.free(q) or q in sp.hosts or q in sp.leaves:
                continue
            t = (q[0] - DX[g] * r, q[1] - DY[g] * r)
            if not tree.free(t) or t in sp.extra or t in sp.hosts:
                continue
            # the far side: the last tile of the machine on the hand's line, then a short
            # hand's tile and the tile it drops onto
            far = q
            while not _inside(far, rect):
                far = (far[0] + DX[g], far[1] + DY[g])
            while _inside((far[0] + DX[g], far[1] + DY[g]), rect):
                far = (far[0] + DX[g], far[1] + DY[g])
            q2 = (far[0] + DX[g], far[1] + DY[g])
            e = (q2[0] + DX[g], q2[1] + DY[g])
            j = abs(e[0] - t[0]) + abs(e[1] - t[1])
            if j > int(k["max_ug"]) or not tree.free(q2) or q2 in sp.hosts or q2 in sp.leaves \
                    or not tree.free(e) or e in sp.extra or e in sp.hosts:
                continue
            span = {(t[0] + DX[g] * n, t[1] + DY[g] * n) for n in range(j + 1)}
            if span & spans[g % 2] or span & tspans[g % 2]:
                continue
            lanes = [EMPTY, EMPTY]
            lanes[_LI[phys.drop_lane(((g + 2) % 4) * 4, g * 4)]] = me
            out.append(((e[0], e[1], g, 1, lanes[0], lanes[1]),
                        hand + k["ug"] + tree.soft_at(q, t, q2, e),
                        ("drop_under", q, name, g, key, t, e)))
    return out


def _turned_at(tree, tile, hn):
    """Would a lone underground exit at ``tile`` heading ``hn`` (a lane stop, pass 38) be linked
    by the game with another underground end (pass 40, F1, H1)? The game pairs an end with the
    first end of its name on its axis along its tunnel side within its reach, and links two
    exits whose tunnels meet by turning one round (``connect._pair_undergrounds``); an entrance
    pointing at it would take it from its own exit. The exit's tier is chosen after the search,
    so the cautious reading: any end, of any tier, on the line behind it within the longest
    jump, whose tunnel faces it (an exit heading back, an entrance heading ``hn``). Where the
    grid holds no ends (spans handed in without them), any underground tile on that line."""
    # TEST: F1 tests/test_router_p40_lone_exits.py no lone exit is placed back to back with
    #       another lone exit within reach
    spans = tree.grid.spans
    ends = getattr(spans, "ends", None)
    back = (hn + 2) % 4
    for q in range(1, int(tree.costs["max_ug"]) + 1):
        t = (tile[0] + DX[back] * q, tile[1] + DY[back] * q)
        if ends is None:
            if t in spans[hn % 2]:
                return True
            continue
        got = ends.get(t)
        if got is None or got[1] % 2 != hn % 2:
            continue
        _name, h2, ug = got
        side = {(h2 + 2) % 4} if ug == "out" else {h2} if ug == "in" else {h2, (h2 + 2) % 4}
        if hn in side:                          # its tunnel runs back toward the tile
            return True
    return False


def _driver_starts(tree, sp, driver, inserters=("inserter", "long-handed-inserter"),
                   prices=None, mine=None, under=False):
    """The start states of a driver not yet in the tree: a belt end ``("start", tile, h, (L,
    R))`` as it stands, or a machine ``("source", key, rect)``: an inserter on a free tile beside
    it dropping onto a new belt (any heading, the lane the table gives) or onto a belt of the tree
    or a host (the lane by drop_lane or turn_drop_lane; at once an attachment). ``prices``
    {hand name: price} a machine's hand options price each hand (``Put.offers``); else the
    table's ``hand`` and ``long_tap``. A hand, and the new belt it drops onto, on a tile another
    net holds this negotiation round pays that tile's soft price in its start cost (the finish,
    W10; the reserve ``leave`` is gone); one more hand of a machine that has a drop in the tree
    does not stand on a tile that costs as much as the hand itself (``Tap.pick``'s rule).
    ``mine`` (``LaneJob.mines``' row): the machine drops on a tile itself (``_mine_starts``);
    one a hand may empty instead (a recycler) gets the hands' starts where its tile gives none.
    -> [(state6, g0, how)]."""
    k, me = tree.costs, tree.me
    out = []
    if driver[0] == "start":
        _k, tile, h, lanes = driver
        out.append(((tile[0], tile[1], h, 0, lanes[0], lanes[1]), 0.0, ("start", tile, h, lanes)))
        if sp.ug_side and FOREIGN in lanes and not sp.straight:
            # pass 38 (F1, J1): the start tile itself an underground exit with nothing behind
            # it, fed from its side: the lane on its closed (upstream) side stops there, the
            # net's own goes on, onto the near lane (measured on 2.1.27,
            # tools/measurements/lanes/ugside). One piece where the belt would stand
            for hn in ((h + 1) % 4, (h + 3) % 4):
                edges, shut = sp.tree.moves[(_VIA["ug_side"], h, hn, 1)]
                if shut < 0 or lanes[shut] != FOREIGN or not edges:
                    continue
                if _turned_at(tree, tile, hn):
                    continue                    # pass 40: the game would link it and turn one
                feed = (EMPTY, lanes[1]) if shut == 0 else (lanes[0], EMPTY)
                got = sp.merge(_VIA["ug_side"], h, hn, 1, feed, (EMPTY, EMPTY))
                if got is None or FOREIGN in got:
                    continue
                # the root holds the feed as it comes in (heading ``h``, both lanes): the
                # exit's side-load is what blocks the other lane (``propagate``)
                out.append(((tile[0], tile[1], hn, 1, got[0], got[1]), k["ug"] / 2.0,
                            ("start", tile, h, lanes)))
        return out
    _k, key, rect = driver
    if mine is not None:
        if any(mn[0] == key for mn in tree.mines):
            return []                      # it drops on its one tile already
        if not (mine[2] and _drops_of(tree, key)):
            out = _mine_starts(tree, sp, key, rect, mine)
            if out or not mine[2]:
                return out
    preds = tree.preds()
    # a straight net's machines hand onto its one belt wherever it passes them (a stack cell's
    # through belt: 2.0.48's straight belt, which the judge takes as it stands)
    stem = (set(tree.own()) if sp.straight else tree.stem(sp.skip, rides=True)) \
        if sp.attach_tiles else set()
    # exp10 (IronStart's gear makers along the plate trunk): a stretch of a host the tree rides
    # already takes a hand's drop onto the tree's lane there, as its own belt does; the second
    # gear maker found no such move (the ridden tiles are no host entry any more) and was placed
    # a tunnel round to a side-load below the first
    ridden = {}
    if sp.attach_tiles and not sp.straight:
        for s in tree.rides:
            ridden.setdefault((s[0], s[1]), []).append(s)
    more = bool(_drops_of(tree, key))
    if under and not more:
        out = _under_starts(tree, sp, key, rect, inserters, prices)
        if out:
            return out
    for name in inserters:
        r = 2 if name == "long-handed-inserter" else 1
        hand = k["long_tap"] if r == 2 else k["hand"]
        if prices is not None:
            hand = prices[name]
        for q, g in _ring(rect, r):
            if not tree.free(q) or q in sp.hosts or q in sp.leaves:
                continue
            if more and tree.soft_at(q) >= hand:
                continue
            t = (q[0] - DX[g] * r, q[1] - DY[g] * r)
            ddir = (g + 2) % 4
            hand_q = hand + tree.soft_at(q)
            own = [s for s in tree.tiles().get(t, ()) if isinstance(s, tuple)] \
                or ridden.get(t, [])
            if own:
                s = own[0]
                if s not in stem:
                    continue
                li = _LI[tree.drop_lane_at(s, q, preds)]
                if tree.lanes.get(s, (EMPTY, EMPTY))[li] not in (EMPTY, me):
                    continue
                trial = tree.copy()
                trial.drops.append((q, name, g, key, t))
                trial.touch()
                if not (trial.propagate() and trial.goals_ok(sp.goals)):
                    continue
                new = trial.lanes[s]
                out.append(((s[0], s[1], s[2], s[3], new[0], new[1]), hand_q,
                            ("drop_attach", q, name, g, key, t, li)))
                continue
            host = sp.hosts.get(t)
            if host is not None:
                if host.kind == "splitter" or t not in sp.host_ok:
                    continue
                li = _LI[phys.drop_lane(ddir * 4, host.heading * 4)]
                if host.lanes[li] not in (EMPTY, me) or not sp.host_ok[t] >> li & 1:
                    continue
                new = list(host.lanes)
                new[li] = me
                ex = 1 if host.kind == "ug_out" else 0
                out.append(((t[0], t[1], host.heading, ex, new[0], new[1]), hand_q + k["ride"],
                            ("drop_host", q, name, g, key, t, li)))
                continue
            if tree.grid.blocked(t) or t in sp.extra:
                continue
            for h in range(4):
                if (t[0] + DX[h], t[1] + DY[h]) == q:
                    continue
                li = _LI[phys.drop_lane(ddir * 4, h * 4)]
                lanes = [EMPTY, EMPTY]
                lanes[li] = me
                out.append(((t[0], t[1], h, 0, lanes[0], lanes[1]),
                            hand_q + k["belt"] + tree.soft_at(t),
                            ("drop", q, name, g, key, t)))
    return out


def carry_on(costs):
    """True where the carry hop is priced (``route --cost carry=N``): only then is it a move."""
    return costs.get("carry") is not None


def _goal_need(job, i):
    """What goal ``i`` takes of the net for a carry hop's room, items/s: a machine the flow
    the design asks there, a belt end the net's flow; INF where none is known (5.2.1: with
    the move on by default, an unknown take counted as 0 put one hand in front of a sink
    chest that takes a share of a full belt)."""
    g = job.goals[i]
    if isinstance(g, Tap):
        return float(g.flow) if g.flow is not None else INF
    return float(job.flow) if job.flow else INF


def _carry_room(tree, job, skip=None):
    """{own state: items/s} what the carry hops upstream of each state still have room to pass
    (INF where none is upstream): a hop is one hand at ``carry_rate``, and the goals met below
    it take their needs (``_goal_need``). A leg to a goal starts only where the room is at
    least what that goal takes (steiner's rule for its carry groups: no branch below one with
    no room). ``skip``: a goal whose need is not counted (``_fill``: the machine a leg brings
    one more hand; its whole need is asked of the start instead)."""
    carried = tree.carried()
    if not carried:
        return {}
    rates = _root_rates(tree)
    at = {}
    for s, i in list(tree.sink_at.items()) + [(s, i) for i, s in tree.also.items()]:
        if i != skip:
            at[s] = at.get(s, 0.0) + _goal_need(job, i)
    dem = {}

    def below(s):
        for q, down in _from_ends(tree.succ, carried, s, dem):  # (a loop is no tree: cut once)
            dem[q] = at.get(q, 0.0) + sum(dem.get(c, 0.0) for c in down)
        return dem[s]
    room = {}
    todo = [(r, INF) for r, (_i, how) in tree.roots.items() if how[0] != "carry"]
    while todo:
        s, left = todo.pop()
        if s in room:
            continue
        room[s] = left
        mv = tree.succ.get(s)
        todo += [(c, left) for c in (_children(mv) if mv else ()) if c is not None]
        todo += [(c, min(left, rates.get(c, 0.0) - below(c))) for c in carried.get(s, ())]
    return room


def _end_need(job, i):
    """What belt end ``i`` asks, items/s; 0.0 where it is not worked out, or for a machine."""
    g = job.goals[i]
    return job.end_flow.get(g.tile, 0.0) if isinstance(g, Fixed) else 0.0


def _downstream(tree):
    """The tree's states, each before every state its items flow on to (a side-loaded belt comes
    after the stub behind it and after the belt that side-loads it)."""
    out, seen = [], set()
    for root in tree.roots:
        stack = [(root, False)]
        while stack:
            s, done = stack.pop()
            if done:
                out.append(s)
            elif s not in seen:
                seen.add(s)
                stack.append((s, True))
                mv = tree.succ.get(s)
                stack += [(c, False) for c in (_children(mv) if mv else ()) if c not in seen]
    return out[::-1]


def _lane_loads(tree, job):
    """[(own state, items/s the belt ends below it ask, items/s its lanes carry)], each before
    what it flows on to; [] for a net of one belt end, or one whose ends ask nothing known. A
    state holds the net on one lane or on both, ``job.cap`` each (a stub's empty belt carries
    nothing on to what it stands behind: INF)."""
    if not job.cap or sum(1 for r in job.end_flow.values() if r > 0) < 2:
        return []
    at = {}
    for s, i in list(tree.sink_at.items()) + [(s, i) for i, s in tree.also.items()]:
        at[s] = at.get(s, 0.0) + _end_need(job, i)
    below, out = {}, []
    for s in reversed(_downstream(tree)):
        mv = tree.succ.get(s)
        below[s] = at.get(s, 0.0) + sum(below.get(c, 0.0) for c in (_children(mv) if mv else ()))
        lanes = sum(1 for n in tree.lanes.get(s, ()) if n == tree.me)
        out.append((s, below[s], lanes * job.cap if lanes else INF))
    return out[::-1]


def _lane_room(tree, job):
    """{own state: items/s} what the net's lanes at each state and above it still carry (N2,
    F1): what they hold less what the belt ends below ask (``_lane_loads``); a state has the
    least room of all above it. An ore belt of 15/s that a side-load has put onto one lane has
    none left for a second furnace belt: the branch to it is cut in above the side-load, where
    both lanes are full."""
    # TEST: N2 F1 tests/test_router_end_lanes.py (both belts take the ore on the same lane)
    room = {}
    for s, below, holds in _lane_loads(tree, job):
        room[s] = min(room.get(s, INF), holds - below)
        mv = tree.succ.get(s)
        for c in (_children(mv) if mv else ()):
            room[c] = min(room.get(c, INF), room[s])
    return room


def lane_lack(tree, job):
    """The most any lane of the tree is asked above what it carries, items/s (0.0: none)."""
    lack = max([below - holds for _s, below, holds in _lane_loads(tree, job)] or [0.0])
    return lack if lack > 1e-6 else 0.0


def _leg_room(sp, starts, hows, targets, limit, job):
    """``_leg_clear`` with the carry hop's room asked per target (review, sink-driver 2). A
    start below a hop, and a hop's own start, has room for so many items/s (``sp.room``, from
    ``_tree_starts``); a leg from it may end only at a goal that takes no more
    (``_goal_need``). The starts are searched in groups, each with the targets its room
    passes (the starts with no hop above them: every target), and the cheapest leg is kept,
    the first of equals. Asked once with the least need of the targets, as it was, one small
    machine anywhere in the net opened the hop for every leg, and a belt end that takes the
    net's whole flow was fed through one hand with nothing said. No hop in the tree and none
    offered: one search, as before.

    The lanes' room (``_lane_room``) is asked the same way, of the belt ends. Where no start has
    it the leg goes from any (the net is placed, and the judge says what it is short of)."""
    try:
        sp.late = job.late
        over = _lane_room(sp.tree, job)
        sp.lane_room = {how: over[how[1]] for how in hows.values()
                        if len(how) > 1 and how[1] in over}
        if sp.lane_room:
            got = _leg_room_(sp, starts, hows, targets, limit, job)
            if got is not None:
                return got
            sp.lane_room = {}
        return _leg_room_(sp, starts, hows, targets, limit, job)
    finally:
        sp.hop = None


def _leg_room_(sp, starts, hows, targets, limit, job):
    room, lane_room = getattr(sp, "room", None) or {}, sp.lane_room

    def fits(i, how):
        return _goal_need(job, i) <= room.get(how, INF) + 1e-9 \
            and _end_need(job, i) <= lane_room.get(how, INF) + 1e-6
    if not room and not lane_room:
        sp.hop = _hop_for(sp, job, targets)
        return _leg_clear(sp, starts, hows, targets, limit)
    groups = {}
    for st, g0 in starts:
        how = hows.get(st)
        ok = tuple(i for i in targets if fits(i, how))
        if ok:
            groups.setdefault(ok, []).append((st, g0))
    if len(groups) > 1:
        # 5.2.1 (the hands on by default, so most legs have starts with room): every start
        # at once first. Where that leg's start has room for the goal it ends at, it is the
        # cheapest leg any group could find, so the groups are searched only where it does
        # not (a search a group, every leg, was most of a dense unit's legs: mall-shared)
        some = [st for ss in groups.values() for st in ss]
        union = [i for i in targets if any(i in ok for ok in groups)]
        sp.hop = _hop_for(sp, job, union)
        got = _leg_clear(sp, some, hows, union, limit)
        if got is None:
            return None
        if got[1] < 0 or fits(got[1], hows.get(got[0][0][0])):
            return got
    best = None
    for ok, some in groups.items():
        sp.hop = _hop_for(sp, job, ok)
        got = _leg_clear(sp, some, hows, list(ok), limit)
        if got is not None and (best is None or got[2] < best[2] - 1e-9):
            best = got
    return best


def long_on(costs):
    """True where the long hand is a carrier too (``long_carry`` priced, 5.2.1): a long branch
    off the tree, and a hop in the middle of a leg (``HOP``)."""
    return costs.get("carry") is not None and costs.get("long_carry") is not None \
        and bool(costs.get("long_carry_name"))


def carry_open(k, reach):
    """May a hand of ``reach`` (1, 2) stand in place of belts on open ground (off a belt end,
    or a hop over nothing)? Only where it is cheaper than the belts it replaces (``ug_open``'s
    rule for a tunnel): the hand and the belt it drops on against the 2 or 4 tiles it spans.
    Never at the default prices; ``route --cost belts=30`` makes a bucket brigade."""
    if reach == 2:
        if k.get("long_carry") is None:
            return False
        return k["long_carry"] + k["belt"] < 4 * k["belt"] - 1e-9
    if k.get("carry") is None:
        return False
    return k["carry"] + k["belt"] < 2 * k["belt"] - 1e-9


def _short_kinds(k):
    """((name, items/s onto a belt), ...) the short hands a carry may be, cheapest first
    (5.2.1: the compile's allowed kinds, ``route.route_ctx``'s ``carry_kinds``); a caller's
    own ``carry_name`` and ``carry_rate`` where it names one; () none."""
    kinds = k.get("carry_kinds")
    if kinds:
        return tuple((str(n), float(r)) for n, r in kinds)
    if k.get("carry_name"):
        return ((k["carry_name"], float(k.get("carry_rate") or 0.0)),)
    return ()


def _short_for(k, need):
    """The cheapest short kind that passes ``need`` items/s, or None."""
    return next((n for n, r in _short_kinds(k) if need <= r + 1e-9), None)


def _hop_rate(k, name):
    """What one carry hand ``name`` passes onto a belt, items/s (5.2.1: a long hand its own
    rate, a short one its kind's)."""
    if armsmod.REACH.get(name, 1) == 2:
        return float(k.get("long_carry_rate") or 0.0)
    return dict(_short_kinds(k)).get(name, 0.0)


def _carry_price(k, name):
    """The price of one carry hand ``name``: ``long_carry`` for a long one."""
    if armsmod.REACH.get(name, 1) == 2 and k.get("long_carry") is not None:
        return k["long_carry"]
    return k["carry"]


def _root_rates(tree):
    """{carry root state: what its hand passes, items/s}."""
    names = {q: n for q, n, _g, key, _t in tree.drops if isinstance(key, tuple)}
    return {r: _hop_rate(tree.costs, names.get(how[1], ""))
            for r, (_i, how) in tree.roots.items() if how[0] == "carry"}


def _hop_for(sp, job, targets):
    """The price of a long hand's hop in this leg (``HOP``: the hand and the belt it drops
    onto), or None: no long carrier, a straight net, no goal, or a goal that takes more than one
    long hand passes (``_goal_need``)."""
    k = sp.k
    if sp.straight or job is None or not targets or not long_on(k) or _NO_CARRY[0]:
        return None
    rate = float(k.get("long_carry_rate") or 0.0)
    if max(_goal_need(job, i) for i in targets) > rate + 1e-9:
        return None
    return k["long_carry"] + k["belt"]


def _hop_tiles(path6):
    """The tiles a leg's hops hold though no state stands there (``HOP``, read off the states
    alone: two states four tiles apart in a line, the second no tunnel's exit): each hop's hand
    and the tile ahead of the belt it picks from, which must stay empty (a belt there would
    take the items the hand is for)."""
    out = []
    for a, b in zip(path6, path6[1:]):
        if b[3] or (a[0] != b[0] and a[1] != b[1]):
            continue
        if abs(b[0] - a[0]) + abs(b[1] - a[1]) != 4:
            continue
        out.append(((a[0] + b[0]) // 2, (a[1] + b[1]) // 2))
        out.append((a[0] + DX[a[2]], a[1] + DY[a[2]]))
    return out


def _carry_starts(tree, sp, short=None, long=False, targets=()):
    """The carry hop's starts (the finish, W6; ``carry`` priced): an inserter on a free tile
    beside a belt of the tree, picking from it and dropping onto a new belt on the free tile
    beyond, any heading but back into the hand, the lane ``drop_lane`` names. One hand a hop
    (the judge says where one does not carry the flow). Not off a ride, an underground end, a
    splitter's half or a belt end. -> [(state6, g0, ("carry", the state picked from, the
    hand's tile, the new belt's tile, the hand's name, its facing 0-3))].

    5.2.1: ``short`` the short kind placed (``_short_for``: the cheapest allowed one that passes
    the leg's need; None: no short hand), one tile from the belt, dropping one tile beyond;
    ``long`` the long hand ``long_carry_name`` too (two tiles from the belt, dropping two
    beyond, over whatever lies between). A hand moves every item it picks: only off a belt that
    holds the net alone (another net of the job aboard would go with it). Off a belt that runs
    on, the hand is a branch in a splitter's place; off a belt end (a leaf), it would only
    stand in place of the belts on from it, so there it is a long hand's hop (``HOP``'s rule):
    over something (a gap tile taken), the end's front empty; or on open ground where the hand
    is cheaper than those belts (``carry_open``: dear belts, a bucket brigade)."""
    k, me = tree.costs, tree.me
    reaches = []
    if short:
        reaches.append((1, short, k["carry"]))
    if long and long_on(k):
        reaches.append((2, k["long_carry_name"], k["long_carry"]))
    out = []

    def taken(t):
        return not tree.free(t) or t in sp.extra

    for s in tree.own():
        if s in tree.under or s[3] or tree.carrier(s) != "belt" or tree.terminal.get(s) or \
                tree.succ.get(s, ("",))[0] == "split":
            continue
        ln = tree.lanes.get(s, (EMPTY, EMPTY))
        if me not in ln and not tree.pending:
            continue
        if any(v not in (EMPTY, me) for v in ln):
            continue
        leaf = s not in tree.succ
        if leaf and taken(_step((s[0], s[1]), tree.out_heading(s))):
            continue
        for r, name, price in reaches:
            open_ = carry_open(k, r)
            if leaf and r == 1 and not open_:
                continue
            for g in range(4):
                q = (s[0] - DX[g] * r, s[1] - DY[g] * r)
                t = (q[0] - DX[g] * r, q[1] - DY[g] * r)
                # 5.2.1: a long hand reaches over something, off a belt end and off a belt
                # that runs on alike (on open ground a short hand and belts do it; a long
                # branch off every belt of the tree to anywhere made compact-mall 25x as slow)
                if (leaf or r == 2) and not open_ and not (
                        taken((s[0] - DX[g], s[1] - DY[g]))
                        or (r == 2 and taken((s[0] - 3 * DX[g], s[1] - 3 * DY[g])))):
                    continue
                if not tree.free(q) or q in sp.hosts or q in sp.leaves or q in sp.fronts:
                    continue
                if not tree.free(t) or t in sp.extra:
                    continue
                ddir = (g + 2) % 4
                for h in range(4):
                    if (t[0] + DX[h], t[1] + DY[h]) == q:
                        continue
                    lanes = [EMPTY, EMPTY]
                    lanes[_LI[phys.drop_lane(ddir * 4, h * 4)]] = me
                    out.append(((t[0], t[1], h, 0, lanes[0], lanes[1]),
                                price + k["belt"] + tree.soft_at(q, t),
                                ("carry", s, q, t, name, g)))
    return out


def _kept_leaves(tree, rows):
    """The start states of ``rows`` that are a seed's leaf (``LaneTree.kept``): its belt runs on
    straight, as placed (no turn, no tunnel: either would change the player's piece)."""
    if not tree.kept:
        return set()
    # (a seed's curve leaf runs on the way it turns, which no start state can say: the caller
    # refuses a result that turned it, ``route._seed_pair``)
    return {st for st, _g0, how in rows if how[0] == "leaf" and how[1] in tree.kept
            and tree.kept[how[1]] == how[1][2]}


def _tree_starts(tree, splits=True, ends=None, sp=None, job=None, targets=(), fill=None):
    """Where the next forward leg may leave the tree: a leaf (own or riding) for free, or a
    splitter cut into a straight own belt (steiner's ``_starts``; a splitter keeps the lanes).
    ``splits`` False: no splitter (a wide net needs its whole flow along one belt: a splitter
    halves it to each branch, and the search has no flow model). ``ends`` {tile: heading}
    (5.0 step 3): belt ends still to reach; a splitter whose other half would stand on one,
    flowing its way, is a start that is already there (``split_end``: the half feeds the
    consumer's belt itself, no belt between). ``sp`` (the leg's ``_Spec``): with ``carry`` priced
    the carry hop's starts too (``_carry_starts``), each added to ``sp.carry`` (its lane hangs on
    its heading: no turn on its first tile); ``job`` and ``targets`` (the goals the leg may
    end at): no start below a carry hop with no room for the least any of them takes
    (``_carry_room``), no hop where the least is more than one hand passes, and ``sp.room``
    {how: items/s} the room of every start that has a limit, which ``_leg_room`` asks of the
    goal a leg ends at. ``fill``: the one target is a machine that gets one more hand
    (``_fill``): its need is asked whole of the start, and not counted where it is met."""
    k = tree.costs
    out = []
    if job is not None and job.branch is False:
        splits = False                # no leg starts at a splitter
    if sp is not None:
        sp.carry, sp.room = set(), {}
    if sp is not None and job is not None:
        need = min([_goal_need(job, i) for i in targets] or [0.0])
        short = _short_for(k, need)
        lng = long_on(k) and need <= float(k.get("long_carry_rate") or 0.0) + 1e-9
        if carry_on(k) and not _NO_CARRY[0] and not sp.straight and (short or lng):
            out += _carry_starts(tree, sp, short, lng, targets)
            sp.carry = {st for st, _g0, _how in out}
        room = _carry_room(tree, job, skip=fill)
        if out or room:
            rows = []
            for r in out + _tree_starts(tree, splits, ends):
                left = room.get(r[2][1], INF)
                if r[2][0] == "carry":
                    left = min(left, _hop_rate(k, r[2][4]))
                if left >= need - 1e-9:
                    rows.append(r)
                    if left < INF:
                        sp.room[r[2]] = left
            return rows
    side_into = {mv[1] for mv in tree.succ.values() if mv[0] == "side"}
    for s in tree.states():
        mv = tree.succ.get(s)
        ln = tree.lanes.get(s, (EMPTY, EMPTY))
        if mv is None and (s not in tree.sink_at or not tree.terminal.get(s, True)):
            out.append(((s[0], s[1], s[2], s[3], ln[0], ln[1]), 0.0, ("leaf", s)))
        if mv is not None and mv[0] == "split" and None in mv[2:] and s not in tree.rides:
            # 5.0 step 3: a standing splitter's output nothing takes (its branch was taken up)
            for idx, o in enumerate(steiner.split_tiles(s, mv[1])):
                o2 = (o[0] + DX[s[2]], o[1] + DY[s[2]])
                if mv[2 + idx] is None and tree.free(o2):
                    out.append(((o2[0], o2[1], s[2], 0, ln[0], ln[1]),
                                k["belt"] + tree.soft_at(o2), ("out", s, idx)))
        if not splits or mv is None or mv[0] != "step" or s in tree.rides:
            continue
        c = mv[1]
        d = c[2]
        cm = tree.succ.get(c)
        if c[3] or cm is None or cm[0] != "step" or cm[1][2] != d or c in tree.sink_at or \
                c in side_into or c in tree.roots or cm[1] in side_into or cm[1] in tree.rides:
            continue
        if (c[0], c[1]) in tree.lent:
            continue                  # not the net's belt to put a splitter on
        if c in tree.kept:
            continue                  # a seed's belt stands as placed (no splitter in its place)
        if s[2] != d:
            continue
        for side in (1, 3):
            n, m = steiner.split_tiles(s, side)
            o2 = (m[0] + DX[d], m[1] + DY[d])
            if tree.free(m) and tree.free(o2):
                lc = tree.lanes.get(c, ln)
                # (the finish, W10: the splitter's other half and its first belt on a tile
                # another net holds pay the soft price)
                out.append(((o2[0], o2[1], d, 0, lc[0], lc[1]),
                            k["split"] - k["belt"] + tree.soft_at(m, o2),
                            ("split", s, side, c)))
            elif ends and ends.get(m) == d and tree.free(m):
                lc = tree.lanes.get(c, ln)
                out.append(((m[0], m[1], d, 0, lc[0], lc[1]),
                            k["split"] - k["belt"] + tree.soft_at(m),
                            ("split_end", s, side, c)))
    return out


def _attach(tree, path, how, goal_i, goals, entries, tapped=None, hops=None, far=True):
    """The tree with ``path`` [(state6, the move that reached it)] placed from ``how`` (a start)
    to its end (goal ``goal_i``, or -1: an attachment into the tree; a tap met on a tile in
    ``tapped`` [goal_i] shares another net's inserter). -> the new tree, or None when the lanes
    as propagated break a goal or lose the net's items."""
    hops = hops or {}
    t = tree.copy()
    first = path[0][0][:4]
    kind = how[0]
    if kind in ("split", "split_end"):
        _k, s, side, c = how
        nxt = t.succ.pop(c)
        t.succ[s] = ("split", side, nxt[1], first)
        if kind == "split_end":
            t.under.add(first)
    elif kind == "out":
        _k, s, idx = how
        mv = t.succ[s]
        t.succ[s] = mv[:2 + idx] + (first,) + mv[3 + idx:]
    elif kind == "start":
        t.roots[first] = (tuple(how[3]), ("start", how[2]))
    elif kind == "drop":
        _k, q, name, g, key, tile = how
        li = _LI[phys.drop_lane(((g + 2) % 4) * 4, first[2] * 4)]
        init = [EMPTY, EMPTY]
        init[li] = t.me
        t.roots[first] = (tuple(init), ("drop", q))
        t.drops.append((q, name, g, key, tile))
        t.reserved.add(q)
    elif kind == "drop_under":
        _k, q, name, g, key, tile, _exit = how
        gate = (tile[0], tile[1], g, 0)                # the entrance, the drop's root
        init = [EMPTY, EMPTY]
        init[_LI[phys.drop_lane(((g + 2) % 4) * 4, g * 4)]] = t.me
        t.roots[gate] = (tuple(init), ("drop", q))
        t.succ[gate] = ("jump", first)
        t.drops.append((q, name, g, key, tile))
        t.reserved.add(q)
    elif kind == "carry":
        _k, src, q, tile, name, g = how
        init = [EMPTY, EMPTY]
        init[_LI[phys.drop_lane(((g + 2) % 4) * 4, first[2] * 4)]] = t.me
        t.roots[first] = (tuple(init), ("carry", q))
        t.drops.append((q, name, g, ("carry", (src[0], src[1])), tile))
        t.reserved.add(q)
    elif kind == "mine":
        m, key, tile = how[3:6]
        init = [EMPTY, EMPTY]
        init[_LI[phys.mine_lane(m * 4, first[2] * 4)]] = t.me
        t.roots[first] = (tuple(init), ("mine", key))
        t.mines.append((key, tile, m))
    elif kind in ("mine_attach", "mine_host"):
        m, key, tile = how[3:6]
        t.mines.append((key, tile, m))
        if kind == "mine_host":            # a ride that begins under a drill: a root of its own
            t.rides.add(first)
            t.lanes[first] = path[0][0][4:]
            t.roots[first] = (path[0][0][4:], ("mine_host", key))
    elif kind in ("drop_attach", "drop_host"):
        q, name, g, key, tile = how[1:6]
        t.drops.append((q, name, g, key, tile))
        t.reserved.add(q)
        if kind == "drop_host":            # a ride that begins with a drop: a root of its own
            t.rides.add(first)
            t.lanes[first] = path[0][0][4:]
            t.roots[first] = (path[0][0][4:], ("drop_host", q))
    for (a6, _m), (b6, mv) in zip(path, path[1:]):
        a, b = a6[:4], b6[:4]
        if mv == STEP:
            t.succ[a] = ("step", b)
        elif mv == JUMP:
            t.succ[a] = ("jump", b)
        elif mv == STUB:
            stub = (b[0] - DX[b[2]], b[1] - DY[b[2]], b[2], 0)
            t.roots[stub] = ((EMPTY, EMPTY), ("stub",))
            t.succ[stub] = ("step", b)
            t.succ[a] = ("side", b)
        elif mv == UGSIDE:
            t.succ[a] = ("side", b)          # into the side of an underground entrance
        elif mv == HOP:
            # 5.2.1: the belt ``a`` ends; a long hand two tiles on picks from it and drops
            # onto ``b``, a carry root as a long branch's is
            u = _towards(a, b)
            q = (a[0] + 2 * DX[u], a[1] + 2 * DY[u])
            name = t.costs["long_carry_name"]
            init = [EMPTY, EMPTY]
            init[_LI[phys.drop_lane(u * 4, b[2] * 4)]] = t.me
            t.roots[b] = (tuple(init), ("carry", q))
            t.drops.append((q, name, (u + 2) % 4, ("carry", (a[0], a[1])), (b[0], b[1])))
            t.reserved.add(q)
        elif mv == ENTER:
            t.succ[a] = ("enter", b)
            t.rides.add(b)
            t.lanes[b] = b6[4:]
            src = _towards(a, b)
            e = entries[((b[0], b[1]), src)]
            t.ride_edges[b] = (e[2], src, e[0], e[3], e[4])
            t.enter_edges[(a, b)] = t.ride_edges[b]
        elif mv == RIDE:
            was = t.succ.get(a)
            t.succ[a] = ("ride2", was[1], b) if was is not None and was[0] == "ride" \
                and was[1] != b else ("ride", b)
            t.rides.add(b)
            t.lanes[b] = b6[4:]
            hop = next(h for h in hops[(a[0], a[1])] if h[0] == (b[0], b[1]) and h[2] == b[2])
            t.ride_edges[b] = (hop[1], a[2], hop[2], hop[3], hop[5])
        elif mv == LEAVE:
            t.succ[a] = ("step", b)
        elif mv == ATTACH:
            # the tree's own state on that tile (the entry state carries the belt's heading)
            b = next(o for o in t.tiles().get((b[0], b[1]), ()) if isinstance(o, tuple))
            if a in t.rides:
                continue
            e = entries.get(((b[0], b[1]), _towards(a, b)))
            t.succ[a] = ("step", b) if e is not None and e[2] == _VIA["straight"] else ("side", b)
    end = path[-1][0][:4]
    if goal_i >= 0:
        goal = goals[goal_i]
        was = t.sink_at.get(end)
        if was == goal_i:
            pass                                       # the same machine again (a start state)
        elif was is not None and isinstance(goal, Tap):
            t.also.setdefault(goal_i, end)             # a second goal on this state: a tap
        elif was is not None:
            t.also[was] = end                          # the tap there gives way to the end
        if was is None or not isinstance(goal, Tap):
            t.sink_at[end] = goal_i
            t.terminal[end] = isinstance(goal, Fixed)
        if isinstance(goal, Fixed):
            if end not in t.rides:
                t.edir_at[end] = goal.edir
        elif isinstance(goal, Way):
            pass                           # the tree goes on from here (a leaf)
        elif (end[0], end[1]) not in (tapped or {}).get(goal_i, ()):
            got = goal.pick([p[:4] for p, _h in path], t, far=far or goal.far_now())
            if got is None:
                return None        # 5.0: its hands no longer fit (a drop took a tile)
            t.touch()
            t.taps += got[0]
            t.reserved |= {g[0] for g in got[0]}
            # the machine is met where its last hand picks: a hand may pick a tile before the
            # leg's end (a long hand reaches one further than the ring ``Tap.h`` asks), and the
            # belt past it is a tail. With the sink at the end, the tail was stem and a driver's
            # hand dropped onto it, past the pickup (review, rides after a re-place: mall-shared's
            # ins never reached box)
            picked = [s for s in (p[0][:4] for p in path)
                      if any(_picks_at(q, name, (s[0], s[1])) for q, name, *_r in got[0])]
            if picked and picked[-1] != end and t.sink_at.get(end) == goal_i \
                    and picked[-1] not in t.sink_at:
                del t.sink_at[end]
                t.terminal.pop(end, None)
                t.sink_at[picked[-1]], t.terminal[picked[-1]] = goal_i, False
                # the tail is taken up here, as ``route._no_tails`` takes it up when the tree
                # is placed: the review of 5.0 (empirical[3], z4_3): left in the tree, the belt
                # at the pickup ran on into the tail (``out_heading``), so a driver side-loaded
                # onto it from ahead; placed without the tail that belt pointed head-on into the
                # driver's, and the net did not connect
                # (``_tap_goal`` asked that end what it asks a leg's end)
                states = [p[0][:4] for p in path]
                at = states.index(picked[-1])
                if all(mv == STEP for _s, mv in path[at + 1:]) and \
                        _tail_from(states, got[0]) == at:
                    for s in states[at:-1]:
                        t.succ.pop(s, None)
                    for s in states[at + 1:]:
                        t.lanes.pop(s, None)
    t.touch()
    if t.overlaps() or not t.propagate() or not t.goals_ok(goals):
        return None                        # (a tree places nothing over itself: ``overlaps``)
    return t


# -- the whole job --------------------------------------------------------------------------------------
def _prune_stubs(trees, table):
    """Take out every empty stub root the table says is not needed: where the belt it feeds is
    also side-fed by two carriers (the stub's own net and another net entering it), two side
    feeds side-load without anything behind, so the lanes come out the same (``lanephys.fed``
    with and without the root). The root's tile is freed and the belt it fed roots the tree
    (``joint``); nothing else changes."""
    for me, tree in trees.items():
        preds = tree.preds()
        for z, (_init, how) in list(tree.roots.items()):
            if how[0] != "stub" or z not in tree.succ or tree.succ[z][0] == "split":
                continue                           # (a seed's splitter fed by its one stub stays)
            n = tree.succ[z][1]
            if any(z in t.rides or (z[0], z[1]) in t.ride_tiles() for t in trees.values()):
                continue                           # another net entered the root itself
            hd = tree.out_heading(n)
            feeds, joint = [], []
            for h, p in preds.get(n, ()):
                if p != z:
                    feeds.append((h * 4, _lane_sets(tree.lanes.get(p, (EMPTY, EMPTY)))))
            for other, t in trees.items():
                if other == me:
                    continue
                for a, mv in t.succ.items():
                    if mv[0] == "enter" and (mv[1][0], mv[1][1]) == (n[0], n[1]):
                        h, ln = _towards(a, mv[1]), t.lanes.get(a, (EMPTY, EMPTY))
                        feeds.append((h * 4, _lane_sets(ln)))
                        joint.append((h, ln))
            if len(feeds) < 2:
                continue
            kind = tree.carrier(n)
            with_root = phys.fed(kind, hd * 4, feeds + [(hd * 4, _lane_sets((EMPTY, EMPTY)))])
            without = phys.fed(kind, hd * 4, feeds)
            if with_root != without or without[1]:
                continue
            del tree.roots[z]
            del tree.succ[z]
            tree.lanes.pop(z, None)
            tree.roots[n] = ((EMPTY, EMPTY), ("joint",))
            tree.feeds_in[n] = joint       # the other net's feed keeps the tree's own lanes right
            tree.touch()
            tree.propagate()


class Result:
    def __init__(self, trees, order, cost, log, problems, seconds):
        self.trees, self.order, self.cost = trees, order, cost
        self.log, self.problems, self.seconds = log, problems, seconds


def _extend_rides(tree, sp, left):
    """Ride states for wherever the net's items flow on along the hosts past its rides (a
    splitter's other output, the chain beyond a goal met mid-way), by the hops' moves; a goal
    in ``left`` they arrive at is met. -> the goals met."""
    met = []
    todo = sorted(tree.rides)
    while todo:
        s = todo.pop()
        held = tree.lanes[s]
        mv = tree.succ.get(s)
        if mv is not None and mv[0] not in ("ride", "ride2"):
            continue                                  # it leaves the host there
        for nt, via, hn, ug, nex, content in sp.hops.get((s[0], s[1]), ()):
            ns = (nt[0], nt[1], hn, nex)
            if ns in tree.rides:
                continue
            got = _merge(tree.moves, via, s[2], hn, ug, held, content, tree.me)
            if got is None:
                continue
            mv = tree.succ.get(s)
            if mv is None:
                tree.succ[s] = ("ride", ns)
            elif mv[0] == "ride":
                tree.succ[s] = ("ride2", mv[1], ns)
            else:
                continue
            tree.rides.add(ns)
            tree.lanes[ns] = got
            tree.ride_edges[ns] = (via, s[2], hn, ug, content)
            todo.append(ns)
            for i in left:
                if i in met:
                    continue
                g = sp.goals[i]
                if isinstance(g, Fixed):
                    hit = nt == g.tile and hn != (g.edir + 2) % 4 and (not nex or hn == g.edir) \
                        and lanes_ok(sp.needs[i], got[0], got[1], tree.me)
                elif isinstance(g, Way):
                    hit = nt == g.tile and (g.edir < 0 or hn == g.edir) \
                        and lanes_ok(sp.needs[i], got[0], got[1], tree.me)
                else:
                    hit = nt in sp.tapped.get(i, ()) and not set(got) & g.reject and (
                        lanes_ok(sp.needs[i], got[0], got[1], tree.me) if sp.needs[i] is not None
                        else tree.me in got)
                if not hit and isinstance(g, Fixed) and nt in sp.alias.get(i, ()):
                    hit = lanes_ok(sp.needs[i], got[0], got[1], tree.me)
                if hit:
                    tree.sink_at[ns] = i
                    tree.terminal[ns] = isinstance(g, Fixed)
                    met.append(i)
    return met


def _spec(tree, hosts, goals, table, attach, met, tapped=None, full=0, driver=None):
    taken = set(tree.tiles()) | tree.ride_tiles()
    entries = _host_entries(hosts, tree.me, goals, met, taken)
    skip = _own_taps(goals, driver)
    if attach:
        entries.update(_tree_entries(tree, goals, skip))
    lmap = None
    if full:
        # ``full``: the lanes (bits) at the goals with no room for this driver: an entry into
        # the tree takes its items onto no lane of the tile that leads there (``lane_map``: a
        # side-load downstream moves them); a host's entry by its own lane
        lmap = tree.lane_map() if attach else {}
        own = tree.tiles()
        masked = {}
        for k, e in entries.items():
            ok = e[5]
            if e[6] == 0:
                s = next((o for o in own.get(k[0], ()) if isinstance(o, tuple)), None)
                m = lmap.get(s, (0, 0))
                ok &= ~sum(1 << ln for ln in (0, 1) if m[ln] & full)
            else:
                ok &= ~full
            if ok:
                masked[k] = e[:5] + (ok,) + e[6:]
        entries = masked
    leaves = {h.leave: t for t, h in hosts.items() if h.leave is not None and h.leave not in taken}
    sp = _Spec(tree, hosts, goals, entries, _hops(hosts), leaves, table, attach, (), tapped)
    sp.lmap = lmap
    sp.skip = skip
    alias = getattr(hosts, "alias", None)
    if alias:
        sp.alias = {i: alias[(g.tile, g.edir)] for i, g in enumerate(goals)
                    if isinstance(g, Fixed) and (g.tile, g.edir) in alias}
    return sp


def _drop_masked(tree, sp, how, full):
    """Is a drop start ``how`` onto a tree belt (by its goal lanes, ``sp.lmap``) or a host (by
    its lane) onto a lane of ``full``?"""
    if how[0] in ("drop_host", "mine_host"):
        return bool(full >> how[6] & 1)
    if how[0] not in ("drop_attach", "mine_attach"):
        return False
    s = next((o for o in tree.tiles().get(how[5], ()) if isinstance(o, tuple)), None)
    return bool((sp.lmap or {}).get(s, (0, 0))[how[6]] & full)


def _drops_of(tree, key):
    """{hand name: count} the drops source ``key`` has in ``tree``."""
    out = {}
    for _q, name, _g, k, _t in tree.drops:
        if k == key:
            out[name] = out.get(name, 0) + 1
    return out


def _puts_of(tree, key):
    """{hand name: count} the hands source ``key`` puts its output on the net by in ``tree``:
    its drops, and the hands of its links too short for their flow (``LaneTree.partial``)."""
    out = _drops_of(tree, key)
    if tree.partial:
        for _q, name, _g, _arm, sk, tk in tree.links:
            if sk == key and (sk, tk) in tree.partial:
                out[name] = out.get(name, 0) + 1
    return out


def _rate_of(job, drv, tree=None):
    if not job.rates and drv[0] == "source" and drv[1] in job.puts:
        # 5.0 step 2.3: a plain net's machine: one drop's share of what it puts out
        return job.puts[drv[1]].share(_drops_of(tree, drv[1]) if tree is not None else {})
    if not job.rates and drv[0] == "start" and job.thru:
        return job.thru               # a through belt's end: what comes in by it
    return job.rates.get(drv[1] if drv[0] == "source" else tuple(drv[1]))


def _full_lanes(tree, job, drv):
    """The lane (as a bit) driver ``drv`` must not attach onto: the one lane that has no room
    for its flow while the other has (``LaneJob.cap``, ``rates``); 0 where nothing is known or
    both lanes are full (the rates report will say so)."""
    rate = _rate_of(job, drv, tree) if job.cap else None
    if not rate:
        return 0
    loads = tree.loads
    if not job.rates and not job.spread:
        # 5.0 step 2.3: a plain net: only a machine's own drops count, from its second on (its
        # hands side by side fill one lane; CircuitRowTest's chest, four hands on one yellow
        # lane). (The finish, W13, ``LaneJob.spread``: every driver's drops counted, the
        # where a lane of the net is at capacity)
        # (``LaneJob.thru``: the through belt's end against every drop placed, and a later drop
        # against the through flow too)
        if job.thru:
            if drv[0] == "source" and drv[1] not in tree.src_loads:
                return 0
            loads = _thru_loads(tree, job, drv[0] == "source")
        elif drv[0] != "source" or drv[1] not in tree.src_loads:
            return 0
        else:
            loads = tree.src_loads[drv[1]]
    full = [ln for ln in (0, 1) if loads[ln] + rate > job.cap + 1e-9]
    if not full and job.rates:
        # N2 (card 0019, pass 43): a wide net's drivers fill its two lanes evenly, not one lane
        # to its room first: a lane is "full" past half the net's flow (or its largest driver),
        # so a belt's eight drivers go four and four (the owner: "V and W sideloads are one
        # chest early, leaving a group of 3 and 5"), and no lane runs near its room, where a
        # drop behind the traffic delivers less than its rate (the turn drop measurement)
        # TEST: N2 tests/test_router_p43_balancer_size.py hourglass-16to16's gathering belts
        #       carry four producers a lane
        vals = [v for v in job.rates.values() if v]
        even = max(sum(vals) / 2.0, max(vals)) if vals else 0.0
        full = [ln for ln in (0, 1) if loads[ln] + rate > even + 1e-9]
    return 1 << full[0] if len(full) == 1 else 0


def _thru_loads(tree, job, through):
    """[L, R] items/s on the lanes of a net with a through belt (``LaneJob.thru``): every
    machine's drops as they lie now and, with ``through``, the through flow whole on each
    lane its end landed on (``LaneTree.thru_at``)."""
    loads = [sum(v[ln] for v in tree.src_loads.values()) for ln in (0, 1)]
    if through and tree.thru_at:
        for ln in tree.thru_at:
            loads[ln] += job.thru
    return loads


def thru_apart(tree, job):
    """Whether the through belt of ``job`` (``LaneJob.thru``) joined ``tree`` on a lane the
    machines' drops leave room on: no lane is asked more than it carries with the through
    flow whole on each lane it landed on."""
    return tree.thru_at is not None and \
        max(_thru_loads(tree, job, True)) <= job.cap + 1e-9


def _received(moves, via, src, dst, ug, lanes, me):
    """The target lanes (0, 1) a feed holding ``lanes`` puts the net's items on by move ``via``
    (the table's edges)."""
    edges, _blocked = moves[(via, src, dst, ug)]
    return sorted({b for a, b in edges if lanes[a] == me})


def _filled(tree, path, how, sp):
    """The lanes (0, 1) a driver just placed puts its flow on: a drop's lane; at an attachment or
    an entry the lanes the move lands the items on (the table); else the lanes it holds at the
    path's end (a belt end carrying both: half on each)."""
    me = tree.me
    if how[0] in ("drop_attach", "drop_host", "mine_attach", "mine_host"):
        return [how[6]]
    if len(path) > 1 and path[-1][1] in (ATTACH, ENTER):
        a6, b6 = path[-2][0], path[-1][0]
        src = _towards(a6[:4], b6[:4])
        e = sp.entries.get(((b6[0], b6[1]), src))
        if e is not None:
            return _received(tree.moves, e[2], src, e[0], e[3], a6[4:], me)
    end = path[-1][0]
    return [ln for ln in (0, 1) if end[4 + ln] == me]


def _add_load(tree, job, drv, lanes, before=None):
    rate = _rate_of(job, drv, before)
    if job.thru and drv[0] == "start" and not job.rates:
        # a through belt's flow lies on lanes nobody here knows: kept as the lanes it lands
        # on, and counted whole on each where a lane is asked for room (``_thru_loads``)
        tree.thru_at = tuple(lanes)
    elif rate and lanes:
        for ln in lanes:
            tree.loads[ln] += rate / len(lanes)
        if not job.rates and drv[0] == "source":
            mine = tree.src_loads.setdefault(drv[1], [0.0, 0.0])
            for ln in lanes:
                mine[ln] += rate / len(lanes)
    if not job.rates and tree.src_loads:
        _settle_loads(tree)


def _settle_loads(tree):
    """A plain net's drop loads (``src_loads``, and their part of ``loads``) put on the lanes
    the drops hold in the tree as it stands now (``LaneTree.drop_lanes``). The count is kept a
    drop at a time as each joins, and a later join can move an earlier drop's lane: a belt
    turned into the belt a hand drops onto makes that belt a curve (``_tree_entries``, W5's
    turn onto a drop-fed belt), and the drop lands on its other lane. Counted where they were
    placed, CircuitRowTest's chest read three hands on one lane and one on the other with all
    four on one (9/s on a 7.5/s lane)."""
    lmap = preds = None
    for key, mine in tree.src_loads.items():
        total = mine[0] + mine[1]
        if not total:
            continue
        if lmap is None:
            lmap, preds = tree.lane_map(), tree.preds()
        placed = tree.drop_lanes(key, lmap, preds)
        if not placed:
            continue
        now = [0.0, 0.0]
        for lanes in placed:
            for ln in lanes:
                now[ln] += total / len(placed) / len(lanes)
        for ln in (0, 1):
            tree.loads[ln] += now[ln] - mine[ln]
            mine[ln] = now[ln]


def _over(tree, job, drv):
    """The lanes (bits) a plain net's source ``drv`` has more of its own drops on than one lane
    carries (``LaneJob.cap``), in ``tree`` with its loads counted; 0 where none, or where the
    job counts by ``rates`` (``end_loads``)."""
    if job.rates or not job.cap or drv[0] != "source":
        return 0
    mine = tree.src_loads.get(drv[1])
    if not mine:
        return 0
    return sum(1 << ln for ln in (0, 1) if mine[ln] > job.cap + 1e-9)


def _detach(tree, i, goals):
    """The tree without goal ``i``'s own branch: back to its split point, the nearest other goal
    or a root (steiner's ``_detach``; a splitter left with one output becomes the belts it
    stood in place of). None where the goal shares its state, the tree runs on through it, or a
    move on the way is not a plain step or tunnel (a side-load, a ride)."""
    t = tree.copy()
    ends_i = [s for s, j in t.sink_at.items() if j == i]
    if len(ends_i) != 1 or i in t.also:
        return None                        # a machine whose hands came by several legs
    end = ends_i[0]
    if end in t.succ or end in t.rides or end in t.roots or end in t.also.values():
        return None
    parent = {}
    for s, mv in t.succ.items():
        for c in _children(mv):
            parent[c] = s
    ends = set(t.sink_at) | set(t.also.values())
    carried = t.carried()
    if end in carried:
        return None                        # a carry hand takes the net on from its end
    chain, s = [end], end
    while s in parent:
        p = parent[s]
        if t.succ[p][0] not in ("step", "jump") or p in ends or p in t.roots or p in carried:
            break
        if p[3] and parent.get(p) in t.roots and any(d_[4] == (p[0], p[1]) or d_[4] == parent[p][:2]
                                                     for d_ in t.drops):
            break                          # the exit of a tunnel under a source: its hands' own
        chain.append(p)
        s = p
    p = parent.get(s)
    for c in chain:
        for d_ in (t.succ, t.sink_at, t.lanes, t.edir_at, t.terminal):
            d_.pop(c, None)
    if p is not None:
        mv = t.succ[p]
        if mv[0] == "split":
            _k, side, c1, c2 = mv
            n, m = steiner.split_tiles(p, side)
            d = p[2]
            if s == c2:                    # the side branch goes: a belt where the splitter was
                mid = (n[0], n[1], d, 0)
                t.succ[p] = ("step", mid)
                t.succ[mid] = ("step", c1)
            else:                          # the straight one goes: the belt turns to the side
                a, b = (n[0], n[1], d, 0), (m[0], m[1], (d + side) % 4, 0)
                t.succ[p] = ("step", a)
                t.succ[a] = ("step", b)
                t.succ[b] = ("step", c2)
        elif mv[0] in ("step", "jump"):
            t.succ.pop(p)                  # a goal or a root, a leaf now
            if p in t.roots and t.roots[p][1][0] == "carry" and p not in ends \
                    and p not in carried:
                # a carry hop's first belt with nothing left on it: the hop goes too
                q = t.roots.pop(p)[1][1]
                t.lanes.pop(p, None)
                t.drops = [d_ for d_ in t.drops if d_[0] != q]
        else:
            return None
    name = goals[i].name
    t.taps = [g for g in t.taps if g[3] != name]
    t.short.pop(i, None)
    t.reserved = {g[0] for g in t.taps} | {d_[0] for d_ in t.drops} | {mv[0] for mv in t.links}
    t.touch()
    if t.overlaps() or not t.propagate() or not t.goals_ok(goals):
        return None                        # (a tree places nothing over itself: ``overlaps``)
    return t


def _leg_on(tree, job, hosts, met, tapped, table, limit, no_stub, targets):
    """One forward leg from what the tree has placed (a leaf, or a splitter cut into a straight
    belt) to the first of ``targets`` it reaches, placed. -> (the new tree, the goal met), or
    (None, -1)."""
    goals = job.goals
    sp = _spec(tree, hosts, goals, table, False, met, tapped)
    sp.no_stub = no_stub or job.no_stub or job.straight
    sp.ug_side = bool(getattr(job, "ug_side", False))
    sp.straight = job.straight
    rows = _tree_starts(tree, splits=not job.straight, sp=sp, job=job, targets=targets)
    hows = _hows(rows)
    stubbed = tree.stub_targets()
    sp.no_jump = {st for st, _g0, how in rows if how[0] == "leaf" and how[1] in stubbed}
    sp.no_jump |= _kept_leaves(tree, rows)
    sp.no_turn = sp.no_jump | sp.carry
    starts = [(st, g0) for st, g0, _how in rows]
    if not starts:
        return None, -1
    got = None
    for sp.far in _far_rungs(job, goals, targets):      # the short hands first (step 2.3)
        got = _leg_room(sp, starts, hows, targets, limit, job)
        if got is not None:
            break
    if got is None:
        return None, -1
    new = _attach(tree, got[0], hows[got[0][0][0]], got[1], goals, sp.entries, tapped, sp.hops,
                  far=sp.far)
    return (new, got[1]) if new is not None else (None, -1)


def _unstick(tree, order, left, job, hosts, met, tapped, table, limit, no_stub):
    """The goals ``left`` no leg reaches from ``tree`` (no belt to split from, an end that
    closes its branch: redgreen's iron at belt=2, whose leg to the nearest port ran as tunnels
    under a row of machines with one belt between each): each goal met after the first
    (``order``), the latest first, taken up (``_detach``), the stuck goals reached before it,
    then it. -> (the tree, the goal taken up) or (None, -1)."""
    goals = job.goals
    # 5.2.1: the legs that mend a stuck tree place no carry hand (a hop's room is what left the
    # goals stuck, and each hop start made every retry a wider search: mall-shared's unstick
    # took 461 of 867 s)
    _NO_CARRY[0] += 1
    try:
        return _unstick_(tree, order, left, job, hosts, met, tapped, table, limit, no_stub)
    finally:
        _NO_CARRY[0] -= 1


#: what a tile with the net on one lane pays above its own, in belts (``LaneJob.late``): a
#: side-load and the two turns it takes are worth six tiles of it
LATE = 0.5
#: 5.2.1: the problems of a net whose goals a search left unreached: searched again without
#: the hands as carriers (``route``)
_UNREACHED = ("cannot reach", "nowhere to start from", "no way out", "cannot join")
#: >0 while the search places no carry hand (``_unstick``)
_NO_CARRY = [0]


def _unstick_(tree, order, left, job, hosts, met, tapped, table, limit, no_stub):
    goals = job.goals

    def more(t, i):
        # 5.0 step 2.3: a machine's other hands, until one of its options is whole
        return _fill(t, i, job, t.me, hosts, met, tapped, table, limit, [], no_stub) \
            if isinstance(goals[i], Tap) else t
    for j in reversed(order[1:]):
        cut = _detach(tree, j, goals)
        if cut is None:
            continue
        t, rem = cut, list(left)
        while t is not None and rem:
            t, i = _leg_on(t, job, hosts, met, tapped, table, limit, no_stub,
                           sorted(rem, key=lambda k: not isinstance(goals[k], Tap)))
            if t is not None:
                rem.remove(i)
                t = more(t, i)
        if t is not None:
            t, _i = _leg_on(t, job, hosts, met, tapped, table, limit, no_stub, [j])
        if t is not None:
            return more(t, j), j
    return None, -1


def _reroute(tree, job, me, hosts, met, tapped, table, limit, log, no_stub):
    """Reroute rounds over one net's consumer tree (``LaneJob.rounds``; steiner's ``_grow_py``
    improve loop): every goal's own branch is taken up (``_detach``) and searched again by one
    leg from what is left, the same leg as the first search; the new tree is kept where its
    cost (``LaneTree.cost``, the search's own prices) falls and no machine's hands get less
    than they had (``_starves``). Until a round changes nothing, at
    most ``job.rounds`` rounds. -> the tree."""
    goals = job.goals
    name = job.nets[me - 1]
    for _round in range(job.rounds):
        better = False
        for i in job.goals_of(me):
            if isinstance(goals[i], Way):
                continue
            cut = _detach(tree, i, goals)
            if cut is None:
                continue
            new, _i = _leg_on(cut, job, hosts, met, tapped, table, limit, no_stub, [i])
            if new is not None and isinstance(goals[i], Tap):
                new = _fill(new, i, job, me, hosts, met, tapped, table, limit, [], no_stub)
                if _carried(new, goals[i]) < _carried(tree, goals[i]) - 1e-9:
                    continue               # fewer hands there: not a cheaper way of the same
            if new is None or new.cost() >= tree.cost() - 1e-9:
                continue
            if lane_lack(new, job) > lane_lack(tree, job) + 1e-6:
                continue                   # cheaper on a lane that does not carry its ends
            if not job.rates and _starves(tree, new, job):
                continue                   # (the finish, W10) cheaper by a splitter that
                #                            halves what a machine's hands had: not the same
            log.append(f"{name}: reroute {goals[i].name}: {tree.cost():.1f} -> {new.cost():.1f}")
            tree, better = new, True
        if not better:
            break
    return tree


#: how many splitters ``_fill`` tries for one more hand of a machine where the cheaper ones'
#: branches are too thin (``_thin``)
SPLIT_TRIES = 6


def _far_rungs(job, goals, targets):
    """The tries of one leg towards ``targets``: (False, True), without long hands and then
    with them, where the job takes the short hands first (``LaneJob.far_last``) and a target
    machine has an option with a long hand that one long hand alone does not carry; else
    (True,). A machine one long hand serves (``Tap.far_now``) takes one on either try, at its
    price against the short hand's and the belts'."""
    if job.far_last and any(isinstance(goals[i], Tap) and goals[i].far_types()
                            and not goals[i].far_now() for i in targets):
        return (False, True)
    return (True,)


def _carried(tree, goal):
    """What a machine's hands in ``tree`` carry (items/s; their count where no rate is known)."""
    have = goal.have(tree)
    return goal.carried(have) if goal.rates else float(sum(have.values()))


def _ring_state(tree, goal):
    """{ring 1 | 2: (free tiles, tiles of this net's own carriers and hands, the other taken
    tiles)} round a machine: what stood in a hand's way (the report of a set left short).
    ``goal``: a Tap, or a machine's tile rect (a driver's)."""
    if isinstance(goal, Tap):
        rings = goal.rings()
    else:
        near = sorted({q for q, _g in _ring(goal, 1)})
        rings = {1: near, 2: sorted({q for q, _g in _ring(goal, 2)} - set(near))}
    own = set(tree.tiles()) | set(tree.reserved)
    out = {}
    for r, tiles in rings.items():
        free = [q for q in tiles if tree.free(q)]
        mine = [q for q in tiles if q in own]
        out[r] = (len(free), len(mine), [q for q in tiles if q not in own and not tree.free(q)])
    return out


def _tap_tile(tap):
    """The belt tile the hand of ``tap`` (a row of ``LaneTree.taps``) picks from."""
    q, name, direction, _sink, arm = tap
    if arm is not None:
        return (q[0] + arm[0][0], q[1] + arm[0][1])
    r = armsmod.REACH.get(name, 1)
    h = (int(direction) // 4 + 2) % 4
    return (q[0] - DX[h] * r, q[1] - DY[h] * r)


def _hand_flows(tree, job):
    """What the hands of every tapped machine get of the net's flow down ``tree`` as placed (the
    finish, W5: flow per branch): -> ({machine: items/s got}, {machine: items/s its hands
    ask}), or None where the job knows no rates to count by (a tap with a plain count).

    What comes on: every driver machine at what it puts out (``Put.flow``; ``LaneJob.rates``)
    and every driver belt end at its rate, a full belt where none is known. A hand asks
    its rate, a machine's hands together no more than its flow. A belt carries on what the
    hands along it leave. A splitter gives each output half, and what one output does not take
    goes to the other (the judge's rule, ``fkcore.throughput``); an output takes what the hands
    below it ask, a belt end of the net or a ride anything. A count on the tree alone, with no
    lanes: it says whether a splitter's branch carries its hands' share, not what the compile
    will measure."""
    taps_of = {g.name: g for g in job.goals if isinstance(g, Tap)}
    if not job.cap or any(g.options is None or not g.rates for g in taps_of.values()
                          if g.have(tree)):
        return None
    belt = 2.0 * job.cap
    every = tree.states()
    at = {(s[0], s[1]): s for s in every}
    # what each hand asks
    total = {}
    for _q, name, _d, sink, _arm in tree.taps:
        total[sink] = total.get(sink, 0.0) + taps_of[sink].rates.get(name, 0.0)
    asks, want = {}, {}
    for tap in tree.taps:
        g = taps_of[tap[3]]
        r = g.rates.get(tap[1], 0.0)
        if g.flow and total[tap[3]] > g.flow:
            r *= g.flow / total[tap[3]]
        s = at.get(_tap_tile(tap))
        if s is not None:
            asks.setdefault(s, []).append((tap[3], r))
            want[tap[3]] = want.get(tap[3], 0.0) + r
    # what comes on: every driver of the net at its whole flow, placed or not. The consumers'
    # tree is placed before the other drivers join and before a machine's later drops, and
    # those come on upstream of the goals (the stem): a driver not in the tree yet is counted
    # at the tree's first root, a machine with some of its drops placed at those
    come = {}
    first = next(iter(sorted(tree.roots)), None)

    def on(s, r):
        if s is not None:
            come[s] = come.get(s, 0.0) + r
    stood = set()
    for s, (_init, how) in tree.roots.items():
        if how[0] == "start":
            stood.add((s[0], s[1]))
            on(s, job.rates.get((s[0], s[1])) or belt)
    for t, _h, _ln in job.starts.get(tree.me, ()):
        if tuple(t) not in stood:
            on(first, job.rates.get(tuple(t)) or belt)
    drops = {}
    for _q, _name, _g, key, tile in tree.drops:
        drops.setdefault(key, []).append(tile)
    for key, tile, _m in tree.mines:
        drops.setdefault(key, []).append(tile)
    for key, _rect in dict.fromkeys(job.sources.get(tree.me, ())):
        put = job.puts.get(key)
        flow = (put.flow if put is not None else None) or job.rates.get(key) or belt
        tiles = drops.get(key)
        if not tiles:
            on(first, flow)
        for tile in tiles or ():
            on(at.get(tile, first), flow / len(tiles))
    # each state after the states that feed it
    carried = tree.carried()
    kids = {s: ([c for c in _children(tree.succ[s]) if c is not None] if s in tree.succ else [])
            + carried.get(s, []) for s in every}
    left = {s: 0 for s in every}
    for s in every:
        for c in kids[s]:
            if c in left:
                left[c] += 1
    order, ready = [], [s for s in every if not left[s]]
    while ready:
        s = ready.pop()
        order.append(s)
        for c in kids[s]:
            if c in left:
                left[c] -= 1
                if not left[c]:
                    ready.append(c)
    ends = {s for s, i in list(tree.sink_at.items()) + [(s, i) for i, s in tree.also.items()]
            if not isinstance(job.goals[i], Tap)}
    # a carry hop is one hand: its root takes what the branch below asks, the hand's rate at
    # most (review, sink-driver 2: uncapped, and counted as a splitter's output where it stood
    # beside one belt child, a hop's branch was given half the belt whatever its hand passes)
    hop = _root_rates(tree)
    hopped = {c for cs in carried.values() for c in cs}
    need = {}
    for s in reversed(order):
        d = sum(r for _n, r in asks.get(s, ())) + sum(need.get(c, 0.0) for c in kids[s])
        if s in ends or (not kids[s] and s in tree.rides):
            d = INF
        need[s] = min(d, hop.get(s, 0.0)) if s in hopped else d
    got, flow_in = {}, {}
    for s in order:
        x = min(belt, flow_in.get(s, 0.0) + come.get(s, 0.0))
        for name, r in asks.get(s, ()):
            take = min(x, r)
            x -= take
            got[name] = got.get(name, 0.0) + take
        # the carry hands that pick here take theirs as a tap's hand does, the belt runs on
        # with the rest: one child all of it, a splitter's two half each
        for c in carried.get(s, ()):
            take = min(x, need[c])
            flow_in[c] = flow_in.get(c, 0.0) + take
            x -= take
        cs = [c for c in kids[s] if c not in hopped]
        if len(cs) == 1:
            flow_in[cs[0]] = flow_in.get(cs[0], 0.0) + x
        elif len(cs) == 2:
            a, b = cs
            flow_in[a] = flow_in.get(a, 0.0) + min(need[a], max(x / 2, x - need[b]))
            flow_in[b] = flow_in.get(b, 0.0) + min(need[b], max(x / 2, x - need[a]))
    return got, want


def _thin(before, after, name, job):
    """Is a splitter's branch placed for machine ``name``'s hands too thin (``before`` and
    ``after``: the tree without and with it)? -> None where it is kept: the hands it serves get
    their share (what the machine's hands ask more with them than without) and no other
    machine's hands get less than they did. Else (what the machine gains, what the new hands
    ask, the machines that would lose)."""
    was, now = _hand_flows(before, job), _hand_flows(after, job)
    if was is None or now is None:
        return None
    eps = 1e-6
    gain = now[0].get(name, 0.0) - was[0].get(name, 0.0)
    ask = now[1].get(name, 0.0) - was[1].get(name, 0.0)
    lose = sorted(n for n, v in was[0].items() if n != name and now[0].get(n, 0.0) < v - eps)
    if gain >= ask - eps and gain > eps and not lose:
        return None
    return gain, ask, lose


def _starves(before, after, job):
    """Does a splitter's branch (``before`` and ``after``: the tree without and with it) leave
    a machine's hands less than they had (``_hand_flows``)? The machines that lose."""
    was, now = _hand_flows(before, job), _hand_flows(after, job)
    if was is None or now is None:
        return []
    return sorted(n for n, v in was[0].items() if now[0].get(n, 0.0) < v - 1e-6)


def _fill(tree, i, job, me, hosts, met, tapped, table, limit, log, no_stub, avoid=frozenset()):
    """More hands for machine ``i`` until one of its options is whole (5.0 step 2.3): legs
    from the tree's leaves (the belt runs on along the machine and round it, past the hand
    it has: a ring of hands, a 1x1 chest wrapped, by a tunnel under it where the way round is
    shut), and where no leaf gets one, from a splitter cut into the tree: a branch of its own
    for each hand still lacking. Each leg ends at the nearest tile that gives a hand an option
    still lacks.

    A splitter's branch is kept only where it carries its hands' share (the finish, W5:
    ``_thin``, flow per branch by ``_hand_flows``): the hands it serves get what they ask and
    no other machine's hands get less. A splitter halves what reaches it, so a branch cut in
    ahead of a belt end of the net gets half at most, while one whose other output only feeds
    more hands of the same chest gets whatever those leave. A branch that is too thin is not
    placed and the next cheapest splitter is tried (``SPLIT_TRIES`` of them).

    Where no leg finds a hand the set stays as it is, and ``tree.short`` says what it carries
    and what stood on the machine's rings, or that the branches were too thin (place what fits,
    D2). -> the tree.

    fk (N2, M17): a set left short where the legs of this fill placed a belt piece of the net on
    the machine's own near ring (a tunnel's exit, a belt passing: a tile a hand would stand on)
    is filled once more from the tree it started from, those tiles kept off for belts
    (``avoid``); the fill that carries more is kept."""
    # TEST: N2 a machine whose fill placed a tunnel exit on its own near ring gets the hand there
    goals = job.goals
    goal = goals[i]
    name = job.nets[me - 1]
    if goal.options is None:
        return tree
    start = tree
    while True:
        have = goal.have(tree)
        ends = [s for s, j in tree.sink_at.items() if j == i]
        if i in tree.also:
            ends.append(tree.also[i])
        if goal.done(have) or any((s[0], s[1]) in (tapped or {}).get(i, ()) for s in ends):
            tree.short.pop(i, None)
            return tree
        new = got = thin = None
        banned = set()
        for splits in ((False,) if job.rates or job.straight else (False, True)):
            for _try in range(SPLIT_TRIES if splits else 1):
                sp = _spec(tree, hosts, goals, table, False, met, tapped)
                if avoid:
                    sp.extra = set(sp.extra) | set(avoid)
                sp.no_stub = no_stub or bool(job.rates) or job.no_stub or job.straight
                sp.ug_side = bool(getattr(job, "ug_side", False))
                sp.straight = job.straight
                rows = [r for r in _tree_starts(tree, splits=splits, sp=sp, job=job,
                                                targets=[i], fill=i)
                        if r[2] not in banned]
                hows = _hows(rows)
                stubbed = tree.stub_targets()
                sp.no_jump = {st for st, _g0, how in rows
                              if how[0] == "leaf" and how[1] in stubbed}
                sp.no_jump |= _kept_leaves(tree, rows)
                sp.no_turn = sp.no_jump | sp.carry
                starts = [(st, g0) for st, g0, _how in rows]
                if not starts:
                    break
                how = None
                for sp.far in _far_rungs(job, goals, [i]):
                    got = _leg_room(sp, starts, hows, [i], limit, job)
                    if got is None:
                        continue
                    how = hows[got[0][0][0]]
                    new = _attach(tree, got[0], how, got[1], goals, sp.entries, tapped,
                                  sp.hops, far=sp.far)
                    if new is not None:
                        break
                if new is None or how[0] not in ("split", "split_end", "out"):
                    break
                bad = None if job.branch else _thin(tree, new, goal.name, job)
                if bad is None:
                    break
                # the branch does not carry its hands' share: not placed, the next splitter
                thin, new = bad, None
                banned.add(how)
            if new is not None:
                break
        if new is None and not avoid and tree is not start:
            # (fk) this fill's own belt pieces on the machine's near ring, not its hands
            hands = {q for q, *_r in tree.taps}
            held = {q for q in goal.rings()[1]
                    if q in tree.tiles() and q not in start.tiles() and q not in hands}
            if held:
                log2 = []
                again = _fill(start, i, job, me, hosts, met, tapped, table, limit, log2,
                              no_stub, frozenset(held))
                if goal.carried(goal.have(again)) > goal.carried(have) + 1e-9:
                    log.extend(log2)
                    log.append(f"{name}: {goal.name} filled again with its ring kept off for "
                               f"belts ({len(held)} tile{'s' if len(held) > 1 else ''})")
                    return again
        if new is None:
            tree.short[i] = {"have": have, "carried": goal.carried(have),
                             "rings": _ring_state(tree, goal)}
            if thin is not None:
                tree.short[i]["thin"] = thin
            log.append(f"{name}: {goal.name} keeps {sum(have.values())} hands (no more fit)"
                       + (f": a splitter's branch would carry {thin[0]:.2f}/s of the "
                          f"{thin[1]:.2f}/s its hands ask" if thin is not None else ""))
            return tree
        tree = new
        log.append(f"{name}: +{goal.name}, more hands ({got[2]:.2f})")


def _under_of(job, drv):
    return drv[0] == "source" and drv[1] in job.under


def _mine_of(job, drv):
    """``LaneJob.mines``' row of a driver machine that drops on a tile itself, or None."""
    return job.mines.get(drv[1]) if drv[0] == "source" else None


def _mine_order(drivers, job, me):
    """``drivers`` with the machines that drop on a tile themselves (drills) nearest the tree
    first (the finish, W6): the belt ends and the machines a hand empties as they come, then
    the drills, each the one whose drop tile lies nearest what is chosen so far (the goals,
    the belt ends, the drop tiles before it). A row of drills then joins tile by tile, each
    straight into the back of the one before: one belt through their drop tiles."""
    mines = [d for d in drivers if _mine_of(job, d) is not None]
    if not mines:
        return drivers
    out = [d for d in drivers if _mine_of(job, d) is None]
    goals = [job.goals[i] for i in job.goals_of(me)]
    near = [tuple(d[1]) for d in out if d[0] == "start"]

    def dist(d):
        t = job.mines[d[1]][0]
        return min([g.h(t[0], t[1]) for g in goals]
                   + [abs(t[0] - u[0]) + abs(t[1] - u[1]) for u in near] + [INF])
    left = list(mines)
    while left:
        d = min(left, key=dist)            # the first of equals, in the job's order
        left.remove(d)
        out.append(d)
        near.append(job.mines[d[1]][0])
    return out


def _offers(tree, job, drv, short=()):
    """([hands] to try in turn, {hand: price}) for the next drop of driver machine ``drv``,
    by its hand options (``LaneJob.puts``); (None, None) for a driver with none. ``short``:
    the machines whose long set did not fit whole (``_route_tree``): short hands first."""
    if drv[0] != "source" or drv[1] not in job.puts:
        return None, None
    offers = job.puts[drv[1]].offers(_puts_of(tree, drv[1]))
    if not offers:
        return None, None
    hands = tuple(sorted(offers, key=lambda n: (armsmod.REACH.get(n, 1), n)))
    # the short hands first, the long ones too where no short one routes (``far_last``); a
    # driver in ``hands_of`` is offered every hand at once, each at its price (as ``rungs``),
    # and so is one a set of long hands alone serves (``Put.far_now``)
    # (not on a through belt, ``LaneJob.thru``: a long set's drops all land on the one lane a
    # long hand reaches, the lane the belt end then has to stay off; short first, as before
    # the set was priced, lets a stub take the drop and the belt end side-load onto it)
    near = tuple(n for n in hands if armsmod.REACH.get(n, 1) == 1)
    return ([near, hands] if job.far_last and near and near != hands
            and drv[1] not in job.hands_of
            and (drv[1] in short or job.thru or not job.puts[drv[1]].far_now())
            else [hands]), offers


def _join(tree, drv, job, me, hosts, met, tapped, table, limit, no_stub, short=()):
    """One more driver attached to the tree (``_route_net``'s driver step): the lane with no
    room for its flow masked first, then the other's, then none. -> (why, tree, cost): why is
    "" and the tree the new one, or why says what failed ("has no way out", "cannot reach the
    net", "breaks the lanes") and the tree is None."""
    goals = job.goals
    # the lane with no room for this driver's flow at the goals (``end_loads``) is kept from
    # it: the entries onto that lane are masked first, then the other lane's (a branch that
    # side-loads on downstream moves its lanes: where the items end up is judged after the
    # leg, by the trace), then none (the rates report then says the lane is too thin)
    want = _full_lanes(tree, job, drv)
    token = drv[1] if drv[0] == "source" else tuple(drv[1])
    hows, best, sp = {}, None, None
    # a machine with hand options: every hand an option still takes, each at its price
    offered, prices = _offers(tree, job, drv, short)
    masks = [want, want ^ 3, 0] if want else [0]
    plain = not job.rates and bool(job.cap)
    for full in masks:
        got = None
        sp = _spec(tree, hosts, goals, table, True, met, tapped, full, drv)
        sp.no_stub = no_stub or job.no_stub or job.straight
        sp.ug_side = bool(getattr(job, "ug_side", False))
        sp.straight = job.straight
        rows_of = {}
        for hands in (offered or job.rungs(drv[1] if drv[0] == "source" else None)):
            rows = _driver_starts(tree, sp, drv, hands, prices,
                                  _mine_of(job, drv), under=_under_of(job, drv))
            if job.straight:  # a straight net's later drivers hand onto its one belt
                rows = [r for r in rows if r[2][0] in ("drop_attach", "mine_attach")]
            if full:          # a drop straight onto a masked lane is no start either
                rows = [r for r in rows if not _drop_masked(tree, sp, r[2], full)]
            starts = [(st, g0) for st, g0, _how in rows]
            hows = hows or _hows(rows)
            sp.no_turn = {st for st, _g0, how in rows if how[0] in ("drop", "mine")}
            if not starts:
                continue
            # into the tree, or a goal not met yet: a machine the tree taps already gets no
            # second hand from this driver's own belt (the tap's ``k`` sized its hands)
            done_taps = {j for j in tree.met() if isinstance(goals[j], Tap)}
            # (nor is a belt end the tree meets by the end's own belts behind it,
            # ``Standing.behind``: its own tile is free, and no second belt goes there)
            done_taps |= {j for st_, j in tree.sink_at.items() if isinstance(goals[j], Fixed)
                          and (st_[0], st_[1]) != goals[j].tile}
            targets = [j for j in job.goals_of(me) if j not in done_taps]
            for sp.far in _far_rungs(job, goals, targets):
                got = _leg_clear(sp, starts, _hows(rows), targets, limit)
                if got is not None:
                    break
            if got is not None:
                rows_of = _hows(rows)
                break
        if got is None:
            continue
        path, i, gcost = got
        new = _attach(tree, path, rows_of[path[0][0]], i, goals, sp.entries, tapped, sp.hops,
                      far=sp.far)
        if new is None:
            best = best or (None, got, sp)
            continue
        new.how_in = rows_of[path[0][0]]
        new.fill = _filled(tree, path, rows_of[path[0][0]], sp)
        if want and full and job.rates and \
                all(want >> ln & 1 for ln in new.end_lanes(token) or [-1]):
            best = best if best is not None and best[0] is not None else (new, got, sp)
            continue          # its items reach the full lane after all: the other mask
        if plain:
            # 5.0 step 2.3: a plain net's drop lanes, counted on the tree as it now stands (a
            # turn into a drop-fed belt moves the earlier drop's lane, ``_settle_loads``)
            _add_load(new, job, drv, new.fill, tree)
            if job.thru and drv[0] == "start" and full and \
                    any(v > job.cap + 1e-9 for v in _thru_loads(new, job, True)):
                # the through flow landed on a lane the drops leave no room on: kept for
                # where no mask does better
                best = best if best is not None and best[0] is not None else (new, got, sp)
                continue
            over = _over(new, job, drv)
            if over and over != 3 and (full or len(masks) == 1):
                # the join left one lane with more of this machine's drops than it carries
                # and the other with room: kept for where no mask does better, and the
                # entries onto that lane masked next (then the other's)
                best = best if best is not None and best[0] is not None else (new, got, sp)
                if not full:
                    masks += [over, over ^ 3]
                continue
        best = (new, got, sp)
        break
    if not hows:
        return "has no way out", None, 0.0
    if best is None:
        return "cannot reach the net", None, 0.0
    new, got, sp = best
    if new is None:
        return "breaks the lanes", None, 0.0
    # 5.0 step 3: how it joined (``LaneTree.legs``): its start, its last two states, the goal
    new.how_in = (new.how_in, tuple(p[:4] for p, _m in got[0][-2:]), got[1])
    if job.rates:
        new.loads = new.end_loads(job.rates)
    _extend_rides(new, sp, [])
    return "", new, got[2]


def _joined_part(before, after):
    """What a driver's join added (``LaneTree.joined``): (its own states, its drops, whether its
    leg ended at a goal)."""
    old = set(before.states())
    states = frozenset(s for s in after.states() if s not in old)
    drops = tuple(d for d in after.drops if d not in before.drops)
    at_goal = len(after.met()) > len(before.met())
    return states, drops, at_goal, tuple(m for m in after.mines if m not in before.mines)


def _detach_driver(tree, n, goals):
    """The tree without driver ``n``'s join (``LaneTree.joined``): its belts and its hand. None
    where its leg met a goal, rides a host, or another join runs into it."""
    part = tree.joined.get(n)
    if part is None:
        return None
    states, drops, at_goal, mines = part
    if at_goal or states & tree.rides:
        return None
    for s, mv in tree.succ.items():
        if s not in states and any(c in states for c in _children(mv)):
            return None                    # another driver's belt runs into this one's
    tiles = {(s[0], s[1]) for s in states}
    if any(d_[4] in tiles for d_ in tree.drops if d_ not in drops) or \
            any(m[1] in tiles for m in tree.mines if m not in mines):
        return None                        # another driver's hand drops onto this one's belt
    t = tree.copy()
    for c in states:
        for d_ in (t.succ, t.lanes, t.roots, t.sink_at, t.edir_at, t.terminal, t.feeds_in):
            d_.pop(c, None)
    t.drops = [d_ for d_ in t.drops if d_ not in drops]
    t.mines = [m for m in t.mines if m not in mines]
    t.reserved = {g[0] for g in t.taps} | {d_[0] for d_ in t.drops}
    del t.joined[n]
    t.touch()
    if t.overlaps() or not t.propagate() or not t.goals_ok(goals):
        return None                        # (a tree places nothing over itself: ``overlaps``)
    return t


def _reroute_drivers(tree, drivers, job, me, hosts, met, tapped, table, limit, log, no_stub,
                     short=()):
    """Reroute rounds over the drivers attached after the first (``LaneJob.rounds``): each
    one's join taken up (``_detach_driver``) and attached again by the same step, kept where the
    tree's cost falls. -> the tree."""
    name = job.nets[me - 1]
    tree.pending = True
    for _round in range(job.rounds):
        better = False
        for n, drv in enumerate(drivers[1:]):
            cut = _detach_driver(tree, n, job.goals)
            if cut is None:
                continue
            why, new, _gcost = _join(cut, drv, job, me, hosts, met, tapped, table, limit,
                                     no_stub, short)
            if why or new.cost() >= tree.cost() - 1e-9:
                continue
            new.joined[n] = _joined_part(cut, new)
            label = drv[1] if drv[0] == "source" else f"the belt at {drv[1][0]},{drv[1][1]}"
            log.append(f"{name}: reroute {label}: {tree.cost():.1f} -> {new.cost():.1f}")
            tree, better = new, True
        if not better:
            break
    return tree


def _delta(a, b):
    """What tree ``b`` has more than ``a``, by ``LaneTree.counts``."""
    ca, cb = a.counts(), b.counts()
    return {k: cb[k] - ca[k] for k in cb}


def _seed(tree, st, job, me):
    """5.0 step 3: ``tree`` made of what stands of net ``me`` (``Standing``): every belt a state
    with the move its carrier makes (step, side-load, tunnel, splitter), the roots where its
    drivers come on (a driver belt end, a hand's drop), its hands as drops, taps and links, and
    the job's goals it meets. The lanes are then the table's (``propagate``), as for a tree the
    search placed. -> (why it is no tree the search can go on from, or ""; the drivers that
    stand in it: a belt end's tile, a machine's key; the (driver, consumer) pairs its hands
    link)."""
    goals = job.goals
    at = {t: (h, kind) for t, h, kind in st.belts}
    if len(at) != len(st.belts):
        return "two of its carriers stand on one tile", set(), set()
    tree.lent = frozenset(st.lent)
    half, feeds, out, exit_of, under = {}, {t: [] for t in at}, {}, {}, {}
    for t, (h, kind) in at.items():
        if kind == "splitter":
            half[t] = next((m for m in (_step(t, (h + 1) % 4), _step(t, (h + 3) % 4))
                            if at.get(m) == (h, "splitter")), None)
            if half[t] is None:
                return "half a splitter", set(), set()
    fed_by = {}
    for t, (h, kind) in at.items():
        if kind != "splitter":
            f = _step(t, h)
            if at.get(f) == (h, "splitter"):
                fed_by.setdefault(f, []).append(t)
    if st.must_keep:
        # a seed's splitter that nothing feeds yet (the player pinned the splitter alone): one
        # belt behind a half, the first that is free, for the drivers to come in by
        for t in sorted(half):
            m = half[t]
            if t > m or fed_by.get(t) or fed_by.get(m):
                continue
            h = at[t][0]
            b = next((_step(n, (h + 2) % 4) for n in (t, m)
                      if _step(n, (h + 2) % 4) not in at
                      and tree.free(_step(n, (h + 2) % 4))), None)
            if b is None:
                return "a splitter with no room behind it for a feed", set(), set()
            at[b] = (h, "belt")
            feeds[b] = []
            fed_by.setdefault(_step(b, h), []).append(b)
    for t, (h, kind) in list(at.items()):
        if kind == "ug_in":
            for k in range(1, 12):
                got = at.get(_step(t, h, k))
                if got is not None and got[0] == h and got[1] in ("ug_in", "ug_out"):
                    if got[1] == "ug_out":
                        exit_of[t] = _step(t, h, k)
                    break
            if t not in exit_of:
                return "an underground entrance with no exit", set(), set()
            continue
        f = _step(t, h)
        if f not in at:
            continue
        fh, fk = at[f]
        if fk == "splitter":
            if fh != h:
                continue
        elif fh == (h + 2) % 4 or _entry(fk, fh, h, [h]) is None:
            continue
        feeds[f].append((h, t))
        out[t] = f
    if set(exit_of.values()) != {t for t, (_h, kind) in at.items() if kind == "ug_out"}:
        return "an underground exit with no entrance", set(), set()
    starts = {tuple(t): (h, tuple(ln)) for t, h, ln in job.starts.get(me, ())}
    state = {}
    for t, (h, kind) in at.items():
        if kind == "splitter":
            continue
        fs = [fh for fh, _p in feeds[t]] + st.feeds.get(t, [])
        if kind != "belt":
            state[t] = (t[0], t[1], h, 1 if kind == "ug_out" else 0)
        elif t in starts:
            state[t] = (t[0], t[1], starts[t][0], 0)
        elif at.get(out.get(t), ("", ""))[1] == "splitter":
            state[t] = (t[0], t[1], h, 0)             # a splitter's feed runs its way
        else:                       # a curve arrived the way its one feed comes
            state[t] = (t[0], t[1], fs[0] if len(fs) == 1 and fs[0] != h else h, 0)
    for t, f in out.items():
        h, kind = at[t]
        if kind == "splitter":
            continue                                  # placed from the belt that feeds it
        s = state[t]
        fh, fk = at[f]
        if fk == "splitter":
            # a splitter of one feed and two outputs is the search's own split; one a second
            # belt feeds (a merge, as the tile-state hub placed them) is a split from each feed,
            # and an output nothing takes is None
            n, m = f, half[f]
            if s[2] != h:
                return "a belt that turns into a splitter", set(), set()
            side = 1 if _step(n, (h + 1) % 4) == m else 3
            kids = []
            for o in (n, m):
                c = _step(o, h)
                end = next((i for i in job.goals_of(me) if isinstance(goals[i], Fixed)
                            and goals[i].tile == o and goals[i].edir == h), None)
                if c in state and (h, o) in feeds[c]:
                    kids.append(state[c])
                elif end is not None:
                    # the half stands on a belt end's tile and feeds its consumer's belt
                    c = (o[0], o[1], h, 0)
                    kids.append(c)
                    under[c] = end
                else:
                    kids.append(None)
            if kids == [None, None] and not st.must_keep:
                return "a splitter with no output", set(), set()
            tree.succ[s] = ("split", side, kids[0], kids[1])
        else:
            heads = [x for x, _p in feeds[f]] + ([starts[f][0]] if f in starts else []) \
                + st.feeds.get(f, [])
            via = _entry(fk, fh, h, heads)
            tree.succ[s] = ("step" if via in ("straight", "turn") else "side", state[f])
    if any(not feeds[t] and not feeds[m] for t, m in half.items()):
        return "a splitter nothing feeds", set(), set()
    for t, u in exit_of.items():
        tree.succ[state[t]] = ("jump", state[u])
    if st.must_keep:
        # a seed's belts run on the way they were placed (``_kept_leaves``, ``_tree_starts``)
        tree.kept = {state[t]: h for t, (h, kind) in at.items()
                     if kind == "belt" and t in state}
    # the hands: a drop (a driver machine onto a belt), a tap (a belt into a consumer), a link
    srcs = dict(job.sources.get(me, ()))
    taps = {goals[i].name: i for i in job.goals_of(me) if isinstance(goals[i], Tap)}
    stood, pairs, dropped = set(), set(), {}
    for i in job.goals_of(me):                        # belt ends first: a tap there gives way
        g = goals[i]
        if isinstance(g, Fixed) and g.tile in state and at[g.tile][0] == g.edir \
                and state[g.tile] not in tree.succ:
            s = state[g.tile]
            tree.sink_at[s], tree.terminal[s], tree.edir_at[s] = i, True, g.edir
    for c, i in under.items():
        tree.under.add(c)
        tree.sink_at[c], tree.terminal[c], tree.edir_at[c] = i, True, c[2]
    # a belt end the route met by the end's own belts behind it (``Standing.behind``; the
    # first search rode onto a row's feed belt past its first tile, ``Hosts.alias``: "joins
    # X's own belt of it from the side"): the leaf that points onto one of them is that
    # end's, as a leaf on the end's own tile is. Without it the end read as not met, and a
    # growth placed it a second branch and took up the one that fed it (a driver added to
    # redgreen's gear net: 73 belts placed to two rows that were fed, 11 taken up).
    alias = st.behind
    if alias:
        done = set(tree.sink_at.values())
        for i in job.goals_of(me):
            g = goals[i]
            behind = alias.get((g.tile, g.edir)) if isinstance(g, Fixed) else None
            if not behind or i in done:
                continue
            for t in sorted(state):
                s = state[t]
                if s in tree.succ or s in tree.sink_at or at[t][1] in ("ug_in", "splitter"):
                    continue
                if _step(t, at[t][0]) in behind:
                    tree.sink_at[s], tree.terminal[s], tree.edir_at[s] = i, True, at[t][0]
                    break
    for q, name, direction, arm, pick, drop in st.hands:
        q, pick, drop = tuple(q), tuple(pick), tuple(drop)
        sk = next((k for k, r in srcs.items() if _inside(pick, r)), None)
        tk = next((k for k, i in taps.items() if _inside(drop, goals[i].rect)), None)
        if sk is not None and tk is not None:
            tree.links.append((q, name, _towards(q, pick), arm, sk, tk))
            pairs.add((sk, tk))
            stood.add(sk)
        elif sk is not None and drop in state:
            tree.drops.append((q, name, _towards(q, pick), sk, drop))
            dropped.setdefault(drop, q)
            stood.add(sk)
        elif tk is not None and pick in state:
            tree.taps.append((q, name, direction, tk, arm))
            s, i = state[pick], taps[tk]
            if i in tree.sink_at.values() or i in tree.also:
                pass                                   # a second hand of the same machine
            elif s in tree.sink_at:
                tree.also[i] = s
            else:
                tree.sink_at[s], tree.terminal[s] = i, False
        elif pick in state and drop in state and pick != drop:
            # 5.2.1: a carry hand, from a belt of the net onto another (a branch, a hop)
            tree.drops.append((q, name, _towards(q, pick), ("carry", pick), drop))
            dropped.setdefault(drop, ("carry", q))
        elif not st.partial:
            return f"a hand at {q[0]},{q[1]} that joins no end of it", set(), set()
        tree.reserved.add(q)
    mined = {}
    for key, (tile, m, _hand) in job.mines.items():
        if key in srcs and tile in state and key not in stood:
            tree.mines.append((key, tile, m))      # a drill whose drop tile a belt stands on
            mined.setdefault(tile, key)
            stood.add(key)
    for t, s in state.items():
        h, kind = at[t]
        if kind == "belt" and s not in tree.succ and s not in tree.edir_at and h != s[2]:
            tree.edir_at[s] = h                        # a leaf that turns
        if kind == "ug_out":
            continue
        if t in starts:
            tree.roots[s] = (starts[t][1], ("start", starts[t][0]))
            stood.add(t)
        elif not feeds[t]:
            if t in dropped:
                q = dropped[t]
                kind_ = "drop"
                if isinstance(q, tuple) and q and q[0] == "carry":
                    kind_, q = "carry", q[1]
                init = [EMPTY, EMPTY]
                init[_LI[phys.drop_lane(_towards(q, t) * 4, h * 4)]] = me
                tree.roots[s] = (tuple(init), (kind_, q))
            elif t in mined:
                init = [EMPTY, EMPTY]
                init[_LI[phys.mine_lane(job.mines[mined[t]][1] * 4, h * 4)]] = me
                tree.roots[s] = (tuple(init), ("mine", mined[t]))
            else:
                tree.roots[s] = ((EMPTY, EMPTY), ("stub",))
    tree.touch()
    if set(tree.states()) != set(state.values()) | set(under):
        return "a loop of belts", set(), set()
    belt_drivers = bool(job.starts.get(me))
    for name, i in taps.items():
        if not belt_drivers and srcs and all((sk, name) in pairs for sk in srcs):
            tree.linked.add(i)
    tree.pending = True
    for t, hs in st.feeds.items():
        if t in state:
            tree.feeds_in[state[t]] = [(h, (EMPTY, EMPTY)) for h in hs]
    if st.lanes:
        # what stands on its belts from carriers outside the tree (a lane pair's other net)
        tree.also_on = {state[t]: tuple(v if v == FOREIGN else EMPTY for v in ln)
                        for t, ln in st.lanes.items() if t in state and FOREIGN in ln}
    if not tree.propagate():
        return "its lanes do not hold by the table", set(), set()
    if st.lanes:
        # an end that stands is met as it stands (the judge of the whole route says whether it
        # serves): its need is what its tile holds, so nothing placed after may change that
        for s, i in list(tree.sink_at.items()) + [(s, i) for i, s in tree.also.items()]:
            g = goals[i]
            if getattr(g, "need", None) is not None and \
                    not lanes_ok(_pending(g.need, me), *tree.lanes.get(s, (EMPTY, EMPTY)), me):
                g.need = tuple(tree.lanes.get(s, (EMPTY, EMPTY)))
    if not tree.goals_ok(goals):
        return "its lanes do not hold by the table", set(), set()
    return "", stood, pairs


def _first_ends(left, goals):
    """The goals of ``left`` the next leg may go to: the machines that take least above their
    asks (``Tap.over``) and every goal that is no machine. A machine upstream on a belt takes
    what it can, and the ones behind it lose what it takes above its ask: where A is ahead of B
    and the drivers bring both asks, B is short by A's ``over``. So the tree meets the machines
    in rising ``over`` (one that takes its ask first, an open chest last), and a hand off what
    stands is placed no further up than the ends met before it (``_ahead``). The review of 5.0,
    empirical[6]: a pipe maker into an open chest tapped ahead of the assembler that needed
    the iron left that assembler, and the line behind it, at zero."""
    taps = [i for i in left if isinstance(goals[i], Tap)]
    if not taps:
        return list(left)
    lo = min(goals[i].over for i in taps)
    return [i for i in left if not isinstance(goals[i], Tap) or goals[i].over <= lo + 1e-9]


def _ahead(tree, goals, over):
    """Where a hand for a machine that takes ``over`` above its ask would stand ahead of a
    machine met already that takes less (``_first_ends``): (the own states upstream of such an
    end, the states those ends are met on)."""
    met = list(tree.sink_at.items()) + [(s, j) for j, s in tree.also.items()]
    ends = {s for s, j in met if isinstance(goals[j], Tap) and goals[j].over < over - 1e-9}
    if not ends:
        return set(), set()
    desc, carried = {}, tree.carried()

    def below(s):
        for q, down in _from_ends(tree.succ, carried, s, desc):
            desc[q] = set(down).union(*(desc.get(c, ()) for c in down))
        return desc[s]
    return {s for s in tree.own() if below(s) & ends}, ends


def _tap_standing(tree, job, me, hosts, met, tapped, table, left, log, far=True, only=None):
    """5.0 step 3: a consumer machine within a hand's reach of a tree that stands is fed by the
    inserter move alone, off a belt or an underground end every driver's items pass
    (``LaneTree.trunk``): one hand and no belt, the cheapest leg there is, so it goes before any
    belt leg, and with any hand of the job (``job.hands``: a long one where no short one
    reaches, before a splitter and belts for a short one; the patcher's ``_tap_from`` order).
    A goal of several hands is left to the belt legs. -> the tree, with ``left`` less the goals
    met.

    The finish, W9: offered on a first route too, off what the legs before it placed (``far``
    False there while the net's far row is "last": a short hand only, as its legs go)."""
    goals = job.goals
    name = job.nets[me - 1]
    own = trunk = sp0 = room = None
    for i in [i for i in left if isinstance(goals[i], Tap) and (only is None or i in only)]:
        g = goals[i]
        if g.options is not None and not any(o.count == 1 for o in g.options):
            continue                    # no option of its is one hand: the belt legs'
        # only the belts a hand could reach the machine from: a hand picks one tile (a long
        # hand: two) from where it stands and drops as far the other way, into the machine, so
        # its belt is two tiles (four) from the footprint's row at most (``Tap.hands_at``)
        own = tree.own() if own is None else own
        x0, y0, x1, y1 = g.rect
        m = 4 if "long-handed-inserter" in set(g.inserters) | set(job.hands) else 2
        near = [s for s in own if x0 - m <= s[0] < x1 + m and y0 - m <= s[1] < y1 + m]
        if not near:
            continue
        rungs = [g.inserters]
        # (a machine with hand options, step 2.3, names every hand of its options already)
        if g.options is None and g.k == 1 and set(job.hands) - set(g.inserters):
            rungs.append(tuple(g.inserters) + tuple(n for n in job.hands if n not in g.inserters))
        for hands in rungs:
            gl = goals
            if hands is not g.inserters:
                gl = list(goals)
                gl[i] = Tap(g.name, g.rect, g.nets, g.k, hands, g.reject, g.need)
            if gl is goals:
                sp = sp0 = sp0 or _spec(tree, hosts, gl, table, False, met, tapped)
            else:
                sp = _spec(tree, hosts, gl, table, False, met, tapped)
            sp.far = far
            trunk = tree.trunk() if trunk is None else trunk
            # (a belt below a carry hop feeds one hand's worth: ``_carry_room``)
            room = _carry_room(tree, job) if room is None else room
            new = None
            # (no hand ahead of an end that takes no more than its ask: ``_first_ends``)
            up, at = _ahead(tree, goals, g.over) if g.over > 0 else (set(), set())
            for s in near:
                if s not in trunk or (tree.succ.get(s) or ("",))[0] == "split" or s in up \
                        or s in at:
                    continue
                if room.get(s, INF) < _goal_need(job, i) - 1e-9:
                    continue
                ln = tree.lanes.get(s, (EMPTY, EMPTY))
                # a standing exit's front is its own belt: the hand's fit alone decides there
                # (``_tap_goal``'s exit test is for an exit the leg places)
                if _tap_goal(sp, i, [s[:3] + (0,) + ln]) is None:
                    continue
                new = _attach(tree, [(s + ln, -1)], ("leaf", s), i, gl, sp.entries, tapped,
                              sp.hops, far=far)
                if new is not None and g.options is not None and not g.done(g.have(new)):
                    new = None          # one hand is no option of its: left to the belt legs
                    continue
                if new is not None:
                    new.legs.append(("tap", i, s, _delta(tree, new)))
                    break
            if new is not None:
                tree, own, trunk, sp0, room = new, None, None, None, None
                left.remove(i)
                log.append(f"{name}: +{g.name} (a hand off what stands)")
                break
    return tree


#: the other machine drivers that lead a net's tree once each (``_leads``), nearest its belt
#: ends first
LEAD_TRIES = 3


def _leads(job, me, drivers):
    """[(index in ``drivers``, key)] the machine drivers that may carry the trunk of net ``me``
    in place of the first (target 3): the tree is placed a leg at a time, the first driver's leg
    runs to the goal and the others join it, and no reroute round asks which of them the trunk
    should start at. A net of two or more machines a hand empties with a belt end to reach, its
    flow not balanced over lanes (``rates``), not one straight belt, no through belt; nearest
    the belt ends first."""
    ends = [job.goals[i] for i in job.goals_of(me) if isinstance(job.goals[i], Fixed)]
    own = [n for n, d in enumerate(drivers) if d[0] == "source" and _mine_of(job, d) is None]
    if not ends or len(own) < 2 or not job.rounds or job.rates or job.straight or job.thru:
        return []

    def dist(n):
        x0, y0, x1, y1 = drivers[n][2]
        return min(g.h((x0 + x1 - 1) / 2.0, (y0 + y1 - 1) / 2.0) for g in ends)
    return [(n, drivers[n][1]) for n in sorted(own, key=lambda n: (dist(n), n)) if n]


def _less_than(new, old):
    """Whether tree ``new`` leaves a machine with less than ``old`` does: one more machine short
    of its hand options (``LaneTree.short``) or starved by a splitter, or one short of more."""
    if set(new.starved) - set(old.starved) or len(new.linked) < len(old.linked):
        return True
    for key, row in new.short.items():
        was = old.short.get(key)
        if was is None or row.get("carried", 0.0) < was.get("carried", 0.0) - 1e-9:
            return True
    return False


def _route_net(grid, job, me, hosts, met, costs, limit, log, table, blocked=(), tapped=None,
               no_stub=False, later=frozenset(), extend=None, ranked=True):
    """``_route_tree``; and where a link too short for its flow kept its machines on the tree
    (``_direct_links``; ``extend``: ``LaneJob.legs`` where None) and the belt legs for the
    rest did not route, the net with the link alone, the two machines' lines saying what its
    hands carry (``LaneTree.short``). A tree whose legs went in the order of ``_first_ends``
    and did not route is searched again in the ground's order (``ranked`` False), kept where it
    has fewer problems."""
    extend = job.legs if extend is None else extend
    log1 = []
    tree, problems = _route_tree(grid, job, me, hosts, met, costs, limit, log1, table, blocked,
                                 tapped, no_stub, later, extend, ranked=ranked)
    if not problems and not job.late and lane_lack(tree, job):
        # N2, F1: a lane of the tree is asked more than it carries: the net went onto one lane
        # above where it branches. Once more with the tiles on one lane priced
        late, log2 = job.with_goals(job.goals), []
        late.late = True
        tree2, probs2 = _route_net(grid, late, me, hosts, met, costs, limit, log2, table,
                                   blocked, tapped, no_stub, later, extend, ranked)
        if not probs2 and lane_lack(tree2, job) < lane_lack(tree, job) - 1e-6:
            log.extend(log2 + [f"{job.nets[me - 1]}: onto one lane near its ends (a lane was "
                               f"asked {lane_lack(tree, job):.2f}/s more than it carries)"])
            return tree2, probs2
    if problems and tree.ordered:
        log2 = []
        tree2, probs2 = _route_tree(grid, job, me, hosts, met, costs, limit, log2, table,
                                    blocked, tapped, no_stub, later, extend, ranked=False)
        if len(probs2) < len(problems):
            log1 = log2 + [f"{job.nets[me - 1]}: its ends in the ground's order "
                           f"({'; '.join(problems[:1])} in the order of their asks)"]
            tree, problems, ranked = tree2, probs2, False
    if not problems:
        # (target 3) the trunk is the first driver's leg: each other machine driver leads once
        # (``_leads``), and the cheapest tree that leaves no machine with less is the net's
        name = job.nets[me - 1]
        for n, label in tree.leads[:LEAD_TRIES]:
            log2 = []
            tree2, probs2 = _route_tree(grid, job, me, hosts, met, costs, limit, log2, table,
                                        blocked, tapped, no_stub, later, extend, lead=n,
                                        ranked=ranked)
            if probs2 or tree2.cost() >= tree.cost() - 1e-9 or _less_than(tree2, tree):
                continue
            log1 = log2 + [f"{name}: {label} leads (the tree {tree.cost():.1f} -> "
                           f"{tree2.cost():.1f})"]
            tree = tree2
    elif tree.apart:
        # the review of 5.0 (empirical[3], z4_5): the first driver's leg met a consumer at its
        # own drop, so the stem (upstream of every consumer) was that one belt, walled in by
        # the two machines' hands, and no other driver reached it. A driver that reaches no
        # stem leads in place of the first: its leg is the trunk the others join
        name = job.nets[me - 1]
        for n, label in tree.apart[:LEAD_TRIES]:
            log2 = []
            tree2, probs2 = _route_tree(grid, job, me, hosts, met, costs, limit, log2, table,
                                        blocked, tapped, no_stub, later, extend, lead=n,
                                        ranked=ranked)
            if len(probs2) >= len(problems):
                continue
            log1 = log2 + [f"{name}: {label} leads ({label} reached no stem of the first "
                           f"driver's tree)"]
            tree, problems = tree2, probs2
            if not problems:
                break
    if not (tree.partial and problems):
        log.extend(log1)
        return tree, problems
    log2 = []
    tree2, problems2 = _route_tree(grid, job, me, hosts, met, costs, limit, log2, table,
                                   blocked, tapped, no_stub, later, False, ranked=ranked)
    if len(problems2) >= len(problems):
        log.extend(log1)
        return tree, problems
    name = job.nets[me - 1]
    log.extend(log2)
    for sk, tk in sorted(tree.partial):
        log.append(f"{name}: no belt leg from {sk} to {tk} beside their hands "
                   f"({'; '.join(problems[:2])})")
    return tree2, problems2


def _link_short(tree, job, me):
    """The consumers of ``me`` joined by machine-to-machine hands alone that carry less than
    any of their hand options (the face between the two machines is too short for the flow,
    and no belt leg brings the rest) go into ``tree.short``, like any machine left short."""
    goals = job.goals
    for i in sorted(tree.linked):
        g = goals[i]
        if not isinstance(g, Tap) or g.options is None or not g.flow or i in tree.short:
            continue
        have = {}
        for _q, name, _g, _arm, _sk, tk in tree.links:
            if tk == g.name:
                have[name] = have.get(name, 0) + 1
        if not have or len({sk for *_r, sk, tk in tree.links if tk == g.name}) != 1:
            continue
        (sk,) = {sk for *_r, sk, tk in tree.links if tk == g.name}
        if g.done(have) or sum(have.values()) >= job.link_k.get((sk, g.name), 1):
            continue
        why = f"has no tile left between {sk} and {g.name}, and no belt leg routes beside them"
        tree.short[i] = {"have": have, "carried": g.carried(have), "rings": _ring_state(tree, g),
                         "why": why}
        put = job.puts.get(sk)
        out = {}
        for _q, name, _g, _arm, sk2, _tk in tree.links:
            if sk2 == sk:
                out[name] = out.get(name, 0) + 1
        if put is not None and put.options and not put.done(out) and sk not in tree.short:
            tree.short[sk] = {"have": out, "carried": put.carried(out), "why": why}


def _route_tree(grid, job, me, hosts, met, costs, limit, log, table, blocked=(), tapped=None,
                no_stub=False, later=frozenset(), extend=False, short=frozenset(), lead=0,
                ranked=True):
    """One net's tree over ``hosts``: consumers first (forward legs from the first driver), then
    every other driver attached; ``blocked`` the job's other inserters, ``tapped`` {goal: tiles}
    where they pick; ``no_stub``: no leg squeezes the net onto one lane (a stub), for a net
    whose goals want it on both; ``later``: the goals the first leg does not go to while it has
    another (the search's own second try, below: a first leg that closed with nothing to go on
    from); ``short``: the driver machines whose set of long hands did not fit whole on the
    try before (below, the drivers' other drops): their short hands first; ``lead``: the
    driver that goes first in place of the first (``_leads``; the tree of a try with none says
    which may, ``LaneTree.leads``); ``ranked``: the legs go to the machines that take least
    above their asks first (``_first_ends``; ``LaneTree.ordered`` says whether that narrowed
    any leg). -> (tree, problems)."""
    tree = LaneTree(grid, me, costs, table)
    tree.any_reach = me in job.any_ids
    # the job's other inserters, the tile ahead of every belt end (its consumer's own belt), the
    # other nets' belt ends and the ends of the goals this net has no part in
    tree.blocked_extra = set(blocked) | {_step(g.tile, g.edir) for g in job.goals
                                         if isinstance(g, Fixed)}
    tree.blocked_extra |= {t for other, rows in job.starts.items() if other != me
                           for t, _h, _ln in rows}
    tree.blocked_extra |= {g.tile for g in job.goals if isinstance(g, Fixed) and me not in g.nets}
    # what stands of another id of the job (a seed of a lane pair's other net, ``lanejob.
    # PairSeed``) is that id's: no belt of this tree is placed on it (it is a host once placed)
    tree.blocked_extra |= {t for other, st in job.standing.items() if other != me and st
                           for t, _h, _k in st.belts}
    name = job.nets[me - 1]
    drivers = [("start", t, h, ln) for t, h, ln in job.starts.get(me, ())] + \
        [("source", key, rect) for key, rect in job.sources.get(me, ())]
    drivers = _mine_order(drivers, job, me)
    if job.thru and not job.rates:
        # ``LaneJob.thru``: the machines' tree first, the through belt's end onto it
        drivers = [d for d in drivers if d[0] != "start"] + \
            [d for d in drivers if d[0] == "start"]
    goals = job.goals
    left = job.goals_of(me)
    problems = []
    # 5.0 step 3: what stands of the net is its tree already; the search goes on from it for
    # the ends that do not stand in it (a consumer branches off it, a driver joins it)
    seed, stood, have = job.standing.get(me), set(), set()
    if seed is not None:
        why, stood, have = _seed(tree, seed, job, me)
        if why:
            return tree, [f"{name}: what stands of it is no tree to go on from ({why})"]
    seeded = bool(tree.own())
    # 5.0 step 2: the inserter move from a driver machine straight into a consumer machine, the
    # cheapest leg there is, first; the tree is searched for the ends it leaves apart
    direct = _direct_links(grid, job, me, drivers, set(blocked) | set(tree.tiles()), have,
                           extend)
    if direct is not None:
        links, ridden, linked, drivers, tree.partial = direct
        tree.links += links
        tree.ridden = [p for p in ridden if p not in have]
        tree.linked |= linked
        tree.reserved |= {mv[0] for mv in tree.links}
        tree.touch()
    left = [i for i in left if i not in tree.met()]
    leads = []
    if not seeded and left:
        if lead:
            drivers = [drivers[lead]] + drivers[:lead] + drivers[lead + 1:]
        else:
            leads = _leads(job, me, drivers)
    # the drivers still to join: all but the first, or all that do not stand in the tree
    rest = [d for d in drivers if (d[1] if d[0] == "source" else tuple(d[1])) not in stood] \
        if seeded else drivers[1:]
    # the net's own later drivers' belt ends: theirs until they attach
    tree.blocked_extra |= {d[1] for d in rest if d[0] == "start"}
    # the review of 5.0 (builder-growth[1]): an end that stands is met by any one hand of it,
    # but it stands whole only with one of its hand options whole (a wide net's chest asked
    # four hands; with one carrier of its branch gone, one hand was left and the growth said
    # nothing). The ends that stand with less are filled as a first route fills them (``_fill``,
    # a driver's other drops below), and what does not fit is ``tree.short`` (an end another
    # net's hand serves too, or one a machine-to-machine hand joins, is counted by neither:
    # left as it stands)
    lent = {tk for _sk, tk in job.shared} | {mv[5] for mv in tree.links}
    lacking = [i for i in job.goals_of(me) if isinstance(goals[i], Tap)
               and goals[i].options is not None and i in tree.met() and i not in tree.linked
               and goals[i].name not in lent and not goals[i].lent
               and not goals[i].done(goals[i].have(tree))] if seeded else []
    gave = {sk for sk, _tk in job.shared} | {mv[4] for mv in tree.links}
    owing = seeded and any(
        job.puts.get(k) is not None and k not in gave and _drops_of(tree, k)
        and not job.puts[k].done(_puts_of(tree, k)) and job.puts[k].offers(_puts_of(tree, k))
        for k, _r in job.sources.get(me, ()))
    if not left and (direct is not None or seeded) and not (seeded and rest) \
            and not lacking and not owing:
        if not extend:
            _link_short(tree, job, me)
        return tree, problems
    if not drivers:
        return tree, [f"{name}: no driver"]
    first = not seeded
    no_end = False
    # 5.0 step 3: the starts of a tree that stands whose cheapest leg did not attach (a
    # splitter's half on the tile its hand would take): the leg is searched again without them
    banned, broke = set(), None
    thin_ban, thin_ok = set(), False
    tree.pending = bool(rest)
    if seeded and left:
        tree = _tap_standing(tree, job, me, hosts, met, tapped, table, left, log)
    order = []
    # the review of 5.0, empirical[6]: the machines that take least above their asks first
    # (``_first_ends``)
    ordered = False
    while left:
        pool = _first_ends(left, goals) if ranked else list(left)
        if not first and not seeded and not job.rates and not job.straight:
            # the finish, W9: the hand-only tap on a first route too: a machine a hand reaches
            # from a belt the legs before it placed gets that hand and no belt
            tree = _tap_standing(tree, job, me, hosts, met, tapped, table, left, log,
                                 far=not job.far_last, only=set(pool))
            if not left:
                break
            pool = _first_ends(left, goals) if ranked else list(left)
        ordered = ordered or len(pool) < len(left)
        sp = _spec(tree, hosts, goals, table, False, met, tapped)
        # a net balancing its drivers' flow over its lanes (``rates``) places no stub on its stem:
        # a stub there squeezes everything attached upstream onto one lane, which the loads
        # counted at the attachments would not see
        sp.no_stub = no_stub or bool(job.rates) or job.no_stub or job.straight
        sp.ug_side = bool(getattr(job, "ug_side", False))
        sp.straight = job.straight
        # a waypoint first: everything downstream carries what it gathers there
        ways = [i for i in left if isinstance(goals[i], Way)]
        got, hows = None, {}
        offered, prices = _offers(tree, job, drivers[0], short) if first else (None, None)
        for hands in ((offered or
                       job.rungs(drivers[0][1] if drivers[0][0] == "source" else None))
                      if first else [()]):
            # (the finish, W9: a splitter's half on a belt end's tile, ``split_end``, is
            # offered to a first route as to a tree that stands)
            ends = {goals[i].tile: goals[i].edir for i in left
                    if isinstance(goals[i], Fixed)} if not no_end else None
            rows = _driver_starts(tree, sp, drivers[0], hands, prices,
                                  _mine_of(job, drivers[0]),
                                  under=_under_of(job, drivers[0])) if first else \
                _tree_starts(tree, splits=not job.rates and not job.straight, ends=ends, sp=sp,
                             job=job, targets=ways or pool)
            if seeded:
                # off a tree that stands, only where every driver's items pass, and no
                # splitter in place of a belt a hand drops onto
                trunk, onto = tree.trunk(), {d[4] for d in tree.drops}
                rows = [r for r in rows if r[2][1] in trunk and r[2] not in banned
                        and (r[2][0] in ("leaf", "out", "carry")
                             or (r[2][3][0], r[2][3][1]) not in onto)]
                # the finish, W9: ends that want the other net of a lane pair aboard
                # (``Standing.lanes``) are branched off where it is; ends none of which wants it
                # (a plain net's new end, its belts a rider shares: the review of 5.0,
                # empirical[1]) off where it is not, or the branch carries it to them
                wants = [FOREIGN in (getattr(goals[i], "need", None) or ())
                         for i in (ways or left)]
                if tree.also_on and all(wants):
                    rows = [r for r in rows if FOREIGN in r[0][4:6]]
                elif tree.also_on and not any(wants):
                    rows = [r for r in rows if FOREIGN not in r[0][4:6]]
            if thin_ban:
                rows = [r for r in rows if r[2] not in thin_ban]
            if not first and not rows and job.rates and not job.straight:
                # more belt ends to reach and no leaf to go on from: a splitter, which keeps both
                # lanes and shares the flow between the branches (a net of several consumer belts)
                rows = _tree_starts(tree, splits=True, sp=sp, job=job, targets=ways or left)
            starts = [(st, g0) for st, g0, _how in rows]
            hows = _hows(rows)
            stubbed = tree.stub_targets()
            sp.no_jump = {st for st, _g0, how in rows if how[0] == "leaf" and how[1] in stubbed}
            sp.no_jump |= _kept_leaves(tree, rows)
            sp.no_turn = {st for st, _g0, how in rows
                          if how[0] in ("drop", "mine", "carry")} | sp.no_jump
            if not starts:
                continue
            # a tap before a belt end where both are met on one state: the end closes the
            # branch, the tap does not (5.0: a chest tapped from the end's own tile); the kernel
            # tries the targets in this order too
            targets = ways or sorted(pool, key=lambda i: not isinstance(goals[i], Tap))
            if first and later:
                targets = [i for i in targets if i not in later] or targets
            for sp.far in _far_rungs(job, goals, targets):
                was, got = got, _leg_room(sp, starts, hows, targets, limit, job)
                if was is not None:
                    # the short rung ran past a machine to a belt end: the long rung's tap on
                    # the way (no dearer a path) is taken first, or the belt would close with
                    # nothing left to start from (a straight pair two tiles off its machines)
                    if got is None or not isinstance(goals[got[1]], Tap) or got[2] > was[2]:
                        got, sp.far = was, False
                    break
                if got is not None and (isinstance(goals[got[1]], Tap) or not any(
                        isinstance(goals[j], Tap) for j in targets)):
                    break
            if got is not None:
                break
        if got is None and thin_ban:
            # no way but a splitter that leaves a machine short: that splitter, then
            thin_ban, thin_ok = set(), True
            continue
        if broke is not None and got is None:
            problems.append(f"{name}: the lanes break at {broke}")
            log.append(problems[-1])
            break
        if not hows:
            problems.append(f"{name}: nowhere to start from")
            break
        if got is None:
            problems.append(f"{name}: cannot reach {[goals[i].name for i in left]}")
            log.append(problems[-1])
            break
        path, i, gcost = got
        if hows[path[0][0]][0] == "split_end" and len(path) > 1:
            no_end = True          # a splitter's half is no belt to go on from: without it
            continue
        new = _attach(tree, path, hows[path[0][0]], i, goals, sp.entries, tapped, sp.hops,
                      far=sp.far)
        if new is None and seeded and len(banned) < 16:
            banned.add(hows[path[0][0]])
            broke = goals[i].name
            continue
        if new is None:
            problems.append(f"{name}: the lanes break at {goals[i].name}")
            log.append(problems[-1])
            break
        if first:
            _add_load(new, job, drivers[0], _filled(tree, path, hows[path[0][0]], sp), tree)
            if job.rates:
                new.loads = new.end_loads(job.rates)
        elif not seeded and not job.rates \
                and hows[path[0][0]][0] in ("split", "split_end", "out"):
            # the finish, W10: a splitter cut into a first route halves what passes it, and its
            # half may stand on ground another net is priced on: one that leaves a machine's
            # hands less than they had is not placed while another start reaches the goal, and
            # where none does the tree says who lost (``starved``)
            lost = _starves(tree, new, job)
            if lost and not thin_ok and not job.branch and len(thin_ban) < SPLIT_TRIES:
                thin_ban.add(hows[path[0][0]])
                continue
            new.starved = sorted(set(new.starved) | set(lost))
        new.legs.append(("goal", i, hows[path[0][0]], _delta(tree, new)))
        tree, first, no_end = new, False, False
        banned, broke = set(), None
        thin_ban, thin_ok = set(), False
        left.remove(i)
        order.append(i)
        log.append(f"{name}: +{goals[i].name} ({gcost:.2f})")
        for j in _extend_rides(tree, sp, left):
            left.remove(j)
            log.append(f"{name}: +{goals[j].name} (carried on)")
        if isinstance(goals[i], Tap):
            # 5.0 step 2.3: the machine's other hands, until one of its options is whole
            tree = _fill(tree, i, job, me, hosts, met, tapped, table, limit, log, no_stub)
    for i in lacking:             # after the new ends' legs: a new end before one more hand
        tree = _fill(tree, i, job, me, hosts, met, tapped, table, limit, log, no_stub)
    # (the finish, W11: the rounds below take a tree up and place it again; one that rides
    # nothing is searched as a net alone, the hosts' tiles being ground to it)
    alone = not hosts or not tree.rides
    if left and problems and not first and alone and not job.rates and len(order) > 1 \
            and not seeded:
        # 5.0 overlap: the goals no leg reaches from what the first legs placed: one of those
        # legs taken up and placed after them (``_unstick``); not off a tree that stands,
        # whose legs start only where every driver's items pass
        got, j = _unstick(tree, order, left, job, {}, met, tapped, table, limit, no_stub)
        if got is not None:
            log.append(f"{name}: {', '.join(goals[i].name for i in left)} before "
                       f"{goals[j].name}")
            tree, left, problems = got, [], []
    if left and problems and not first and alone and not job.rates and not seeded \
            and order[0] not in later and set(left) - later:
        # the first leg closed at the nearest belt end with nothing to go on from (a chest two
        # tiles from a row's own belt: one hand, two belts, no straight to cut a splitter into,
        # and ``_unstick`` has no later leg to take up): the net once more with that end not the
        # first leg's, so it is branched to off the belt to another; kept where it reaches all
        log2 = []
        tree2, probs2 = _route_net(grid, job, me, hosts, met, costs, limit, log2, table,
                                   blocked, tapped, no_stub, later | {order[0]}, extend,
                                   ranked=ranked)
        if not probs2:
            log.append(f"{name}: {goals[order[0]].name} not first (nothing to go on from "
                       f"after it)")
            log.extend(log2)
            return tree2, probs2
    alone = not hosts or not tree.rides
    if job.rounds and not first and not problems and alone and not job.rates and not seeded:
        # 5.0 step 1c: the consumers' tree looked at again before any other driver attaches
        # (a branch moved after a driver joined could leave that driver upstream of fewer goals)
        # (not a tree that stands: its branches are built)
        tree = _reroute(tree, job, me, {}, met, tapped, table, limit, log, no_stub)
    apart = []
    for n_drv, drv in enumerate(rest):
        if first:
            break
        # a lane of the net's own may stay EMPTY while any driver attaches; the strict check
        # below says what the drivers did not fill
        tree.pending = True
        if drv[0] == "start":
            tree.blocked_extra = tree.blocked_extra - {drv[1]}
        label = drv[1] if drv[0] == "source" else f"the belt at {drv[1][0]},{drv[1][1]}"
        why, new, gcost = _join(tree, drv, job, me, hosts, met, tapped, table, limit, no_stub,
                                short)
        if why:
            problems.append(f"{name}: {label} {why}")
            if why != "has no way out" and why != "breaks the lanes":
                log.append(problems[-1])
            if why == "cannot reach the net":
                apart.append((n_drv + 1, label))
            continue
        new.joined[n_drv] = _joined_part(tree, new)
        new.legs.append(("driver", drv) + new.how_in[:1] + (_delta(tree, new),) + new.how_in[1:])
        tree = new
        log.append(f"{name}: {label} joins ({gcost:.2f})")
    if job.rounds and not first and not problems and (not hosts or not tree.rides) \
            and not job.rates and len(drivers) > 1 and not seeded:
        # 5.0 step 1c: every other driver's branch looked at again the same way
        tree = _reroute_drivers(tree, drivers, job, me, {}, met, tapped, table, limit, log,
                                no_stub, short)
    # 5.0 step 2.3: a driver machine's other drops, until one of its hand options is whole; one
    # that does not fit is a shortfall (``tree.short``), not a failure
    for drv in ([] if first else list(dict.fromkeys(d for d in drivers if d[0] == "source"))):
        put = job.puts.get(drv[1])
        while put is not None:
            have = _puts_of(tree, drv[1])
            if not _drops_of(tree, drv[1]) or put.done(have) or not put.offers(have):
                break
            tree.pending = True
            why, new, gcost = _join(tree, drv, job, me, hosts, met, tapped, table, limit,
                                    no_stub, short)
            if why and drv[1] not in short and put.long_part(have):
                # (target 3) a set of long hands is taken whole: its other hands do not fit,
                # so the net once more with this machine's short hands first; kept where the
                # machine then puts more on the net and nothing else is lost
                log2 = []
                tree2, probs2 = _route_tree(grid, job, me, hosts, met, costs, limit, log2,
                                            table, blocked, tapped, no_stub, later, extend,
                                            frozenset(short) | {drv[1]}, lead, ranked)
                if len(probs2) <= len(problems) and \
                        put.carried(_puts_of(tree2, drv[1])) > put.carried(have) + 1e-9:
                    log.append(f"{name}: {drv[1]} short hands first (its "
                               f"{sum(have.values())} long hands of a set did not fit whole: "
                               f"{why})")
                    log.extend(log2)
                    return tree2, probs2
            if why:
                tree.short[drv[1]] = {"have": have, "carried": put.carried(have), "why": why,
                                      "rings": _ring_state(tree, drv[2])}
                log.append(f"{name}: {drv[1]} keeps {sum(have.values())} hands ({why})")
                break
            tree = new
            log.append(f"{name}: {drv[1]}, one more hand ({gcost:.2f})")
    tree.pending = False
    if not first and not tree.goals_ok(goals, strict=True):
        short = [goals[i].name for s, i in tree.sink_at.items()
                 if not tree.copy().goals_ok(goals, strict=True)]
        problems.append(f"{name}: its drivers do not fill the lanes {sorted(set(short))} ask")
    ov = tree.overlaps()
    if ov:              # every step refuses such a tree; a net is never routed over itself
        problems.append(f"{name}: two of its carriers share {ov[0][0]},{ov[0][1]}")
    tree.leads = leads
    tree.apart = apart if not seeded else []
    tree.ordered = ordered
    return tree, problems


# -- the augmenting run (the finish, W14: width) --------------------------------------------------
#: searches a run gets when what the leg found overlaps its own start or end
AUG_TRIES = 6



def route(grid, job, hosts=(), costs=None, limit=60000, orders=None):
    """Route ``job`` on ``grid`` (a steiner Grid: the ground; the hosts' tiles blocked in it or
    not), ``hosts`` [(tile, heading, kind, (L, R))] the standing carriers (their lanes as ids:
    FOREIGN for another design's, the job's ids where a net of the job already stands). Every
    order of the job's nets (``orders``: a list of id tuples to try instead; at most 6), each net
    a tree over the ones before it; the cheapest result with the fewest problems. -> Result."""
    t0 = time.time()
    table = phys.table()
    ids = job.ids()
    if orders is None:
        orders = list(itertools.permutations(ids))[:6]
    best = None
    info = hosts if isinstance(hosts, Hosts) else None
    if info is not None:
        # the finish, W11: other nets' carriers: what each machine end may share and must not
        # pick from (``Tap.lent``, ``Tap.no_pick``)
        for g in job.goals:
            if isinstance(g, Tap):
                g.lent = dict(info.lent.get(g.name, {}))
                g.no_pick = info.no_pick.get(g.name, frozenset())
    for order in orders:
        log, problems, trees = [], [], {}
        items = list(hosts)
        met, behind, blocked, tapped = {}, {}, set(), {}
        if info is not None:
            tapped = {i: set(g.lent) for i, g in enumerate(job.goals)
                      if isinstance(g, Tap) and g.lent}
        for me in order:
            hs = build_hosts(items, lambda t: not grid.blocked(t), behind=behind) if items else {}
            if hs and info is not None:
                hs = _usable(hs, info, me, job.goals, met)
            tree, probs = _route_net(grid, job, me, hs, met, costs, limit, log, table, blocked,
                                     tapped)
            k = costs or COSTS
            # (on hard ground only: over a negotiation round's soft ground a goal left
            # unreached is the round's business, and the search again there was a third of
            # a dense unit's legs)
            if carry_on(k) and not getattr(grid, "soft", None) and \
                    any(w in p for p in probs for w in _UNREACHED):
                # 5.2.1: a net the hands as carriers leave with goals unreached (their hops
                # took the room the later legs needed: mall-shared's fe in its 2-tile
                # corridor) is searched again without them; the one with fewer problems stays,
                # so no net fails that routes with ``carry=off``
                log2 = []
                tree2, probs2 = _route_net(grid, job, me, hs, met,
                                           dict(k, carry=None, long_carry=None), limit, log2,
                                           table, blocked, tapped)
                if len(probs2) < len(probs):
                    tree, probs = tree2, probs2
                    log.extend(log2)
            if any("do not fill the lanes" in p for p in probs) and \
                    any(how[0] == "stub" for _i, how in tree.roots.values()):
                # a stub on the way to the consumers squeezed the net onto one lane, and no
                # driver attaching upstream can fill the other again: once more without stubs
                log2 = []
                tree2, probs2 = _route_net(grid, job, me, hs, met, costs, limit, log2, table,
                                           blocked, tapped, no_stub=True)
                if len(probs2) < len(probs):
                    tree, probs = tree2, probs2
                    log.extend(log2)
            trees[me] = tree
            problems += probs
            riders = {(s[0], s[1]): tree.lanes.get(s, (EMPTY, EMPTY)) for s in tree.rides}
            items = [(t, h, k, riders.get(t, ln)) for t, h, k, ln in items] + tree.hosts()
            behind.update(tree.behind())
            blocked |= {q for q, *_r in tree.taps + tree.drops + tree.links}
            for s, i in list(tree.sink_at.items()) + [(s, i) for i, s in tree.also.items()]:
                if isinstance(job.goals[i], Fixed):
                    met[(s[0], s[1])] = i
                else:
                    tapped.setdefault(i, set()).add((s[0], s[1]))
        if not problems:
            _prune_stubs(trees, table)
        cost = round(sum(t.cost() for t in trees.values()), 3)
        key = (len(problems), cost)
        if best is None or key < best[0]:
            best = (key, Result(trees, tuple(order), cost, log, problems, 0.0))
    res = best[1]
    res.seconds = round(time.time() - t0, 3)
    return res

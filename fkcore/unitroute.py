"""fkcore.unitroute: one compile unit's nets negotiated for ground (router 5.0, PLAN-ROUTER
step 4; the finish design's W8).

PathFinder: every net of the unit is routed as if alone but for a price. On the hard ground (the
layout, what stands, the unit's ribbons and seeded nets, terrain, claims) a belt may go where
another net's route is, paying; the nets that end up on one resource are routed again at a
higher price, and a tile fought over keeps a history that makes it dearer for every net, until no
two nets clash or the round cap is reached. What still clashes then is laid on hard ground, in
order. Nothing here reads a clock: a unit's result is a function of its jobs, its ground and the
fixed order of its nets.

- ``UnitState``: the unit's ``routes`` (net -> carriers), ``how``, ``failed``, what each route
  holds (``holds``), the history ``hist`` {tile: price}, the last round's ``pres`` and the
  count of ``rounds``.
- ``negotiate(state, order, route)``: the rounds, then ``settle``, ``tighten``, ``ordered``.
- ``clashes(state, ends_of)``: the nets on one resource and the tiles they fight over.
- ``settle(state, order, clash, route)``: the nets still clashing, on hard ground, in order.
- ``tighten(state, order, route)``: each net once more on the ground the others left, kept
  where it lays fewer carriers (a net pushed off a tile by a price that is gone by the end).
- ``ordered(state, order, route)``: the unit once in order, kept where that is cheaper.
- ``fits(cat, laid, others, ends)``: a negotiated route against carriers laid after it.
- ``ring_price(rings)``: the static pre-price of the machines' ring tiles.

A resource (PLAN-4.0 N4) is a lane slot ``(x, y, lane)`` for a belt and the tile ``(x, y)`` for
everything else (``holds``). The price is per tile (the search's ``soft`` is): the most of the
tile's slots.

The finish, W10: a machine's ring tiles and the tile a hand stands on are ground like any
other. A hand, a link's hand or a splitter's half may stand on a tile another net's route
holds, paying the tile's price (``lanesearch.LaneTree.soft_at``), and the two nets then clash
there like two belts (an inserter's tile is a resource of ``holds``), so two nets on one
machine settle by price. What no route holds yet has no price, so the first nets of round 0
would take a machine's ring as if they were alone on it: ``ring_price`` is the static
pre-price that stands in for the routes not laid yet (the hands the other nets still ask at
a machine over its free ring tiles), handed in as ``prior``. It replaces the claim pre-pass
(``route._direct_claims``), the arithmetic reserve (``route._leave``) and the group retry.
Other nets' carriers are not hosts here yet (W11).

``route`` is the caller's search: ``route(net, ents, soft) -> (carriers or None, how or why)``
on the ground ``ents`` with the soft prices ``soft`` ({tile: extra cost}, None: hard ground
only). ``fkcore.route`` hands in ``_route_one`` over the unit's jobs.
"""
from __future__ import annotations

from . import fkp as fkpmod

__all__ = ["NEG_ROUNDS", "NEG_PRES", "NEG_GROW", "NEG_HIST", "UnitState", "holds", "tile_of",
           "negotiate", "clashes", "settle", "tighten", "ordered", "fits", "ring_price"]

#: rounds, the price of a tile another net holds (x2 each round), the history a contested tile adds
NEG_ROUNDS, NEG_PRES, NEG_GROW, NEG_HIST = 8, 1.0, 2.0, 1.0
#: passes of ``tighten`` at most (a pass in which no net got shorter is the last)
TIGHTEN_PASSES = 4


def holds(cat, laid):
    """(the resources a net's carriers hold, the resources they forbid another net: those, the
    tiles their belts point into, the tiles their hands reach; their tunnels' spans per axis) --
    ``route._ground``'s and ``route._ug_spans``' rules for one net. PLAN-4.0 N4: a belt's
    resource is a lane slot ``(x, y, lane)`` for each lane its ``net=`` holds (``A|B`` both,
    ``A|`` the left, a V1 net both); everything else (an underground, a splitter, an inserter, a
    front tile, a hand's reach) is the tile ``(x, y)``, and a tile forbidden covers both its
    slots. Two nets holding one belt tile on different lanes do not clash: a rider on a host's
    free lane lays no carrier of its own there (its hold is the slot it rides; a belt laid there
    is an entity and forbids the whole tile)."""
    from . import route as routemod
    on, forbid = set(), set()
    for e in laid:
        ts, fs, hs, _ins = routemod._ent_ground(cat, e)
        if e.name == "transport-belt":
            lanes = fkpmod.net_lanes(e.attrs.get("net"))
            held = [ln for ln in ("L", "R") if lanes is None or lanes.get(ln)]
            on.update((t[0], t[1], ln) for t in ts for ln in held)
        else:
            on.update(ts)
        forbid.update(ts)
        forbid.update(fs)
        forbid.update(hs)
    return on, forbid, routemod._ug_spans(cat, laid)


def tile_of(res):
    """The tile of a negotiation resource: a lane slot's or the tile itself."""
    return (res[0], res[1])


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


class UnitState:
    """One unit's negotiation: the routes as they stand and what they hold.

    ``hard``: the entities no net of the unit may move. ``routes`` {net: carriers}, ``how``
    {net: the search's line}, ``failed`` {net: why}. ``holds`` {net: ``holds()`` of its route};
    ``total`` {resource: how many nets' routes forbid it}. ``hist`` {tile: history price};
    ``pres`` the last round's price of a held tile; ``rounds`` the rounds run; ``settled`` the
    nets laid on hard ground after the last round; ``tightened`` the nets a last search on the
    others' ground made shorter."""

    def __init__(self, cat, hard=()):
        self.cat = cat
        self.hard = list(hard)
        self.routes, self.how, self.failed = {}, {}, {}
        self.holds, self.total = {}, {}
        self.hist, self.pres, self.rounds = {}, NEG_PRES, 0
        self.settled, self.tightened, self.in_order = [], [], False
        #: net -> the machines its route leaves short (``lacks(net)`` right after its search)
        self.short, self.lacks = {}, None

    def _hold(self, net, h):
        old = self.holds.pop(net, None)
        total = self.total
        if old is not None:
            for t in old[1]:
                total[t] -= 1
                if not total[t]:
                    del total[t]
        if h is not None:
            self.holds[net] = h
            for t in h[1]:
                total[t] = total.get(t, 0) + 1

    def land(self, net, got, how=""):
        """``net``'s route is ``got`` now."""
        self.failed.pop(net, None)
        self.routes[net], self.how[net] = got, how
        self.short[net] = self.lacks(net) if self.lacks is not None else 0
        self._hold(net, holds(self.cat, got))

    def lift(self, net, why=None):
        """``net`` has no route (``why``: it failed, for that reason)."""
        self.routes.pop(net, None)
        self.how.pop(net, None)
        self.short.pop(net, None)
        self._hold(net, None)
        if why is not None:
            self.failed[net] = why

    def soft(self, net, pres, weight=1.0):
        """{tile: extra cost} for ``net`` this round: a tile other nets' routes forbid costs
        (1 + history) * (1 + pres * nets there) - 1, times ``weight`` (the net's
        ``ground.weight``)."""
        mine = self.holds[net][1] if net in self.holds else ()
        hist, out = self.hist, {}
        for res, n in self.total.items():
            if res in mine:
                n -= 1
            if n > 0:
                t = (res[0], res[1])
                c = ((1.0 + hist.get(t, 0.0)) * (1.0 + pres * n) - 1.0) * weight
                if c > out.get(t, 0.0):
                    out[t] = c
        return out

    def ground(self, net, order=None):
        """The hard ground ``net`` is laid on when it may not share: ``hard`` and every other
        net's route (in ``order``, where given, so the ground reads the same in every run)."""
        nets = [n for n in (order if order is not None else self.routes) if n in self.routes]
        return self.hard + [e for n in nets if n != net for e in self.routes[n]]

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
              prior=None, stuck=None, short_of=None):
    """Negotiate ``order`` (the unit's nets, in their fixed order) on ``state``; -> ``state``.

    Round by round the clashing nets (and the ones that failed) are routed again over soft
    ground, ``pres`` doubling and every contested tile's history growing, until none clashes
    or ``rounds`` are run; a net that cannot move (a straight belt, a pair, a machine-to-machine
    hand in its one gap) keeps its tiles and the others go round it. Then ``settle`` and
    ``tighten``.

    ``prior(net, routes) -> {tile: price}`` (the finish, W10): the static pre-price for the
    nets with no route in ``routes`` yet (``ring_price``), added to the round's soft ground:
    in round 0 it stands for the nets after ``net`` in the order, later for the ones that
    failed. ``stuck(net)``: the net cannot move (machine-to-machine hands and nothing else);
    ``settle`` lays those first. ``short_of(net)``: the machines the net's last search left
    short of what their hands ask (``UnitState.short``): ``tighten`` and ``ordered`` keep no
    route that leaves more short for fewer carriers."""
    order = list(order)
    state.lacks = short_of
    todo, clash = list(order), set()
    for rnd in range(rounds):
        state.rounds = rnd + 1
        state.pres = pres = NEG_PRES * NEG_GROW ** rnd
        for k, net in enumerate(todo):
            if progress is not None:
                progress(rnd, k, todo, net, "negotiate")
            soft = state.soft(net, pres, weight_of(net) if weight_of is not None else 1.0)
            if prior is not None:
                for t, c in prior(net, state.routes).items():
                    soft[t] = soft.get(t, 0.0) + c
            got, why = route(net, state.hard, soft)
            if got is None:
                state.lift(net, why)
            else:
                state.land(net, got, why)
        clash, bad = clashes(state, ends_of)
        for t in bad:
            state.hist[t] = state.hist.get(t, 0.0) + NEG_HIST
        if not clash:
            break
        todo = [n for n in order if n in clash or n in state.failed]
    settle(state, order, clash, route, progress, prior, stuck)
    if state.rounds > 1:
        tighten(state, order, route, progress)
        ordered(state, order, route, progress, prior, stuck)
    return state


def settle(state, order, clash, route, progress=None, prior=None, stuck=None):
    """The nets still clashing after the last round, and every net after the first of them in
    the order: taken up, and laid again on hard ground in order, each seeing what stands. From
    the first clashing net on the unit is laid as one pass in order lays it, so a clash the
    prices cannot settle in the rounds there are costs no net after it the ground it would
    have had. ``prior`` (``negotiate``): the pre-price for the nets still to be laid again,
    over the hard ground. ``stuck(net)``: of the nets laid again, the ones that cannot move go
    first (the design's order: the fewest free tiles per hand asked), then the rest in order:
    a hand in the one gap between its two machines is not what gives way to a belt that has
    another way."""
    first = next((k for k, n in enumerate(order) if n in clash), len(order))
    again = [n for n in order[first:] if n in clash or n in state.routes]
    if stuck is not None:
        fixed = [n for n in again if stuck(n)]
        again = fixed + [n for n in again if n not in fixed]
    for net in again:
        state.lift(net)
    for k, net in enumerate(again):
        if progress is not None:
            progress(state.rounds, k, again, net, "negotiate: settle")
        got, why = route(net, state.ground(net, order),
                         (prior(net, state.routes) or None) if prior is not None else None)
        if got is None:
            state.lift(net, why)
        else:
            state.land(net, got, why)
    state.settled = again


def ordered(state, order, route, progress=None, prior=None, stuck=None):
    """The whole unit laid once more, in order on hard ground (``settle`` from the first net
    on), and kept where that fails fewer nets, leaves fewer machines short or lays
    fewer carriers than the negotiated routes (in that order); else the negotiated routes stand as they were. -> True where the pass in order
    was kept (``state.in_order``).

    Why (the finish, W10, measured): with hands priced, two nets that want the same side of a
    row of machines chase each other for a few rounds (a hand hops along the other's belt, the
    belt tunnels under the hand) and stop clashing on routes longer than a pass in order lays
    (bench row12: 253 carriers negotiated, 220 in order), and ``tighten`` moves one net at a
    time so it cannot undo that. Not run where ``settle`` already laid the whole unit in
    order. W12 (order effects out) is where the rounds should come to beat the order on their
    own; this is the guard until then."""
    nets = [n for n in order if n in state.routes or n in state.failed]
    state.in_order = False
    if len(nets) < 2 or set(state.settled) >= set(nets):
        return False
    was = (dict(state.routes), dict(state.how), dict(state.failed), dict(state.holds),
           dict(state.total), list(state.settled), dict(state.short))
    settle(state, order, set(nets), route, progress, prior, stuck)
    cost = (len(state.failed), sum(state.short.values()),
            sum(len(v) for v in state.routes.values()))
    if cost < (len(was[2]), sum(was[6].values()), sum(len(v) for v in was[0].values())):
        state.in_order = True
        state.tightened = []
        return True
    (state.routes, state.how, state.failed, state.holds, state.total, state.settled,
     state.short) = was
    return False


def tighten(state, order, route, progress=None):
    """Each routed net once more, in order, on hard ground with every other route standing; the
    new route is kept where it leaves fewer machines short, or as many and lays fewer
    carriers. A net priced off a tile in an early round
    keeps its detour after the net it gave way to has moved on (the rounds route only the nets
    that clash); this is where it comes back. No route of another net moves, so nothing clashes
    that did not before."""
    todo = [n for n in order if n in state.routes and n not in state.settled]
    for _pass in range(TIGHTEN_PASSES):
        moved = False
        for k, net in enumerate(todo):
            if progress is not None:
                progress(state.rounds, k, todo, net, "negotiate: tighten")
            got, why = route(net, state.ground(net, order), None)
            lacks = state.lacks(net) if state.lacks is not None and got is not None else 0
            if got is not None and (lacks, len(got)) < (state.short.get(net, 0),
                                                        len(state.routes[net])):
                state.land(net, got, why)
                moved = True
                if net not in state.tightened:
                    state.tightened.append(net)
        if not moved or len(todo) < 2:
            break


def fits(cat, laid, others, ends=()):
    """True when the negotiated route ``laid`` still stands beside ``others`` (carriers laid
    after the negotiation that were no part of it): neither on a resource the other forbids
    (``laid``'s own end tiles excepted), no tunnels overlapping on one axis."""
    if not others:
        return True
    on, forbid, spans = holds(cat, laid)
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

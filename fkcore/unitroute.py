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
- ``negotiate(state, order, route)``: the rounds, then ``settle``, then ``tighten``.
- ``clashes(state, ends_of)``: the nets on one resource and the tiles they fight over.
- ``settle(state, order, clash, route)``: the nets still clashing, on hard ground, in order.
- ``tighten(state, order, route)``: each net once more on the ground the others left, kept
  where it lays fewer carriers (a net pushed off a tile by a price that is gone by the end).
- ``fits(cat, laid, others, ends)``: a negotiated route against carriers laid after it.

A resource (PLAN-4.0 N4) is a lane slot ``(x, y, lane)`` for a belt and the tile ``(x, y)`` for
everything else (``holds``). The price is per tile (the search's ``soft`` is): the most of the
tile's slots. Hands are not priced and other nets' carriers are not hosts here (W10, W11): a
splitter or a tap never stands on soft ground.

``route`` is the caller's search: ``route(net, ents, soft) -> (carriers or None, how or why)``
on the ground ``ents`` with the soft prices ``soft`` ({tile: extra cost}, None: hard ground
only). ``fkcore.route`` hands in ``_route_one`` over the unit's jobs.
"""
from __future__ import annotations

from . import fkp as fkpmod

__all__ = ["NEG_ROUNDS", "NEG_PRES", "NEG_GROW", "NEG_HIST", "UnitState", "holds", "tile_of",
           "negotiate", "clashes", "settle", "tighten", "fits"]

#: rounds, the price of a tile another net holds (x2 each round), the history a contested tile adds
NEG_ROUNDS, NEG_PRES, NEG_GROW, NEG_HIST = 8, 1.0, 2.0, 1.0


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
        self.settled, self.tightened = [], []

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
        self._hold(net, holds(self.cat, got))

    def lift(self, net, why=None):
        """``net`` has no route (``why``: it failed, for that reason)."""
        self.routes.pop(net, None)
        self.how.pop(net, None)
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


def negotiate(state, order, route, ends_of, weight_of=None, progress=None, rounds=NEG_ROUNDS):
    """Negotiate ``order`` (the unit's nets, in their fixed order) on ``state``; -> ``state``.

    Round by round the clashing nets (and the ones that failed) are routed again over soft
    ground, ``pres`` doubling and every contested tile's history growing, until none clashes
    or ``rounds`` are run; a net that cannot move (a straight belt, a pair) keeps its tiles and
    the others go round it. Then ``settle`` and ``tighten``."""
    order = list(order)
    todo, clash = list(order), set()
    for rnd in range(rounds):
        state.rounds = rnd + 1
        state.pres = pres = NEG_PRES * NEG_GROW ** rnd
        for k, net in enumerate(todo):
            if progress is not None:
                progress(rnd, k, todo, net, "negotiate")
            soft = state.soft(net, pres, weight_of(net) if weight_of is not None else 1.0)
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
    settle(state, order, clash, route, progress)
    if state.rounds > 1:
        tighten(state, order, route, progress)
    return state


def settle(state, order, clash, route, progress=None):
    """The nets still clashing after the last round, and every net after the first of them in
    the order: taken up, and laid again on hard ground in order, each seeing what stands. From
    the first clashing net on the unit is laid as one pass in order lays it, so a clash the
    prices cannot settle (two nets' hands at one machine: hands are not priced) costs no net
    after it the ground it would have had."""
    first = next((k for k, n in enumerate(order) if n in clash), len(order))
    again = [n for n in order[first:] if n in clash or n in state.routes]
    for net in again:
        state.lift(net)
    for k, net in enumerate(again):
        if progress is not None:
            progress(state.rounds, k, again, net, "negotiate: settle")
        got, why = route(net, state.ground(net, order), None)
        if got is None:
            state.lift(net, why)
        else:
            state.land(net, got, why)
    state.settled = again


def tighten(state, order, route, progress=None):
    """Each routed net once more, in order, on hard ground with every other route standing; the
    new route is kept where it lays fewer carriers. A net priced off a tile in an early round
    keeps its detour after the net it gave way to has moved on (the rounds route only the nets
    that clash); this is where it comes back. No route of another net moves, so nothing clashes
    that did not before."""
    todo = [n for n in order if n in state.routes and n not in state.settled]
    for k, net in enumerate(todo):
        if progress is not None:
            progress(state.rounds, k, todo, net, "negotiate: tighten")
        got, why = route(net, state.ground(net, order), None)
        if got is not None and len(got) < len(state.routes[net]):
            state.land(net, got, why)
            state.tightened.append(net)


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

"""The judged second loop (S2, H2, H4, F1, P2): what the router does with the search's answer
once the judge has read it.

A rider whose host changed is kept on the host's new route where its own pieces still meet it
(``_riders_kept``, H2, H4); a net the judge finds short at a driver end is laid once more with
that end's hands sized up, and the second laying kept only when it is met or shorter
(``_busy_again``, F1, P2); a grown route is kept only when the judge says it is met (``_met``,
S2). The judge's readings come from ``readings`` (once per content).
"""
from __future__ import annotations

import dataclasses

from ..design.model import DRIVER
from .result import FAILED, KEPT
from . import standing as st
from . import timing
from .readings import judge_net, net_met
from .tiers import retier
from . import answer
from .problem import pose, taken_up


def _riders_kept(design, layout, table, catalog, plan, new, recs, found):
    """H2, H4, S2: a rider sent to be judged again because its host changed (``standing.plan``:
    GROW, "its host ... changed") is judged on its host's new route with its own standing pieces:
    where they still meet it there, they stand and it rides on (KEPT), instead of the belt of its
    own the search laid it. The host's new pieces that the rider's items reach name the rider on
    that lane, as the host's shared pieces do (``rider|host``). (The host grown from seeds on the
    shared belt, router pass 18: the rider's hand stood on the seeds, and it was laid a belt of
    its own.) -> (layout, rows, findings)."""
    # TEST: H2 H4 tests/test_router_pass25_rider_rides.py
    if plan is None:
        return new, recs, found
    by = {r.net: r for r in recs}
    for r in list(recs):
        n = r.net
        if plan.word(n) != st.GROW or r.state == FAILED:
            continue
        old = [e for e in layout.route_of(n) if e.owned_by != "player"]
        hosts = {e.attr("host") for e in old}
        if not old or len(hosts) != 1 or None in hosts:
            continue
        (h,) = hosts
        if h not in by or by[h].state == FAILED:
            continue
        mine = [e.key for e in new.route_of(n) if e.owned_by != "player"]
        if any(e.key in new.entities and e.key not in mine for e in old):
            continue                        # its keys taken by another piece: laid as found
        cand = new.with_entities(remove=mine, add=old)
        cand = _name_rider(cand, catalog, n, h, old)
        if cand is None:
            continue
        try:
            ok = net_met(design, cand, table, n, catalog=catalog) is True and \
                net_met(design, cand, table, h, catalog=catalog) is not False
        except NotImplementedError:
            ok = False
        timing.note(f"rider {n} on {h}: {'rides' if ok else 'laid its own'}")
        if not ok:
            continue
        new = cand
        keys = tuple(sorted(e.key for e in new.route_of(n)))
        by[n] = dataclasses.replace(r, state=KEPT, keys=keys, host=h,
                                    reason=f"rides its host {h}'s route as it stands now (H2)")
        hk = tuple(sorted(e.key for e in new.route_of(h)))
        by[h] = dataclasses.replace(by[h], keys=hk,
                                    riders=tuple(sorted(set(by[h].riders) | {n})))
        found = tuple(f for f in found if f.where != n)
    return new, tuple(by[r.net] for r in recs), found


def _name_rider(layout, cat, rider, host, pieces):
    """``layout`` with each of ``host``'s own toolkit belt pieces that the items ``rider``'s
    hands among ``pieces`` drop reach named ``rider`` on that lane (``rider|host`` from the left),
    as the host's shared pieces are; None where no lane graph can be read."""
    from ..judge import carriers as carriersmod, lanes as lanesmod
    try:
        lg = lanesmod.build(carriersmod.graph(layout, cat), cat)
    except Exception:                           # noqa: BLE001 - no force stated: no lane reading
        return None
    starts = [(e.key, "") for e in pieces if "inserter" in e.name and (e.key, "") in lg.nodes]
    if not starts:
        return None
    got = lanesmod.reach(lg, starts)
    renamed = []
    for e in layout.route_of(host):
        if e.owned_by == "player" or e.attr("net") != host or "inserter" in e.name:
            continue
        lanes_ = [ln for ln in ("L", "R") if (e.key, ln) in got]
        if len(lanes_) == 1:
            label = f"{rider}|{host}" if lanes_[0] == "L" else f"{host}|{rider}"
            renamed.append(e.with_attrs(net=label))
    return layout.with_entities(add=renamed) if renamed else layout


#: the most a driver end's hands are sized above its figure for a busy lane (``_busy_again``)
_BUSY_BOOST = 3.0


def _shortfall(judged, net):
    """{driver port: figure / what its end can carry} of ``net``'s drivers the judge says cannot
    put out their figure with the whole net drawing (``together``: a drop onto a busy lane is
    short only with the others loading the lane), and the net's whole shortfall (the asks less what the route can
    carry at each connection), from a ``Judged``."""
    from ..config import met as _met_ask
    short, gap = {}, 0.0
    for r in getattr(judged, "rows", ()):
        if r.net != net or r.intermittent or not r.asked:
            continue
        got = r.got or 0.0
        gap += max(0.0, r.asked - got)
        if r.role == DRIVER and r.got is not None and not _met_ask(r.asked, got):
            short[r.port] = min(_BUSY_BOOST, r.asked / max(got, 1e-6))
    return short, gap


def _busy_again(design, layout, table, unit, options, catalog, plan, units, gs, new, recs,
                found, stop, progress, bal_min=None, car=None):
    """F1, P2: a net the judge says is short at a driver end is laid once more with that end's
    hands sized for its figure over what the end could carry (more hands; where the effort
    allows, another lane or belt is the search's to find). Under the plain bound of
    ``rates.onto_busy_lane`` (a drop delivers at most the lesser of its rate and the lane's room
    past it) more hands help where the hands are the limit, and the judge's second reading
    keeps the second laying only when the net is met, or short by less: where the lane's room
    is the limit it changes nothing and is dropped."""
    # TEST: F1 P2 a driver short on a busy lane gets more hands when the effort allows them
    from .unit import _call
    out_new, out_recs, out_found, stopped = new, recs, found, False
    for r in recs:
        if r.state == FAILED:
            continue
        net = r.net
        try:
            with timing.span("busy_again: judge before"):
                j1 = judge_net(design, retier(out_new, gs, options, catalog, {net}, design,
                                              standing=layout),
                               table, net, catalog=catalog)
        except NotImplementedError:
            continue
        if st._satisfied(j1, net):
            timing.note(f"busy_again {net}: met")
            continue
        boost, gap1 = _shortfall(j1, net)
        if not boost:
            timing.note(f"busy_again {net}: short {gap1:.3f}, no driver end short")
            continue
        gs2 = [g for g in gs if g.name == net]
        if not gs2:
            continue
        gone = taken_up(out_new, [net], car)
        # U1 S2 (pass 44, the coordinator's finding on bay-pubay round 1): a piece the net
        # shares with another net (a lane pair's belt) is that net's too: laying this one again
        # alone took it from its partner, which was left routed with no piece and no reason.
        # Such a net is not laid again here
        # TEST: S2 tests/test_router_p44_named_tier.py bay-pubay round 1: every routed net
        #       has its pieces, every refused net its reason
        if any(len(answer._owner_nets(out_new.entities[k].owner)) > 1 for k in gone):
            timing.note(f"busy_again {net}: shares pieces with a partner, not laid again")
            continue
        base = out_new.with_entities(remove=gone)
        plan2 = None if plan is None else st.Plan(
            layout=base, nets=tuple((n, st.FRESH if n == net else w, why)
                                    for n, w, why in plan.nets))
        with timing.span("busy_again: search again"):
            car2 = pose(design, base, table, options, catalog, gs2, plan2, boost=boost,
                        bal_min=bal_min)
            res2, landed2, stop2 = _call(car2, options, stop, progress)
        if stop2:
            stopped = True
            break
        lay2, recs2, found2 = answer.read(car2, res2, landed2, unit, plan2, False)
        rec2 = next((x for x in recs2 if x.net == net), None)
        if rec2 is None or rec2.state == FAILED:
            continue
        try:
            with timing.span("busy_again: judge after"):
                j2 = judge_net(design, retier(lay2, gs, options, catalog, {net}, design,
                                              standing=layout),
                               table, net, catalog=catalog)
        except NotImplementedError:
            continue
        _b2, gap2 = _shortfall(j2, net)
        timing.note(f"busy_again {net}: boost {boost} gap {gap1:.3f} -> {gap2:.3f}, "
                    f"satisfied {st._satisfied(j2, net)}")
        if st._satisfied(j2, net) or gap2 < gap1 - 1e-6:
            out_new = lay2
            out_recs = tuple(x for x in out_recs if x.net != net) + (rec2,)
            out_found = tuple(f for f in out_found if f.where != net) + tuple(
                f for f in found2 if f.where == net)
    return out_new, out_recs, out_found, stopped


def _met(design, layout, table, net, catalog, groups, options, standing=None):
    """Does the judge say the route of ``net`` in ``layout`` connects, leaks nothing and meets the
    net's asks, once its pieces are the tier it needs (P2)? None when the judge has nothing on
    it."""
    with timing.span("grow: judge (_met)"):
        layout = retier(layout, groups, options, catalog, {net}, design, standing=standing)
        try:
            return net_met(design, layout, table, net, catalog=catalog)
        except NotImplementedError:
            return None


def _laid_again(r):
    import dataclasses
    return dataclasses.replace(r, reason=r.reason or "laid again: the standing route could not be grown")

"""The router as calls: for a whole compile, for one unit, for one net (B9, N1-N6, R1, R2, J2).

A whole compile's routes are the calls for each unit in turn, innermost first, each on the layout
the call before returned and given the unit records the calls before returned: the same routes,
failures, unit keys and hulls (B9). Which modules are units is the script's choice (M15).

Every net is routed by the same code path whatever carries it (N4): belts, undergrounds,
splitters and inserters for items, pipes for fluid (N2, N5). A net whose flow is more than one
lane carries takes as many lanes and belts as its flow needs, when width is asked (N2, P2).
A fluid run too long to join without a pump is reported as design-bound, "needs a pump" (N5);
the player places pumps.
"""
from __future__ import annotations

import dataclasses

from ..report import Finding
from . import standing as st
from . import timing
from .options import Options
from .result import (FAILED, HELD, KEPT, SKIPPED, ROUTED, GROWN, RouteRec, Routed, UnitRec,
                     UNFINISHED)

__all__ = ["plan_routes", "route", "route_unit", "route_net", "unit_order"]


def unit_order(design, units) -> tuple:
    """The units of a compile in routing order: innermost first, then by path; the top level
    ("") last."""
    paths = sorted(set(units) - {""}, key=lambda p: (-p.count("/"), p))
    return tuple(paths) + ("",)


def plan_routes(design, layout, table, *, units=(), options: Options = Options(),
                unit: str | None = None, catalog=None) -> st.Plan:
    """Classify standing routes and seeds against the judge (S2, S4, S5, H2, H4).

    Called explicitly by the make script when it wants to keep, grow, or reuse standing routes
    and seeds. Pass the returned ``Plan`` to ``route(..., plan=plan)`` (using ``plan.layout`` as
    the starting layout). When ``route()`` is called without a ``plan``, the toolkit's standing
    routes are placed fresh; only a net the player's pieces already carry is read as it stands
    (``standing.direct_plan``).
    """
    catalog = _catalog(catalog)
    units = tuple(units)
    whole = unit is None and not units and not options.skip and options.only is None
    with timing.span("plan (standing routes judged)"):
        return st.plan(design, layout, table, options, None, units, catalog, unit=unit,
                       judge_for=lambda lay: _judge_for(design, lay, table, catalog, whole))


def _refuse_clashes(layout, catalog):
    """Two pieces on one cell, or a piece outside its module's area, in the layout a route
    starts from is the design's error: say so here, rather than as the search's failure (it
    surfaced as SPILL notes and "shut out of the area (M14)")."""
    from ..layout.invariants import invariants
    from ..report import Misuse
    bad = [f"{f.where}: {f.msg}" for f in invariants(layout, catalog)
           if "is already" in f.msg or "is outside the area of" in f.msg]
    if bad:
        raise Misuse("overlap: " + "; ".join(bad[:6]) + (" ..." if len(bad) > 6 else "")
                     + ". Two pieces stand on one cell, or a piece is outside its module's box "
                     "(a turned 2x2 moves: python3 -m fk help design)")


def route(design, layout, table, *, units=(), options: Options = Options(), plan=None, store=None,
          stop=None, progress=None, catalog=None) -> Routed:
    """Route a whole design.

    ``layout`` is the starting layout: the design's entities and whatever obstacles or seeds
    stand. ``table`` is the ask table (A3). ``units`` are the instance paths the script chose to
    route and store as one (M15). ``plan`` is an optional ``Plan`` from ``plan_routes(...)``;
    when omitted, the player's seeds stand, a net the player's own pieces already carry is
    carried (nothing placed), and every other net is routed fresh, any toolkit route of it
    standing in ``layout`` discarded (S2). ``store`` is a
    ``fk.compile.store.Store`` for unit results, or None (U1, U3). ``stop`` is a callable asked
    between nets (B6); ``progress`` is called with a line for each net (B6).
    """
    catalog = _catalog(catalog)
    out = None
    recs = ()
    start_layout = plan.layout if plan is not None else layout
    _refuse_clashes(start_layout, catalog)
    for path in unit_order(design, units):
        out = route_unit(design, start_layout if out is None else out.layout, table, path,
                         units=units, records=recs, options=options, plan=plan, store=store,
                         stop=stop, progress=progress, catalog=catalog, _before=out)
        recs = out.units
        if not out.finished:
            break
    said = _other_goods(design, start_layout, out.layout, units, catalog)
    if said:
        out = dataclasses.replace(out, findings=(*out.findings, *said))
    return out
    # TEST: B9 the whole compile's Routed equals the chain of route_unit calls: routes, failures,
    #       unit keys, hulls
    # TEST: N4 parts 5-8 hold for a net whatever placed it
    # TEST: R2 J2 a net that cannot be routed is in Routed.routes as failed with a reason


def _other_goods(design, before, after, units, catalog) -> tuple:
    """Warnings (S2): the belts that stand as they stood (one piece, one cell, one way) and are
    another net's now, with other items. What lies on such a belt stays on it when the new layout
    is pasted over the old, and stops the lane it is in."""
    def place(lay, e):
        return e.name, lay.xy(e), lay.dir(e) or 0
    stood = {place(before, e): e for e in before.entities.values()
             if e.owner.startswith("~") and catalog.kind(e.name) in _BELTS}
    if not stood:
        return ()
    items = {}
    for g in st.groups(design, None, None, units):
        items[g.name] = {i for c in g.conns for i in c.items}

    def carried(e):
        return set().union(*(items.get(n, set()) for n in st._owner_nets(e.owner)))
    rows = {}
    for e in after.entities.values():
        was = stood.get(place(after, e)) if e.owner.startswith("~") else None
        if was is not None and was.owner != e.owner and carried(was) and carried(e) \
                and not carried(was) <= carried(e):
            rows.setdefault((was.owner[1:], e.owner[1:]), []).append(after.xy(e))
    return tuple(Finding(
        "other-goods", new,
        f"{len(cells)} belt{'s' if len(cells) != 1 else ''} of {old} that stand"
        f"{'s' if len(cells) == 1 else ''} now carry {new}: "
        + ", ".join(f"{x},{y}" for x, y in sorted(cells)[:6])
        + (f" and {len(cells) - 6} more" if len(cells) > 6 else "")
        + ". What lies on them stays there and stops the lane", step="route", warning=True,
        advice=f"take them up before the new layout is laid, or hold {old} and {new} (S5)")
        for (old, new), cells in sorted(rows.items()))


_BELTS = frozenset({"transport-belt", "underground-belt", "splitter"})


def _catalog(catalog):
    if catalog is not None:
        return catalog
    from ..facts.catalog import Catalog
    return Catalog.load()


def _judge_for(design, layout, table, catalog, whole=False):
    """The judge's call for one net that ``standing.plan`` sorts the standing routes by. ``whole``
    (the plan reads every net of the design on this one layout): the judge reads every net in one
    call, once, and each net's reading is the same as its own call's (``judge_net`` is ``judge``
    with ``only``: the same flattening, carriers and lanes, each net graded alone) without the
    flattening, the carrier graph and the lane graph made again for every net (a 46-net bay:
    18 s of readings)."""
    from .readings import judge_net as judged, net_carried, net_met
    from .standing import _satisfied
    held = []

    def judge_net(name):
        if not whole:
            return judged(design, layout, table, name, catalog=catalog)
        if not held:
            from ..judge import calls as judgecalls
            with timing.span("judge readings made (whole plan)"):
                held.append(judgecalls.judge(design, layout, table, catalog=catalog))
        return held[0]

    def met(name):
        """S2: is the net met? The judge's cheap reading (``net_met``), which stops at "not met"
        without the per-end solves; a whole reading already made answers it."""
        # TEST: S2 tests/test_router_pass25_net_met.py the plan keeps by the judge's net_met
        if held:
            return _satisfied(held[0], name)
        return net_met(design, layout, table, name, catalog=catalog)

    def carried(name):
        """S2: is the net carried as it stands? ``(loose, met)``: joined at the loosest reach
        (each input lane reaching an output lane), then met as the judge grades it
        (``readings.net_carried``); a whole reading made answers both."""
        if whole:
            judge_net(name)
            jn = next((x for x in held[0].nets if x.net == name), None)
            if jn is None:
                return None, None
            return jn.loose, bool(jn.loose and _satisfied(held[0], name))
        return net_carried(design, layout, table, name, catalog=catalog)
    judge_net.met = met
    judge_net.carried = carried
    return judge_net


def route_unit(design, layout, table, unit: str, *, units=(), records=(),
               options: Options = Options(), plan=None, store=None, stop=None, progress=None,
               catalog=None, _before=None, _only=None) -> Routed:
    """Route the nets of one unit ("" is the top level) on ``layout``.

    ``records`` are the ``UnitRec`` values earlier calls returned: a unit inside this one is
    worked around by its hull. ``plan`` is an optional ``Plan`` from ``plan_routes(...)``;
    when omitted, ``route_unit`` plans as ``route`` says (``standing.direct_plan``). The
    result's routes and units hold the earlier calls' rows and this unit's.
    """
    # TEST: U1 a unit taken from the store is identical to routing it fresh
    # TEST: U3 a change re-routes only the units whose inputs changed
    from ..compile import content
    from . import tiers as tiersmod, unit as unitmod
    catalog = _catalog(catalog)
    units = tuple(units)
    if plan is None:
        # S2 (pass 65): without a plan a net only the player's pieces stand for is read as it
        # stands (carried, held, short), by the judge on this layout; the toolkit's routes are
        # placed fresh
        whole = not units and not options.skip and options.only is None
        with timing.span("plan (the player's pieces read)"):
            plan = st.direct_plan(
                design, layout, table, options, units, catalog, unit=unit,
                judge_for=lambda lay: _judge_for(design, lay, table, catalog, whole))
    else:
        plan = st.Plan(layout, plan.nets)
    mine = {g.name: g for g in st.groups(design, plan.layout, table, units) if g.unit == unit}
    if _only is not None:
        mine = {n: g for n, g in mine.items() if n in _only}
    plan = st.Plan(plan.layout, tuple(r for r in plan.nets if r[0] in mine))
    searched = sorted(n for n, w, _ in plan.nets if w in (st.FRESH, st.GROW, st.SEEDED))
    findings, lines, recs = [], [], []
    for n, w, why in plan.nets:
        if w == st.SKIP:
            recs.append(RouteRec(n, SKIPPED, unit, reason=why))
        elif w == st.KEEP:
            recs.append(RouteRec(n, KEPT, unit, keys=_keys(plan.layout, n), reason=why))
        elif w == st.CARRIED:
            # S2: carried as it stands: routed, with no piece of the toolkit's placed
            # TEST: S2 tests/test_router_p39_already_routed.py its record is routed, no new piece
            recs.append(RouteRec(n, ROUTED, unit, keys=_keys(plan.layout, n), reason=why))
        elif w == st.HELD:
            recs.append(RouteRec(n, HELD, unit, keys=_keys(plan.layout, n), reason=why))
    layout_out, rows, urec, finished = plan.layout, (), None, True
    prep = None
    if searched:
        # the key covers what the search reads: the asks, the options, the standing pieces and
        # the ground (U2)
        with timing.span("prepare (pose, key)"):
            prep = unitmod.prepare(design, plan.layout, table, unit, searched, records, options,
                                   catalog, plan, units)
        key = prep.key
    else:
        key = content.key("route_unit", unit, plan, tuple(records))
    got = store.get("route", key) if store is not None and searched else None
    if got is not None:
        layout_out, rows, urec = _unpack(got, plan.layout, catalog)
    elif searched:
        layout_out, rows, urec, found, finished = unitmod.route_unit(
            design, plan.layout, table, unit, searched, records, options, stop=stop,
            progress=progress, catalog=catalog, plan=plan, units=units, prepared=prep)
        # a net the player's own entities join short of its ask, where the router could add
        # nothing: the player's pieces stand as its route and the judge reports the shortfall
        # (S3); it is no unrouted net
        # TEST: S3 a net joined by the player's inserter that no hand can be added to is KEPT,
        #       judged short, never unrouted
        short = {n for n, w, why in plan.nets if why == st.PLAYER_SHORT}
        if short:
            fixed = []
            for r in rows:
                if r.net in short and r.state in (FAILED, UNFINISHED) and finished:
                    fixed.append(RouteRec(r.net, KEPT, unit, reason=(
                        "the player's own entities join the net; the router could add nothing "
                        f"({r.reason})")))
                else:
                    fixed.append(r)
            rows = tuple(fixed)
            gone = {r.net for r in rows if r.state == KEPT and r.net in short}
            layout_out = layout_out.with_entities(remove=[
                e.key for n in gone for e in layout_out.route_of(n) if e.owned_by != "player"])
            found = tuple(f for f in found if not (f.where in gone and f.code in (
                "unrouted", "unfinished")))
        findings += list(found)
        if store is not None and finished:
            store.put("route", key, _pack(layout_out, plan.layout, rows, urec))
    else:
        urec = UnitRec(unit, key[:16], hull=(), nets=())
    recs += list(rows)
    served = {r.net for r in recs if r.state in (ROUTED, GROWN, KEPT)}
    # P2 (card 0033): the new pieces are placed at exactly the tier named; where it differs from
    # the tier the net's standing pieces are, the row names both
    # TEST: P2 tests/test_router_p40_tier_floor.py the row names the named and the standing tier
    low = tiersmod.tier_differs(layout_out, list(mine.values()), options, catalog, served,
                                standing=layout)
    if low:
        recs = [dataclasses.replace(r, reason="; ".join(x for x in (r.reason, (
            f"placed at {low[r.net][0]} as named; the net stands at {low[r.net][1]} (P2)"))
            if x)) if r.net in low else r for r in recs]
    with timing.span("retier (final)"):
        layout_out = tiersmod.retier(layout_out, list(mine.values()), options, catalog, served,
                                     design, standing=layout)
    # P2 (pass 43, card 0023): a route sent to be grown that the router left exactly as it stood
    # is not "grown": it is the standing route, short of its ask at its standing tier, and the
    # tier is the make script's to change (the router never changes a standing piece's tier)
    # TEST: P2 tests/test_router_p43_standing_tier.py a kept yellow line asked more with red
    #       allowed stays yellow and its row says it is short at its standing tier
    def _standing(r):
        if r.state != GROWN or not tiersmod.unchanged(layout, layout_out, r.net):
            return r
        tier, rate = tiersmod.standing_tier(layout_out, catalog, r.net)
        g = mine.get(r.net)
        asked = f"{g.total:g}/s" if g is not None and g.total else "more"
        # (pass 44, the coordinator's finding on bay-redbay: an express belt "short" for 7.1/s)
        # the tier is the reason only where one belt of the standing tier (one lane, for a net
        # held to a lane; a net that may take more belts is never short for its tier alone)
        # cannot carry the ask; else the route was left as it stood for the reason it was sent
        # to be grown, and the row says that
        # TEST: P2 tests/test_router_p44_named_tier.py a route left unchanged whose tier carries
        #       its ask is not called short at its standing tier
        from .lanes import group_lane
        room = rate / 2.0 if g is not None and group_lane(design, g) is not None else rate
        wide = g is not None and options.effort.of(g.name, g.scope).width
        if g is None or not g.total or wide or g.total <= room * (1 + 1e-6):
            why = next((w for n, _x, w in plan.nets if n == r.net), "")
            return dataclasses.replace(r, state=KEPT, reason=(
                f"left as it stood: it was sent to be grown ({why}) and the router placed "
                "nothing new for it" + (f"; {r.reason}" if r.reason else "")))
        return dataclasses.replace(r, state=KEPT, reason=(
            f"short at its standing tier: the route stands as it was ({tier}, {rate:g}/s a belt) "
            f"and the net asks {asked}; the router never changes a standing piece (P2): a "
            "faster tier is the make script's to give, by a patch naming its cells"))
    recs = [_standing(r) for r in recs]
    # J2 (pass 44, the coordinator's finding at round 1): a net recorded routed with no piece
    # standing and nothing carrying it fails and says so (a lane partner whose pair belt was
    # taken up says why where it is taken up, ``answer.read``, pass 55)
    # TEST: J2 tests/test_router_p44_named_tier.py no routed net is left with no piece and no
    #       reason
    for i, r in enumerate(recs):
        if r.state not in (ROUTED, GROWN) or layout_out.route_of(r.net) or r.reason:
            continue
        g = mine.get(r.net)
        if g is None or not g.conns or (g.kissed and not g.conns):
            continue
        recs[i] = dataclasses.replace(r, state=FAILED, reason=(
            "no piece of its route stands, and nothing carries it"))
        findings.append(_unrouted(r.net, recs[i].reason))
    # P2 (card 0033): each record gives the tier its net stands at, for the script to read
    # TEST: P2 tests/test_router_p40_tier_floor.py a route record gives the tier its net stands at
    recs = [dataclasses.replace(r, tier=tiersmod.stands_at(layout_out, catalog, r.net) or "")
            for r in recs]
    # B8: every net of the unit says what became of it, a kept, held or skipped one too
    for r in sorted(recs, key=lambda r: r.net):
        lines.append(f"route {r.net}: {r.state}" + (f" ({r.reason})" if r.reason else ""))
    before_routes = tuple(r for r in (_before.routes if _before else ())
                          if r.net not in {x.net for x in recs})
    before_units = tuple(u for u in (_before.units if _before else ()) if u.path != unit)
    uni = tuple(sorted(before_units + (urec,), key=lambda u: (-u.path.count("/"), u.path)
                       if u.path else (1, "")))
    return Routed(layout=layout_out, routes=tuple(sorted(before_routes + tuple(recs),
                                                         key=lambda r: r.net)),
                  units=uni, finished=finished,
                  findings=(tuple(_before.findings) if _before else ()) + tuple(findings),
                  lines=(tuple(_before.lines) if _before else ()) + tuple(lines))


def _unrouted(net, why):
    from ..report import Finding
    return Finding("unrouted", net, why, step="route")


def _keys(layout, net):
    return tuple(sorted(e.key for e in layout.route_of(net)))


def _pack(layout, base, rows, urec):
    """What the store keeps of a unit's result: the entities the call added and removed as plain
    values in the layout's system, the route rows and the unit row."""
    node = layout.node
    add = [(e.key, e.name, *e.piece.xy(node), e.piece.dir(node), e.attrs)
           for k, e in layout.entities.items() if base.entities.get(k) != e]
    gone = [k for k in base.entities if k not in layout.entities]
    out = []
    for r in rows:
        edges = tuple((p, e.at(node)) for p, e in r.edges)
        out.append(dataclasses.replace(r, edges=edges))
    return {"add": add, "gone": gone, "rows": tuple(out), "unit": urec,
            "nets": layout.nets}


def _unpack(got, base, catalog):
    node = base.node
    from ..layout.record import Entity
    add = [Entity(k, name, node.piece(x, y, d), tuple(attrs)) for k, name, x, y, d, attrs in
           got["add"]]
    layout = base.with_entities(add=add, remove=got["gone"])._replace(nets=got["nets"])
    rows = tuple(dataclasses.replace(
        r, edges=tuple((p, node.edge(xy[0], xy[1], side)) for p, (xy, side) in r.edges))
        for r in got["rows"])
    return layout, rows, got["unit"]


def route_net(design, layout, table, net: str, *, units=(), records=(),
              options: Options = Options(), plan=None, stop=None, catalog=None) -> Routed:
    """Route one net on ``layout``, leaving every other route as it stands."""
    # TEST: N5 a fluid run too long is design-bound "needs a pump"
    # TEST: N6 a connection added to a standing net grows its route
    catalog = _catalog(catalog)
    units = tuple(units)
    named = next((g for g in st.groups(design, layout, table, units)
                  if g.name == net or net in g.parts), None)
    if named is None:
        from ..report import Misuse
        raise Misuse(f"route_net: no net {net!r} in the design")
    return route_unit(design, layout, table, named.unit, units=units, records=records,
                      options=options, plan=plan, stop=stop, catalog=catalog, _only={named.name})

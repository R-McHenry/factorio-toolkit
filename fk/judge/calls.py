"""The judge as calls: a whole compile, one unit, one net; and the ends (J1-J7, A7, A8, B9, E1).

One judge grades every route, on three things (J1): every driver reaches every consumer as the
net's reach mode asks; nothing leaks; and the net's asks are met (A4, with the one tolerance of
``fk.config.met``, A7). A net with no route is reported with a reason, never raised (J2). The
judge never stops a compile (J6).

The pipeline: the flat design (``flat.flatten``: nets joined at their ports, each connection
resolved to cells or an edge, each with its figure from the ask table) -> the carrier graph of
the layout -> its lane graph -> for each net: connected by its reach mode, leaks, each
connection alone and all together, met, class -> ``Judged``, with its verdict line (J5).
"""
from __future__ import annotations

import dataclasses

from .. import config
from ..asks.table import JOINING
from ..design.model import CONSUMER
from ..facts import rates as ratesmod
from ..layout.record import owner_kind
from ..report import DESIGN_BOUND, UNRESOLVED, Finding
from . import bare as baremod
from . import carriers as carriersmod
from . import flat as flatmod
from . import flow as flowmod
from . import fluids as fluidsmod
from . import hands as handsmod
from . import unwired as unwiredmod
from . import lanes as lanesmod
from . import leaks as leaksmod
from . import offnet as offnetmod
from . import reach as reachmod
from . import scope as scopemod
from . import shortfall as shortmod
from .ends import Ends, find_ends, sushi_ends
from .table import Judged, JudgeNet, JudgeRow, verdict_of

__all__ = ["judge", "judge_unit", "judge_net", "net_met", "net_carried", "ends"]


def _catalog(catalog):
    if catalog is not None:
        return catalog
    from ..facts.catalog import Catalog
    return Catalog.load()


def judge(design, layout, table, *, routed=None, options=None, catalog=None,
          unit: str | None = None, only: str | None = None, _scope: bool = True) -> Judged:
    """Judge every net of a design on a layout against the ask table.

    ``routed`` (the router's result) and ``options`` let a shortfall be classed *limited by
    setting* (J3); without them the judge classes on the design's bounds alone.

    With ``only`` (one net), the reading takes in that net's own pieces and the pieces they meet
    (J7, ``scope.scoped``), and gives what the whole layout gives (``_scope=False`` reads the
    whole layout: the debug check's other side).
    """
    if not unit and _scope and _check_now():
        return _checked("judge", lambda s: judge(design, layout, table, routed=routed,
                                                 options=options, catalog=catalog, only=only,
                                                 _scope=s), (only,))
    # TEST: J1 the three things, each failing alone
    # TEST: J2 J6 an unroutable net is a row and a finding; nothing raises
    # TEST: A7 the same tolerance in every comparison
    # TEST: C5 the judge's figure is within the judge tolerance of the oracle's (corpus)
    # TEST: N10 a sushi net's line says joining only and its rates are not judged; a sushi net
    #       short of every rate but joined is complete
    # TEST: N8 a net's `limited` text is on its judge line
    # TEST: N11 a loop (the end buffer's out port drives the net) is judged as any net from the
    #       buffer's out port to its in port
    # TEST: N9 a routed sushi belt ending at a hand into a machine is a finding, no verdict
    # TEST: J8 a wire or a circuit condition on an inserter changes no verdict: nothing in
    #       fk.judge reads a wire, a signal or a setting's condition
    cat = _catalog(catalog)
    edges = _chosen(routed)
    flat = flatmod.flatten(design, layout, table, unit, edges=edges)
    if unit:
        flat = dataclasses.replace(flat, layout=_restrict(layout, unit, flat))
    each = only is None and not unit and _scope
    if only is not None and not unit and _scope:
        # J7 (pass 46): one net's reading takes in its own pieces and the pieces they meet
        fns = [fn for fn in flat.nets if only == fn.net or only in fn.parts]
        flat, g, lg = _scoped(flat, layout, cat, fns)
    elif each:
        # J7 (pass 46): every net graded on its own scope, as its own reading is; the whole
        # carrier graph is read only for what belongs to no net (a turned pair of the player's)
        # and the lane graph only where a sushi belt's ends are found
        g = carriersmod.graph(flat.layout, cat)
        lg = None
    else:
        g = carriersmod.graph(flat.layout, cat)
        lg = lanesmod.build(g, cat, flat)
    if not each:
        leakmap = leaksmod.leaks(lg, flat)
        long_runs = carriersmod.long_pipes(g, cat)
    rows, nets, found, lines = [], [], [], []
    for fn in flat.nets:
        if only is not None and only != fn.net and only not in fn.parts:
            continue
        if each:
            fl_n, g_n, lg_n = _scoped(flat, layout, cat, [fn])
            net_rows, jn, fs = _grade(fl_n, lg_n, g_n, fn, leaksmod.leaks(lg_n, fl_n).get(
                fn.net, ()), routed, options, carriersmod.long_pipes(g_n, cat))
        else:
            net_rows, jn, fs = _grade(flat, lg, g, fn, leakmap.get(fn.net, ()), routed,
                                      options, long_runs)
        # J1: a stretch the outermost ends do not show, a loop's above all, is owed as well
        gaps = baremod.bare(design, layout, cat, fn, options) if jn.routed and jn.connected else ()
        if gaps:
            jn = baremod.graded(jn, gaps)
            fs = list(fs) + [baremod.finding(fn, gaps)]
        rows += net_rows
        nets.append(jn)
        found += fs
        lines.append(_line(jn, net_rows))
    if only is None and any(fn.sushi and not fn.fluid for fn in flat.nets):
        # N9 on the flat design: where a sushi belt ends, a buffer takes every item; a finding,
        # no verdict (J1's three things are unchanged)
        if lg is None:
            lg = lanesmod.build(g, cat, flat)
        found += sushi_ends(design, flat, find_ends(g, flat, lg, cat).rows, cat)
    if only is None and scopemod._sorts(flat.layout):
        # F1 (pass 62, measured): a lane a filtered splitter stops is a finding naming the
        # splitter, its lane and the item; the nets on that lane are graded without it
        if lg is None:
            lg = lanesmod.build(g, cat, flat)
        found += _stopped_findings(lg)
    stray = []
    if only is None:
        # F1: a turned pair no net of the design is named on (the player's pieces with no net):
        # still a finding, and the verdict counts it as unresolved
        named = {k for fn in flat.nets for pr in _turned(g, fn) for k in pr}
        for a, b in g.facing:
            if a not in named and b not in named and not flat.inside(a, b):
                f = _turned_finding(g, a, b, f"{a}, {b}", UNRESOLVED)
                stray.append(f)
                found.append(f)
    if only is None:
        # J1: two fluids in a segment no net is in; a net's own are among its leaks
        for text, cell, names in fluidsmod.mixed(g, flat, cat):
            if not names:
                f = Finding("fluid-mix", f"{cell[0]},{cell[1]}", text, step="judge",
                            cls=UNRESOLVED)
                stray.append(f)
                found.append(f)
        # J9: the design's own pipe on no net with only one side to it
        found += fluidsmod.one_sided(design, g, flat, cat)
        found += handsmod.findings(design, g, flat, cat)       # J11
        found += unwiredmod.findings(design, layout)           # J12
    unchecked = 0
    if only is None and offnetmod.owned(design, flat, g):
        # J9: the design's own belts no net's items come to: nothing above read them
        if lg is None:
            lg = lanesmod.build(g, cat, flat)
        said, unchecked = offnetmod.findings(g, offnetmod.off_net(design, flat, lg, edges))
        found += said
    verdict = verdict_of(nets, stray, unchecked)
    lines.append(verdict.line())
    return Judged(rows=tuple(rows), nets=tuple(nets), verdict=verdict, findings=tuple(found),
                  lines=tuple(lines))


def _scoped(flat, layout, cat, fns):
    """(flat, carrier graph, lane graph) of the scope of ``fns`` (J7): the flat design over the
    scope's sub-layout. The whole layout's where the scope finds no fixed point."""
    sc = scopemod.scoped(flat, layout, cat, fns)
    if sc is None:
        g = carriersmod.graph(flat.layout, cat)
        return flat, g, lanesmod.build(g, cat, flat)
    return sc.lanes.flat, sc.graph, sc.lanes


class ScopeDiffers(AssertionError):
    """The debug check (``FK_JUDGE_SCOPE_CHECK=1``): a scoped reading differs from the whole
    reading of the same net (J7): the scope missed a piece the net meets."""


def _checked(what, read, about):
    """The debug check: ``read(True)`` (scoped) against ``read(False)`` (whole); the scoped
    answer, or ``ScopeDiffers`` naming both."""
    # TEST: J7 tests/test_judge_p46_scope.py the check passes on a scoped reading
    _checking[0] = True
    try:
        a, b = read(True), read(False)
    finally:
        _checking[0] = False
    if repr(a) != repr(b):
        raise ScopeDiffers(f"{what} {about}: scoped {a!r} whole {b!r}")
    _checks[0] += 1
    return a


#: how many readings the debug check compared (``_checked``)
_checks = [0]
_checking = [False]


def _check_now() -> bool:
    return not _checking[0] and scopemod.check_on()


def _chosen(routed) -> dict:
    """{port path: Edge}: the edges the router chose for unpinned ports (G14)."""
    out = {}
    for rec in getattr(routed, "routes", ()) or ():
        for port, edge in getattr(rec, "edges", ()) or ():
            out.setdefault(port, edge)
    return out


def judge_unit(design, layout, table, unit: str, **kw) -> Judged:
    """Judge one unit alone, on the same basis as in place (A8, B9)."""
    return judge(design, layout, table, unit=unit, **kw)


def judge_net(design, layout, table, net: str, **kw) -> Judged:
    """Judge one net (B9). The router's own test of a standing route (S2)."""
    return judge(design, layout, table, only=net, **kw)


def net_met(design, layout, table, net: str, *, catalog=None, _scope=True):
    """Is ``net`` met on ``layout``: routed, connected, leaking nothing and meeting its asks (J1,
    A4)? True, False, or None when the design has no net of that name (as ``judge_net`` gives
    no line for it). The same answer as reading the net's line of ``judge_net`` (the router's
    ``standing._satisfied``), made more cheaply: where the net's route carries less than its
    total, the net is not met whatever its rows say, so the solves for each connection alone and
    for the first come along the belt (one max-flow an end, seconds on a large net) are not made.
    For callers that ask only whether a net is met; the figures, findings and lines are
    ``judge_net``'s."""
    # TEST: A4 tests/test_judge_pass24_quick.py net_met equals judge_net's line, short or met
    if _scope and _check_now():
        return _checked("net_met", lambda s: net_met(design, layout, table, net, catalog=catalog,
                                                     _scope=s), (net,))
    cat = _catalog(catalog)
    flat = flatmod.flatten(design, layout, table, None)
    fns = [fn for fn in flat.nets if fn.net == net]
    if not fns:
        return None
    if _scope:
        flat, g, lg = _scoped(flat, layout, cat, fns)
    else:
        g = carriersmod.graph(flat.layout, cat)
        lg = lanesmod.build(g, cat, flat)
    leakmap = leaksmod.leaks(lg, flat)
    long_runs = carriersmod.long_pipes(g, cat)
    _rows, jn, _fs = _grade(flat, lg, g, fns[0], leakmap.get(fns[0].net, ()), None, None,
                            long_runs, quick=True)
    return bool(jn.routed and jn.connected and not jn.leaks and jn.met
                and not baremod.bare(design, layout, cat, fns[0]))


def net_carried(design, layout, table, net: str, *, catalog=None, _scope=True):
    """Is ``net`` carried as it stands on ``layout`` (S2)? ``(loose, met)``: ``loose``, every
    driver reaches some consumer and every consumer is reached by some driver (N3 ``any``, the
    loosest reach: each input lane joined to an output lane); ``met``, ``net_met``'s answer (its
    own reach, no leak, its asks met), read only where ``loose`` holds (False otherwise). (None,
    None) when the design has no net of that name. One flattening, carrier graph and lane graph
    for both."""
    # TEST: S2 tests/test_router_p39_already_routed.py the router places nothing for a net carried
    #       as it stands, at each reach mode
    if _scope and _check_now():
        return _checked("net_carried", lambda s: net_carried(design, layout, table, net,
                                                             catalog=catalog, _scope=s), (net,))
    cat = _catalog(catalog)
    flat = flatmod.flatten(design, layout, table, None)
    fns = [fn for fn in flat.nets if fn.net == net]
    if not fns:
        return None, None
    fn = fns[0]
    if _scope:
        flat, g, lg = _scoped(flat, layout, cat, fns)
    else:
        g = carriersmod.graph(flat.layout, cat)
        lg = lanesmod.build(g, cat, flat)
    ok, _missing = reachmod.connected(lg, fn)
    loose = ok
    if not ok or fn.sushi:
        loose = reachmod.connected(lg, dataclasses.replace(fn, reach="any", sushi=False))[0]
    if not loose:
        return False, False
    leakmap = leaksmod.leaks(lg, flat)
    long_runs = carriersmod.long_pipes(g, cat)
    _rows, jn, _fs = _grade(flat, lg, g, fn, leakmap.get(fn.net, ()), None, None,
                            long_runs, quick=True)
    return True, bool(jn.routed and jn.connected and not jn.leaks and jn.met
                      and not baremod.bare(design, layout, cat, fn))


def part_carried(design, layout, table, unit: str, parts, *, catalog=None):
    """Is the part of a joined net written inside module ``unit`` (its nets ``parts``) carried
    by the pieces standing inside the module's area, read as the module judged alone (A8, J7:
    the module's edge ports are its ends)? ``(loose, met, missing)``: ``loose``, every driver
    reaches some consumer and every consumer is reached by some driver; ``met``, it connects at
    its own reach, leaks nothing and meets its own asks; ``missing``, text naming what is not
    reached or not met ("" where met). (None, None, "") when no net of ``unit`` holds the parts.
    A reading for the router (S2, B9, pass 44): a placed inside part that is carried is kept,
    and the outside part ends at the module's ports. Nothing outside the area is read."""
    # TEST: B9 S2 tests/test_router_p44_hierarchy.py a placed inside part is carried; one with a
    #       piece taken out is not, and its missing pair is named
    cat = _catalog(catalog)
    inst = design.instances.get(unit) if unit else None
    want = set(parts)
    whole = flatmod.flatten(design, layout, table, unit)
    mine = flatmod.flatten(design, layout, table, unit, nets=want)
    fn = next((n for n in mine.nets if want & set(n.parts)), None)
    area_v = inst.area if inst is not None else (getattr(design, "area", None) if not unit
                                                 else None)
    if fn is None or (unit and area_v is None):
        return None, None, ""
    flat = dataclasses.replace(whole, nets=tuple(n for n in whole.nets
                                                 if not want & set(n.parts)) + (fn,))
    node = layout.node
    lay = layout
    if area_v is not None:
        a = area_v.in_(node)
        area = set(a.cells(node)) if not hasattr(a, "tuple") else {
            (x, y) for x in range(a.tuple(node)[0], a.tuple(node)[2] + 1)
            for y in range(a.tuple(node)[1], a.tuple(node)[3] + 1)}
        # the entities standing wholly inside the area, found by cell (pass 46: the layout's
        # index, ``scope.index_of``; the same entities, in the layout's order)
        idx = scopemod.index_of(layout, cat)
        inside = {k for k in idx.on(area) if all(c in area for c in idx.cells[k])}
        lay = scopemod._sub(layout, inside)
    flat = dataclasses.replace(flat, layout=lay)
    g = carriersmod.graph(lay, cat)
    lg = lanesmod.build(g, cat, flat)
    ok, missing = reachmod.connected(lg, fn)
    loose = ok or reachmod.connected(lg, dataclasses.replace(fn, reach="any", sushi=False))[0]
    # leaks are read on the whole joined net (J1: a drop into a machine another part of the
    # same net feeds, through the player's belt, is no leak of this part)
    wflat = dataclasses.replace(whole, layout=lay)
    leakmap = leaksmod.leaks(lanesmod.build(g, cat, wflat), wflat)
    _rows, jn, _fs = _grade(flat, lg, g, fn, leakmap.get(fn.net, ()), None, None,
                            carriersmod.long_pipes(g, cat), quick=True)
    met = bool(jn.routed and jn.connected and not jn.leaks and jn.met)
    text = ""
    if not met:
        if missing:
            text = "; ".join(f"{d} -> {c}: {w}" for d, c, w in missing[:4])
        elif jn.leaks:
            text = "it leaks: " + "; ".join(jn.leaks[:2])
        else:
            text = jn.reason or f"can carry {jn.got:g}/s of {jn.asked:g}/s"
    return bool(loose), met, text


def ends(design, layout, table=None, *, catalog=None) -> Ends:
    """Find every end and report it (E1)."""
    cat = _catalog(catalog)
    flat = flatmod.flatten(design, layout, table)
    g = carriersmod.graph(layout, cat)
    lg = lanesmod.build(g, cat, flat)
    return find_ends(g, flat, lg, cat)


# -- grading one net -----------------------------------------------------------------------------
def _restrict(layout, unit, flat):
    """The layout of one unit alone: its instances' entities and the routes of its nets."""
    parts = {p for n in flat.nets for p in n.parts}
    keep = []
    for k, e in layout.entities.items():
        o = e.owner
        kind = owner_kind(o)
        if kind == "instance":
            if o == unit or o.startswith(unit + "/"):
                keep.append(k)
        elif kind == "net":
            if any(x in parts for x in o[1:].replace("+", "|").split("|")):
                keep.append(k)
    return layout.with_entities(remove=[k for k in layout.entities if k not in set(keep)])


def _end_nets(g, key) -> set:
    """The nets an underground end is named on: its ``net`` words and a route piece's owner
    (``~net/...``), each also without a part suffix (``c0:p3`` -> ``c0``)."""
    n = g.nodes[key]
    names = set(n.nets)
    if n.owner.startswith("~"):
        names.add(n.owner[1:])
    return names | {x.split(":", 1)[0] for x in names}


def _turned(g, fn) -> list:
    """[(a, b)]: the pairs of underground ends of one name the game links the wrong way (two
    exits whose tunnels meet within reach, or two entrances pointing at each other, nothing
    between: ``carriers._pair_undergrounds``' ``facing``) where either end is net ``fn``'s."""
    if not g.facing:
        return []
    names = set(fn.parts) | {fn.net}
    return [(a, b) for a, b in g.facing if names & (_end_nets(g, a) | _end_nets(g, b))]


def _stopped_findings(lg) -> list:
    """The ``filter-stops`` findings: each splitter lane its filter stops (``lanes.stopped``)."""
    # TEST: F1 tests/test_judge_p62_splitter_filter.py
    out = []
    for (key, lane), item in sorted(lanesmod.stopped(lg).items()):
        n = lg.graph.nodes[key]
        side = {"L": "left", "R": "right"}[lane]
        out.append(Finding(
            "filter-stops", f"{n.cell[0]},{n.cell[1]}",
            f"{key} sends {item} out on its filter's side, where nothing takes {item}: it waits "
            f"at the splitter and stops the {side} lane behind it, every item on that lane with "
            "it (the other lane runs on)", step="judge"))
    return out


def _turned_finding(g, a, b, where, cls=""):
    """The ``ug-turned`` finding of a pair ``_turned`` gives (F1)."""
    na, nb = g.nodes[a], g.nodes[b]
    gap = abs(na.cell[0] - nb.cell[0]) + abs(na.cell[1] - nb.cell[1])
    what = "two entrances pointing at each other" if na.ug == "in" else \
        "two exits whose tunnels meet"
    return Finding("ug-turned", where,
                   f"{a} and {b} are {what}, {gap} cell{'s' if gap != 1 else ''} apart, the same "
                   "kind of underground with nothing between: the game links them as it builds "
                   "them and turns one round, so the layout is not what the game builds",
                   step="judge", cls=cls)


def _route_pieces(flat, fn) -> int:
    """How many route pieces (carriers placed for it) the net has."""
    names = set(fn.parts) | {fn.net}
    n = 0
    for e in flat.layout.entities.values():
        if owner_kind(e.owner) == "net" and names & set(e.owner[1:].replace("+", "|").split("|")):
            n += 1
    return n


def _rec_of(routed, fn):
    if routed is None:
        return None
    for name in (fn.net,) + tuple(fn.parts):
        r = routed.of(name)
        if r is not None:
            return r
    return None


def _grade(flat, lg, g, fn, leaks, routed, options, long_runs, quick=False):
    from ..router.result import FAILED, UNFINISHED
    rec = _rec_of(routed, fn)
    pieces = _route_pieces(flat, fn)
    solid = [c for c in fn.connections]
    ok, missing = reachmod.connected(lg, fn)
    # S2: the loosest reach (N3 ``any``), the router's first test of a net carried as it stands;
    # a net joined by its own reach is joined by it (every pair), a sushi net is read again
    loose = ok
    if not ok or fn.sushi:
        loose = reachmod.connected(lg, dataclasses.replace(fn, reach="any", sushi=False))[0]
    # F1: an underground end of the net that the game links with another of its name the wrong
    # way (two lone exits back to back) is turned round as it is built: the net as placed is not
    # the net the game builds, so it is not connected
    # TEST: F1 tests/test_router_p40_lone_exits.py two lone exits back to back within reach are
    #       a ug-turned finding and their net is not connected
    turned = _turned(g, fn)
    if turned:
        ok = loose = False
    drivers = [c for c in solid if c.role != CONSUMER]
    consumers = [c for c in solid if c.role == CONSUMER]
    pairs = bool(drivers and consumers)
    failed = rec is not None and rec.state in (FAILED, UNFINISHED)
    is_routed = (not failed) and (pieces > 0 or (pairs and ok) or not pairs)
    reason = ""
    if failed:
        reason = rec.reason or rec.state
    elif not is_routed:
        reason = "no route pieces placed and its connections are not joined"
    findings = []
    # the figures
    fluid_short = None
    if fn.fluid:
        run = _long_run(lg, fn, long_runs)
        carried = fn.total if (ok and run is None) else 0.0
        # a pump on the net's route moves only its rated flow (offshore pumps are asks: the net's
        # own driver says them); the net carries no more than its slowest pump
        # TEST: Q9 a net through one pump carries no more than the pump's rate per second
        names = set(fn.parts) | {fn.net}
        pumps = [ratesmod.pump_rate(e.name, lg.catalog) for e in flat.layout.entities.values()
                 if lg.catalog.has_entity(e.name) and lg.catalog.kind(e.name) == "pump"
                 and names & set(carriersmod._names(e.attr("net") or ""))]
        if pumps:
            carried = min(carried, min(pumps))
        flows = flowmod.NetFlow({}, {}, carried, {})
        for c in solid:
            v = c.figure if (ok and run is None) else 0.0
            if pumps:                          # Q9: no connection gets more than the pump moves
                v = min(v, min(pumps))
            flows.alone[c.port] = None if c.figure <= 0 else v
            flows.together[c.port] = None if (c.figure <= 0 or c.intermittent) else v
        fluid_short = run
    else:
        shared = flowmod.reserved_for(lg, flat, fn.net)
        flows = flowmod.net_flow(lg, fn, shared, quick=quick)
        if flows.short:
            # the quick reading (``net_met``): the net's together test failed, so the net is not
            # met whatever its rows say; nothing else is graded
            jn = JudgeNet(net=fn.net, routed=is_routed, connected=ok, leaks=tuple(leaks),
                          asked=fn.total, got=flows.total, met=False, reason=reason,
                          sushi=fn.sushi, limit=fn.limit, loose=loose)
            return [], jn, findings
    rows = []
    # what the net's consumers draw at most: the steady ones together, or one intermittent one
    # alone (A6); None with no consumer. A driver offering more than that is never short (the
    # owner, 2026-12-13: "There ideally should not be friction in overdelivering at each point")
    draw = None
    if consumers:
        draw = max(sum(c.figure for c in consumers if not c.intermittent),
                   max((c.figure for c in consumers if c.intermittent), default=0.0))
    for c in solid:
        a, t = flows.alone.get(c.port), flows.together.get(c.port)
        if c.figure <= 0 or fn.sushi:          # N10: a sushi net's rates are not judged
            met = True
        elif c.intermittent:
            met = config.met(c.figure, a or 0.0)
        elif c.role != CONSUMER:
            # A4: a driver's own test is alone; together, what is owed is the net's total, and
            # the net's test holds it. Its together figure (the drivers first come along the
            # belt, a drop getting the room left past it, F1) is kept as the route's figure there,
            # but a driver that waits because the consumers cannot take the total, or because
            # the drivers offer more than it, is not itself short: that is the consumers' or the
            # net's shortfall, and charging it to the drivers carried it onto connections whose
            # route can carry their figure (bay-ldsbay fe1, bay-redbay iron: furnace takes
            # "can carry 0/s"). Nor is a driver whose own figure is above what the net's
            # consumers draw (a module port's written rate across a crossing, A5): it is held to
            # the draw; its row keeps its figure (A3)
            # TEST: A4 a driver offering more than its net's consumers draw is met at the draw
            met = config.met(c.figure if draw is None else min(c.figure, draw), a or 0.0)
        else:
            met = config.met(c.figure, a or 0.0) and config.met(c.figure, t or 0.0)
        rows.append(JudgeRow(net=fn.net, port=c.port, role=c.role, asked=c.figure, alone=a,
                             together=t, met=met, joined=len(fn.parts) > 1,
                             intermittent=c.intermittent))
    got = flows.total
    asked = fn.total
    if not solid and fn.kissed:
        # J7 G14: every end kisses another: the crossing carries what the two sides give
        got = asked
    net_met = all(r.met for r in rows) and (asked <= 0 or fn.sushi or config.met(asked, got))
    if not pairs and not rows:
        net_met = True
    if fluid_short is not None:            # N5: an over-long run moves nothing, asked or not
        net_met = False
    # the class
    cls = bound = where = ""
    short_rows = [r for r in rows if not r.met]
    if not is_routed or not ok or not net_met:
        worst = None
        cut = ()
        if short_rows:
            worst = min(short_rows, key=lambda r: (r.got or 0.0) / (r.asked or 1.0))
            cut = flows.cuts.get(worst.port, ())
        if fluid_short is not None:
            cut = ()
        cls, bound, where = shortmod.classify(fn, worst, lg, flat.layout, options, rec, cut=cut,
                                              long_runs=(fluid_short,) if fluid_short else ())
        if ok and is_routed and net_met:
            cls = bound = ""
    # findings
    if not is_routed:
        findings.append(Finding("unrouted", fn.net, f"no route: {reason}", step="judge", cls=cls,
                                advice=bound))
    for a, b in turned:
        findings.append(_turned_finding(g, a, b, fn.net, cls))
    if not ok and (missing or not turned):
        reached = len(missing) < max(1, len(drivers) * len(consumers))
        what = "; ".join(f"{d} -> {c}: {w}" for d, c, w in missing[:4])
        more = len(missing) - 4
        if more > 0:
            what += f" ... {more} more"
        findings.append(Finding("partly-connected" if reached else "no-route", fn.net,
                                f"not connected: {what}", step="judge", cls=cls))
    for text in leaks:
        findings.append(Finding("leak", fn.net, text, step="judge"))
    for r in short_rows:
        why = ""
        if r.alone is not None and config.met(r.asked, r.alone) and asked > 0 \
                and not config.met(asked, got):
            # J2: met alone, short only with the net drawing: the net's route carries less than
            # its total, and the consumers share it first come along the belt (F1)
            why = (f" with the net drawing (alone {r.alone:.4g}/s): the net's route carries "
                   f"{got:.4g}/s of the {asked:.4g}/s asked, shared first come along the belt"
                   + (f", at capacity at {where}" if where else ""))
        # A5 J7: a connection of a joined net is named with the net it was written in (the input
        # of a merge that falls short is named by its own net)
        # TEST: J7 tests/test_merge_p39_merge.py the short input of a merge is named with its net
        part = next((c.part for c in solid if c.port == r.port), "")
        part = f" (its part {part})" if part and part != fn.net and len(fn.parts) > 1 else ""
        findings.append(Finding(
            "short", r.port, f"net {fn.net}{part} asked {r.asked:.4g}/s, the route can carry "
            f"{(r.got or 0.0):.4g}/s there" + why, step="judge", cls=cls))
    if len([c for c in consumers if not c.intermittent]) > 1 and not fn.sushi:
        for c in consumers:
            if c.figure <= 0 and not c.intermittent and c.source in ("", JOINING):
                findings.append(Finding(
                    "no-rate", c.port, f"consumer of net {fn.net} has no figure and shares the "
                    "net with other consumers: it is owed joining only", step="judge",
                    advice="write rate=", warning=True))
    together_short = ()
    if ok and is_routed and not net_met and not short_rows:
        together_short = _together_short(fn, flows, asked, got, lg)
    jn = JudgeNet(net=fn.net, routed=is_routed, connected=ok, leaks=tuple(leaks),
                  asked=asked, got=got, met=net_met, cls=cls, bound=bound,
                  reason=reason or ("; ".join(f"{d}->{c}: {w}" for d, c, w in missing[:2]))
                  or ("an underground end the game turns round" if turned else ""),
                  where=where, sushi=fn.sushi, limit=fn.limit, loose=loose)
    if together_short:
        jn = dataclasses.replace(jn, shared=together_short)
        findings.append(Finding(
            "short", fn.net, f"net {fn.net} asked {asked:.4g}/s of all its connections together, "
            f"the route can carry {got:.4g}/s: " + "; ".join(together_short), step="judge",
            cls=cls))
    _ = DESIGN_BOUND
    return rows, jn, findings


def _together_short(fn, flows, asked, got, lg) -> tuple:
    """(text, ...): the connections that share a short of a net's together test when no
    connection is short alone or together by its own figure (A4, J2): the carriers on the
    together test's cut and the connections that draw."""
    # TEST: A4 J2 tests/test_judge_pass18_together_names.py
    side = {"L": "left", "R": "right"}
    ports = [c.port for c in fn.connections if c.figure > 0 and not c.intermittent]
    cut = sorted({f"{x.key}" + (f" {side.get(x.lane, x.lane)} lane" if x.lane else "")
                  for p in ports for x in flows.cuts.get(p, ())})
    text = "shared by " + ", ".join(ports[:8]) + (f" ... {len(ports) - 8} more"
                                                   if len(ports) > 8 else "")
    if cut:
        text += "; at capacity: " + ", ".join(cut[:6]) + (" ..." if len(cut) > 6 else "")
    return (text,)


def _long_run(lg, fn, long_runs):
    """The first of ``long_runs`` the net's fluid stands in or goes through: one its pipes name,
    or one reached from its ends (pipes a Literal or a player laid name no net)."""
    if not long_runs:
        return None
    ends = {nid for c in fn.connections for nid in reachmod._fluid_ends(lg, c)}
    wet = lg.graph.fluid_reach(ends, ok=lambda nid: True, stops=lg.stops)
    canon = lg.canon
    for run in long_runs:
        if fn.net in {canon.get(x, x) for x in run.nets} or not wet.isdisjoint(run.boxes):
            return run
    return None


def _line(jn, rows) -> str:
    head = f"net {jn.net}: "
    bits = []
    if not jn.routed:
        bits.append(f"not routed ({jn.reason})")
    elif not jn.connected:
        bits.append(f"not connected ({jn.reason})")
    if jn.leaks:
        bits.append(f"{len(jn.leaks)} leak{'s' if len(jn.leaks) != 1 else ''}: {jn.leaks[0]}")
    if not jn.met and jn.connected:
        short = [r for r in rows if not r.met]
        # a row is the route's capacity at the connection (A1), not what flows there
        bits.append("short: " + ", ".join(
            f"{r.port} asked {r.asked:.3g} can carry {(r.got or 0.0):.3g}" for r in short[:3])
            if short else
            f"short together: asked {jn.asked:.3g} can carry {jn.got:.3g}"
            + (f" ({'; '.join(jn.shared)})" if jn.shared else ""))
    if jn.cls:
        bits.append(f"{jn.cls}" + (f" ({jn.bound})" if jn.bound else "")
                    + (f" [{jn.where}]" if jn.where else ""))
    said = f' (limited "{jn.limit}")' if jn.limit is not None else ""
    if jn.sushi:                            # N10: joining only, and the verdict says so
        # N8, J8: the toolkit's hands off the sushi belt are unfiltered; filtering them is the
        # player's, by circuit (the owner, 2026-12-13), said once beside the `limited` text
        tail = ("sushi: joining only, its rates are not judged; its hands are unfiltered "
                "(filtering them is the player's, by circuit)")
        if not bits:
            return head + "complete, " + tail + said
        return head + "; ".join(bits) + "; " + tail + said
    if not bits:
        return head + f"complete, can carry {jn.got:.3g}/s, {jn.asked:.3g}/s asked" + said
    return head + "; ".join(bits) + said

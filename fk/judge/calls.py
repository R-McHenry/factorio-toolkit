"""The judge as calls: a whole build, one unit, one net; and the ends (J1-J7, A7, A8, B9, E1).

One judge grades every route, on three things (J1): every driver reaches every consumer as the
net's reach mode asks; nothing leaks; and the net's asks are met (A4, with the one tolerance of
``fk.config.met``, A7). A net with no route is reported with a reason, never raised (J2). The
judge never stops a build (J6).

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
from ..report import DESIGN_BOUND, Finding
from . import carriers as carriersmod
from . import flat as flatmod
from . import flow as flowmod
from . import lanes as lanesmod
from . import leaks as leaksmod
from . import reach as reachmod
from . import shortfall as shortmod
from .ends import Ends, find_ends
from .table import Judged, JudgeNet, JudgeRow, verdict_of

__all__ = ["judge", "judge_unit", "judge_net", "ends"]


def _catalog(catalog):
    if catalog is not None:
        return catalog
    from ..facts.catalog import Catalog
    return Catalog.load()


def judge(design, layout, table, *, routed=None, options=None, catalog=None,
          unit: str | None = None, only: str | None = None) -> Judged:
    """Judge every net of a design on a layout against the ask table.

    ``routed`` (the router's result) and ``options`` let a shortfall be classed *limited by
    setting* (J3); without them the judge classes on the design's bounds alone.
    """
    # TEST: J1 the three things, each failing alone
    # TEST: J2 J6 an unroutable net is a row and a finding; nothing raises
    # TEST: A7 the same tolerance in every comparison
    # TEST: C5 the judge's figure is within the judge tolerance of the oracle's (corpus)
    # TEST: N10 a sushi net's line says joining only and its rates are not judged; a sushi net
    #       short of every rate but joined is complete
    # TEST: N8 a net's `limited` text is on its judge line
    # TEST: N11 a loop (the end buffer's out port drives the net) is judged as any net from the
    #       buffer's out port to its in port
    # TEST: J8 a wire or a circuit condition on an inserter changes no verdict: nothing in
    #       fk.judge reads a wire, a signal or a setting's condition
    cat = _catalog(catalog)
    flat = flatmod.flatten(design, layout, table, unit, edges=_chosen(routed))
    if unit:
        flat = dataclasses.replace(flat, layout=_restrict(layout, unit, flat))
    g = carriersmod.graph(flat.layout, cat)
    lg = lanesmod.build(g, cat, flat)
    leakmap = leaksmod.leaks(lg, flat)
    long_runs = carriersmod.long_pipes(g, cat)
    rows, nets, found, lines = [], [], [], []
    for fn in flat.nets:
        if only is not None and only != fn.net and only not in fn.parts:
            continue
        net_rows, jn, fs = _grade(flat, lg, g, fn, leakmap.get(fn.net, ()), routed, options,
                                  long_runs)
        rows += net_rows
        nets.append(jn)
        found += fs
        lines.append(_line(jn, net_rows))
    verdict = verdict_of(nets)
    lines.append(verdict.line())
    return Judged(rows=tuple(rows), nets=tuple(nets), verdict=verdict, findings=tuple(found),
                  lines=tuple(lines))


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


def _route_pieces(flat, fn) -> int:
    """How many route pieces (carriers laid for it) the net has."""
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


def _grade(flat, lg, g, fn, leaks, routed, options, long_runs):
    from ..router.result import FAILED, UNFINISHED
    rec = _rec_of(routed, fn)
    pieces = _route_pieces(flat, fn)
    solid = [c for c in fn.connections]
    ok, missing = reachmod.connected(lg, fn)
    drivers = [c for c in solid if c.role != CONSUMER]
    consumers = [c for c in solid if c.role == CONSUMER]
    pairs = bool(drivers and consumers)
    failed = rec is not None and rec.state in (FAILED, UNFINISHED)
    is_routed = (not failed) and (pieces > 0 or (pairs and ok) or not pairs)
    reason = ""
    if failed:
        reason = rec.reason or rec.state
    elif not is_routed:
        reason = "no route pieces laid and its connections are not joined"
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
        flows = flowmod.net_flow(lg, fn, shared)
    rows = []
    gated = leaksmod.lane_gate(lg, flat, fn) if not fn.fluid else set()
    for c in solid:
        a, t = flows.alone.get(c.port), flows.together.get(c.port)
        if c.port in gated:                    # a lane that holds what its port does not say (F1)
            a, t = (None if a is None else 0.0), (None if t is None else 0.0)
        if c.figure <= 0 or fn.sushi:          # N10: a sushi net's rates are not judged
            met = True
        elif c.intermittent:
            met = config.met(c.figure, a or 0.0)
        else:
            met = config.met(c.figure, a or 0.0) and config.met(c.figure, t or 0.0)
        rows.append(JudgeRow(net=fn.net, port=c.port, role=c.role, asked=c.figure, alone=a,
                             together=t, met=met, joined=len(fn.parts) > 1,
                             intermittent=c.intermittent))
    got = flows.total
    net_met = all(r.met for r in rows) and (fn.total <= 0 or fn.sushi or config.met(fn.total, got))
    if not pairs and not rows:
        net_met = True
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
                                              long_runs=long_runs)
        if ok and is_routed and net_met:
            cls = bound = ""
    # findings
    if not is_routed:
        findings.append(Finding("unrouted", fn.net, f"no route: {reason}", step="judge", cls=cls,
                                advice=bound))
    if not ok:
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
        findings.append(Finding(
            "short", r.port, f"net {fn.net} asked {r.asked:.4g}/s, the route can carry "
            f"{(r.got or 0.0):.4g}/s there", step="judge", cls=cls))
    if len([c for c in consumers if not c.intermittent]) > 1 and not fn.sushi:
        for c in consumers:
            if c.figure <= 0 and not c.intermittent and c.source in ("", JOINING):
                findings.append(Finding(
                    "no-rate", c.port, f"consumer of net {fn.net} has no figure and shares the "
                    "net with other consumers: it is owed joining only", step="judge",
                    advice="write rate=", warning=True))
    jn = JudgeNet(net=fn.net, routed=is_routed, connected=ok, leaks=tuple(leaks),
                  asked=fn.total, got=got, met=net_met, cls=cls, bound=bound,
                  reason=reason or ("; ".join(f"{d}->{c}: {w}" for d, c, w in missing[:2])),
                  where=where, sushi=fn.sushi, limit=fn.limit)
    _ = DESIGN_BOUND
    return rows, jn, findings


def _long_run(lg, fn, long_runs):
    canon = lg.canon
    for run in long_runs:
        if fn.net in {canon.get(x, x) for x in run.nets}:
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
            + (f", asked {jn.asked:.3g} can carry {jn.got:.3g} together"
               if not short else ""))
    if jn.cls:
        bits.append(f"{jn.cls}" + (f" ({jn.bound})" if jn.bound else "")
                    + (f" [{jn.where}]" if jn.where else ""))
    said = f' (limited "{jn.limit}")' if jn.limit is not None else ""
    if jn.sushi:                            # N10: joining only, and the verdict says so
        if not bits:
            return head + "complete, sushi: joining only, its rates are not judged" + said
        return head + "; ".join(bits) + "; sushi: joining only, its rates are not judged" + said
    if not bits:
        return head + f"complete, can carry {jn.got:.3g}/s, {jn.asked:.3g}/s asked" + said
    return head + "; ".join(bits) + said

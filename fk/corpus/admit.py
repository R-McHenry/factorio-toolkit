"""Admission (C2, C4).

A design is admitted when its layout is built in the oracle's bare world and, on a settled
measurement, every consumer end measures within the oracle tolerance of the design's own figure in
Lua mode, and every intermittent connection carries its rate. Reach modes, balance included, are
checked by the judge's connection test and are not measured in the oracle.

The owner's answer (2026-12-13, relayed): "matching lua mode means it's a fine routing job", and
"corpus designs that have downstream shortfall just hit whatever rate they hit", and "it doesn't
matter what percentage it gets as long as it's not zero or too easy". So neither the
judge's verdict (complete or short) nor Lua mode against the design's ask (short by design, C4)
is a condition of admission: the judge against the game (C5) and short by design are reported
beside it, as warnings. A design that does not route complete at any round is measured on the
last round's layout, the best the router laid. An end where Lua mode makes nothing measures
nothing: that entry is not admitted (``makes-nothing``).

A sushi net (N7) is admitted on joining: PROVISIONAL (C1/C2/N10; NOTES.md "Sushi admission
(corpus pass 14)"), part 12 says nothing yet of what admission owes a net whose rates are not
asked. In the routed oracle, its drivers given the oracle's stated trickle
(``fk.oracle.oracle.SUSHI_TRICKLE``), each item of the net arrives at each consumer that takes it
and at its end buffer, and the net does not jam (``sushi-jam``). Its connections are not among the
consumers compared with Lua mode; the design's ordinary ends downstream are compared as usual.
"""
from __future__ import annotations

from dataclasses import dataclass

from .. import config
from ..report import Finding, Result

__all__ = ["Admission", "admit", "short_by_design", "figures", "sushi_of", "sushi_joined",
           "unsteady", "tolerance_only", "compare"]


@dataclass(frozen=True)
class Admission(Result):
    admitted: bool = False
    rows: tuple = ()                # ((port, own figure, measured, within), ...)
    #: a sushi net's consumers, admitted on joining (provisional, N10):
    #: ((net, port, ((item, arrived), ...), joined), ...)
    sushi: tuple = ()


def figures(own) -> dict:
    """The design's own figures as {port: items per second}, from a Lua-mode ``Measurement``
    (its rows' ``got``), a mapping, or ``((port, rate), ...)`` (an entry's ``own``)."""
    if hasattr(own, "rows"):
        return {r.port: float(r.got) for r in own.rows if r.got is not None}
    return {p: float(v) for p, v in dict(own).items()}


def ends(design) -> frozenset:
    """The ports C2 counts as consumers: those the design's top level names in a net. The ports
    inside its modules are where the design's own parts meet; what they carry follows from the
    ends being met, and the judge's accuracy (C5) is read at the ends too."""
    from ..oracle.oracle import top_ports
    return top_ports(design)


def sushi_of(design, table) -> frozenset:
    """The sushi nets of the ask table (N7): their connections are admitted on joining, not by a
    figure (provisional, C1/C2/N10)."""
    from ..oracle.oracle import sushi_nets
    return frozenset(sushi_nets(design, table))


def sushi_joined(design, table, measurement) -> tuple:
    """A sushi net's admission on joining (PROVISIONAL, C1/C2/N10): each consumer of the net in
    the ask table has every item the oracle reads for it arrived over the last window, and the
    net is not among the measurement's ``jams``. The drivers are given the oracle's stated
    trickle (``SUSHI_TRICKLE``, the measurement's sushi head line); nothing of theirs is
    compared. -> (rows ((net, port, ((item, arrived), ...), joined), ...), findings)."""
    # TEST: N10 a sushi consumer with every item arrived and no jam is joined
    # TEST: N10 an item not arrived at one consumer refuses, naming the item and the port
    # TEST: N10 a sushi-jam refuses even when every item arrived
    from ..design.model import CONSUMER
    from ..oracle.oracle import SUSHI_TRICKLE
    rows, findings = [], []
    arrived = tuple(getattr(measurement, "arrived", ()) or ())
    jams = set(getattr(measurement, "jams", ()) or ())
    top = ends(design)
    for net in sorted(sushi_of(design, table)):
        seen = set()
        for r in table.rows:
            if r.net != net or r.role != CONSUMER or r.port in seen or r.port not in top:
                continue
            seen.add(r.port)
            items = tuple((it, bool(ok)) for n, port, role, it, ok in arrived
                          if n == net and port == r.port and role == CONSUMER)
            ok = bool(items) and all(a for _it, a in items)
            rows.append((net, r.port, items, ok))
            if not items:
                findings.append(Finding("sushi-not-joined", r.port,
                                        f"sushi net {net}: the oracle read no item arriving at "
                                        f"{r.port}", step="corpus"))
            for it, a in items:
                if not a:
                    findings.append(Finding("sushi-not-joined", r.port,
                                            f"sushi net {net}: {it} did not arrive at {r.port} "
                                            f"(drivers given {SUSHI_TRICKLE:g}/s of each item)",
                                            step="corpus"))
        if net in jams:
            findings.append(Finding("sushi-jam", net, f"sushi net {net} jammed in the oracle "
                                    f"(drivers given {SUSHI_TRICKLE:g}/s of each item)",
                                    step="corpus"))
    return tuple(rows), tuple(findings)


def unsteady(measurement) -> tuple:
    """A measurement that never settled (O4: ``Measurement.steady`` False, or its finding
    ``not-steady``) is no steady state: its figures are a factory still filling, and no admission
    is made on them (C2). -> findings."""
    # TEST: C2 O4 a not-steady measurement refuses admission though every figure is within
    if getattr(measurement, "steady", None) is False or any(
            f.code == "not-steady" for f in getattr(measurement, "findings", ()) or ()):
        return (Finding("not-steady", "oracle", "the oracle's measurement did not settle within "
                        "its bound: its figures are no steady state and are not admitted on "
                        "(C2, O4)", step="corpus"),)
    return ()


def short_by_design(design, table, own, share=None) -> tuple:
    """The asks the design does not make in Lua mode (C4): findings, each with the measurement,
    as warnings: REPORTED, never a refusal (the owner, 2026-12-13: a design with a downstream
    shortfall hits whatever rate it hits). An ask is made when Lua mode gives at least
    ``1 - share`` of it (``config.admits``; default the corpus's one setting, ``config.ORACLE``,
    not A7's ask tolerance)."""
    # TEST: C4 Lua mode at 98.5% of the ask is not short by design at ORACLE 0.05
    share = config.ORACLE if share is None else share
    fig = figures(own)
    out = []
    top = ends(design)
    sushi = sushi_of(design, table)
    for row in table.rows:
        if row.net in sushi:
            continue                # a sushi net's rates are not asked (N10, provisional)
        if row.role != "consumer" or row.figure <= 0 or row.port not in top:
            continue
        got = fig.get(row.port)
        if got is None:
            continue                # a connection Lua mode could not move (O7) is listed there
        if not config.admits(row.figure, got, share):
            out.append(Finding("short-by-design", row.port,
                               f"asks {row.figure:g}/s, the design makes {got:g}/s in Lua mode "
                               f"({got / row.figure:.1%}, under {1 - share:.0%})",
                               step="corpus", warning=True,
                               advice="reported only: admission reads the route against Lua "
                                      "mode (C2)"))
    return tuple(out)


def compare(design, table, own, measurement, share=None) -> tuple:
    """Part 12's comparisons with the oracle tolerance at ``share`` (default ``config.ORACLE``),
    the one rule both the corpus run and ``admit`` read (C2): each consumer end of the design
    within ``share`` of its own figure in Lua mode; an end Lua mode makes nothing at is not met
    (``makes-nothing``); a consumer end with a figure that the oracle gave no row for is not met;
    each intermittent connection carries its rate alone. A sushi net is not compared (N10).
    -> (rows ((port, own figure or asked, measured, within), ...), findings)."""
    # TEST: C2 a consumer end the oracle gave no row for is a row not met
    share = config.ORACLE if share is None else share
    fig = figures(own)
    top = ends(design)
    sushi = sushi_of(design, table)
    rows, findings = [], []
    rows_of = tuple(getattr(measurement, "rows", ()) or ())
    for r in rows_of:
        if r.net in sushi:
            continue                # admitted on joining, not against Lua mode (N10)
        if r.intermittent:
            ok = bool(r.alone is not None and config.admits(r.asked, r.alone, share))
            rows.append((r.port, r.asked, r.alone, ok))
            if not ok:
                findings.append(Finding("rate-not-carried", r.port,
                                        f"an intermittent connection carries {r.alone} of its "
                                        f"rate {r.asked:g}/s alone", step="corpus"))
            continue
        ref = fig.get(r.port)
        if r.role != "consumer" or ref is None or r.port not in top:
            continue
        got = float(r.got or 0.0)
        if ref <= 0 and r.asked:
            # TEST: C2 an end Lua mode makes nothing at is not admitted ("not zero")
            rows.append((r.port, ref, got, False))
            findings.append(Finding("makes-nothing", r.port,
                                    f"the design makes nothing there in Lua mode (asked "
                                    f"{r.asked:g}/s): the route measures nothing (the owner, "
                                    "2026-12-13: an entry must not be zero)", step="corpus"))
            continue
        ok = config.within(got, ref, share)
        rows.append((r.port, ref, got, ok))
        if not ok:
            findings.append(Finding("outside-oracle-tolerance", r.port,
                                    f"measures {got:g}/s against its own figure {ref:g}/s "
                                    f"(tolerance {share:.0%})", step="corpus"))
    seen = {r.port for r in rows_of}
    for row in getattr(table, "rows", ()) or ():   # no row from the oracle: not met (C2)
        ref = fig.get(row.port)
        if row.net in sushi or row.port in seen:
            continue
        if row.role != "consumer" or ref is None or row.port not in top:
            continue
        seen.add(row.port)
        rows.append((row.port, ref, None, False))
        findings.append(Finding("outside-oracle-tolerance", row.port,
                                f"the oracle measured no row for it; its own figure is "
                                f"{ref:g}/s", step="corpus"))
    return tuple(rows), tuple(findings)


def tolerance_only(design, table, own, measurement, share=None) -> bool:
    """Whether every comparison of ``compare`` holds at ``share`` (default
    ``config.ORACLE_MARK``, REPORT ONLY). The corpus report marks an entry that passes these at
    the mark and not at ``ORACLE``."""
    # TEST: C2 a consumer at 94.4% of its own figure passes at the mark, not at ORACLE
    share = config.ORACLE_MARK if share is None else share
    rows, _f = compare(design, table, own, measurement, share)
    return all(ok for *_x, ok in rows)


def admit(entry, design, layout, table, *, own=None, measurement=None, judged=None,
          factorio=None) -> Admission:
    """Measure a routed layout for admission.

    ``own``: the design's Lua-mode figures (default: the entry's, else ``lua_mode``).
    ``measurement`` and ``judged``: the oracle's and the judge's results for ``layout`` where the
    caller has them already (default: measure and judge here).
    """
    # TEST: C2 each of the three conditions failing alone refuses admission
    from .. import api
    from ..oracle.oracle import adopt
    layout = adopt(design, layout)
    if getattr(entry, "research", ""):
        api.force(research=entry.research)        # F2: the force the entry is measured for
    if own is None:
        own = entry.own or api.lua_mode(design, table, factorio=factorio)
    fig = figures(own)
    if measurement is None:
        measurement = api.measure(design, layout, table, factorio=factorio)
    if judged is None:
        judged = api.judge(design, layout, table)
    rows, findings = [], list(short_by_design(design, table, fig))
    findings.extend(unsteady(measurement))
    crows, cfind = compare(design, table, fig, measurement, config.ORACLE)
    rows.extend(crows)
    findings.extend(cfind)
    srows, sfind = sushi_joined(design, table, measurement)    # provisional (C1/C2/N10)
    findings.extend(sfind)
    for n in judged.nets:           # the reach modes: the judge's connection test (C2)
        if not n.connected:
            findings.append(Finding("not-connected", n.net, n.reason or "a driver does not "
                                    "reach every consumer as the reach mode asks",
                                    step="corpus"))
    ok = not any(not f.warning for f in findings)
    return Admission(admitted=ok, rows=tuple(rows), sushi=srows, findings=tuple(findings),
                     lines=tuple([f"{entry.name}: {'admitted' if ok else 'not admitted'}"]
                                 + [f.text() for f in findings]))

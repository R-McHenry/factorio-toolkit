"""Admission (C2, C4).

A design is admitted when its layout is built in the oracle's bare world, every consumer
measures within the oracle tolerance of the design's own figure in Lua mode, and every
intermittent connection carries its rate. Reach modes, balance included, are checked by the
judge's connection test and are not measured in the oracle.

A design that does not make an ask in Lua mode is short by design: its design or its ask is
corrected, with that measurement as the reason, before any route is graded against it (C4).
"""
from __future__ import annotations

from dataclasses import dataclass

from .. import config
from ..report import Finding, Result

__all__ = ["Admission", "admit", "short_by_design", "figures"]


@dataclass(frozen=True)
class Admission(Result):
    admitted: bool = False
    rows: tuple = ()                # ((port, own figure, measured, within), ...)


def figures(own) -> dict:
    """The design's own figures as {port: items per second}, from a Lua-mode ``Measurement``
    (its rows' ``got``), a mapping, or ``((port, rate), ...)`` (an entry's ``own``)."""
    if hasattr(own, "rows"):
        return {r.port: float(r.got or 0.0) for r in own.rows}
    return {p: float(v) for p, v in dict(own).items()}


def short_by_design(design, table, own) -> tuple:
    """The asks the design does not make in Lua mode (C4): findings, each with the measurement."""
    fig = figures(own)
    out = []
    for row in table.rows:
        if row.role != "consumer" or row.figure <= 0:
            continue
        got = fig.get(row.port)
        if got is None:
            continue                # a connection Lua mode could not move (O7) is listed there
        if not config.met(row.figure, got):
            out.append(Finding("short-by-design", row.port,
                               f"asks {row.figure:g}/s, the design makes {got:g}/s in Lua mode",
                               step="corpus",
                               advice="correct the design or the ask, with this measurement "
                                      "as the reason (C4)"))
    return tuple(out)


def admit(entry, design, layout, table, *, own=None, measurement=None, judged=None,
          factorio=None) -> Admission:
    """Measure a routed layout for admission.

    ``own``: the design's Lua-mode figures (default: the entry's, else ``lua_mode``).
    ``measurement`` and ``judged``: the oracle's and the judge's results for ``layout`` where the
    caller has them already (default: measure and judge here).
    """
    # TEST: C2 each of the three conditions failing alone refuses admission
    from .. import api
    if own is None:
        own = entry.own or api.lua_mode(design, table, factorio=factorio)
    fig = figures(own)
    if measurement is None:
        measurement = api.measure(design, layout, table, factorio=factorio)
    if judged is None:
        judged = api.judge(design, layout, table)
    rows, findings = [], list(short_by_design(design, table, fig))
    for r in measurement.rows:
        ref = fig.get(r.port)
        if r.intermittent:
            ok = bool(r.alone is not None and config.met(r.asked, r.alone))
            rows.append((r.port, r.asked, r.alone, ok))
            if not ok:
                findings.append(Finding("rate-not-carried", r.port,
                                        f"an intermittent connection carries {r.alone} of its "
                                        f"rate {r.asked:g}/s alone", step="corpus"))
            continue
        if r.role != "consumer" or ref is None:
            continue
        got = float(r.got or 0.0)
        ok = config.within(got, ref, config.ORACLE)
        rows.append((r.port, ref, got, ok))
        if not ok:
            findings.append(Finding("outside-oracle-tolerance", r.port,
                                    f"measures {got:g}/s against its own figure {ref:g}/s "
                                    f"(tolerance {config.ORACLE:.0%})", step="corpus"))
    for n in judged.nets:           # the reach modes: the judge's connection test (C2)
        if not n.connected:
            findings.append(Finding("not-connected", n.net, n.reason or "a driver does not "
                                    "reach every consumer as the reach mode asks",
                                    step="corpus"))
    ok = not findings
    return Admission(admitted=ok, rows=tuple(rows), findings=tuple(findings),
                     lines=tuple([f"{entry.name}: {'admitted' if ok else 'not admitted'}"]
                                 + [f.text() for f in findings]))

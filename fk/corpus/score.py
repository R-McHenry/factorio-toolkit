"""Scores (C1, C2, C4).

Each corpus entry carries a score: for each consumer end of the design, what its routed layout
carries in the oracle as a share of the design's own figure in Lua mode, and the least of those.
There is no threshold: every score is one the corpus wants to be good, and the report says when a
score fell or rose against the one the entry stores (``against``, ``config.SCORE_NOISE``). The
owner, 2026-12-13: "maybe we dont need a threshold at all and they are all just scores that we
want to be good".

Two refusals stay, and only two: an end where Lua mode makes nothing (``makes-nothing``: a share of
nothing is no score), and a measurement that did not settle (``not-steady``, O4: its figures are a
factory still filling). A refused entry carries no score from that run.

Everything else is reported beside the score, never a refusal: the judge's verdict and the round
(C6), short by design (C4, a warning read at ``config.ORACLE``, a report mark), an intermittent
connection short of its rate alone (a warning, at the same mark), the judge's connection test for
the reach modes, the judge against the game (C5), and a sushi net's joining (N10: each item
arriving at each consumer, no jam; the oracle drives its drivers at ``SUSHI_TRICKLE``). A sushi
net's connections have no share; the design's ordinary ends downstream are scored as usual.

``compare`` is the one rule both the corpus run and ``score`` read.
"""
from __future__ import annotations

from dataclasses import dataclass

from .. import config
from ..report import Finding, Result

__all__ = ["Scored", "score", "compare", "against", "least", "short_by_design", "figures",
           "ends", "sushi_of", "sushi_joined", "unsteady", "REFUSALS", "score_text"]

#: the codes of the two refusals (the owner's agreed form, 2026-12-13)
REFUSALS = ("makes-nothing", "not-steady")


@dataclass(frozen=True)
class Scored(Result):
    refused: bool = False
    rows: tuple = ()                # ((port, own figure, measured or None, share or None), ...)
    least: float | None = None      # the least share of the rows; None: no share
    #: a sushi net's consumers on joining (N10): ((net, port, ((item, arrived), ...), joined), ...)
    sushi: tuple = ()
    fell: tuple = ()                # ((port, stored share, share now), ...) against the entry's
    rose: tuple = ()


def figures(own) -> dict:
    """The design's own figures as {port: items per second}, from a Lua-mode ``Measurement``
    (its rows' ``got``), a mapping, or ``((port, rate), ...)`` (an entry's ``own``)."""
    if hasattr(own, "rows"):
        return {r.port: float(r.got) for r in own.rows if r.got is not None}
    return {p: float(v) for p, v in dict(own).items()}


def ends(design) -> frozenset:
    """The ports C1 scores: those the design's top level names in a net. The ports inside its
    modules are where the design's own parts meet; the judge's accuracy (C5) is read at the ends
    too."""
    from ..oracle.oracle import top_ports
    return top_ports(design)


def sushi_of(design, table) -> frozenset:
    """The sushi nets of the ask table (N7): their connections are read on joining, no share."""
    from ..oracle.oracle import sushi_nets
    return frozenset(sushi_nets(design, table))


def sushi_joined(design, table, measurement) -> tuple:
    """A sushi net's joining (N10), REPORTED: each consumer of the net in the ask table has every
    item the oracle reads for it arrived over the last window, and the net is not among the
    measurement's ``jams``. The drivers are given the oracle's stated trickle
    (``SUSHI_TRICKLE``). -> (rows ((net, port, ((item, arrived), ...), joined), ...), findings,
    each a warning)."""
    # TEST: N10 a sushi consumer with every item arrived and no jam is joined
    # TEST: N10 an item not arrived at one consumer is a warning naming the item and the port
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
                                        f"{r.port}", step="corpus", warning=True))
            for it, a in items:
                if not a:
                    findings.append(Finding("sushi-not-joined", r.port,
                                            f"sushi net {net}: {it} did not arrive at {r.port} "
                                            f"(drivers given {SUSHI_TRICKLE:g}/s of each item)",
                                            step="corpus", warning=True))
        if net in jams:
            findings.append(Finding("sushi-jam", net, f"sushi net {net} jammed in the oracle "
                                    f"(drivers given {SUSHI_TRICKLE:g}/s of each item)",
                                    step="corpus", warning=True))
    return tuple(rows), tuple(findings)


def unsteady(measurement) -> tuple:
    """A measurement that never settled (O4: ``Measurement.steady`` False, or its finding
    ``not-steady``) is no steady state: its figures are a factory still filling, and the entry is
    refused a score on it (C2). -> findings."""
    # TEST: C2 O4 a not-steady measurement is refused though every share is 100%
    if getattr(measurement, "steady", None) is False or any(
            f.code == "not-steady" for f in getattr(measurement, "findings", ()) or ()):
        return (Finding("not-steady", "oracle", "the oracle's measurement did not settle within "
                        "its bound: its figures are no steady state and give no score (C2, O4)",
                        step="corpus"),)
    return ()


def short_by_design(design, table, own, share=None) -> tuple:
    """The asks the design does not make in Lua mode (C4): findings, each with the measurement,
    as warnings: REPORTED, never a refusal (the owner, 2026-12-13: a design with a downstream
    shortfall hits whatever rate it hits). An ask is made when Lua mode gives at least
    ``1 - share`` of it (``config.admits``; default ``config.ORACLE``, a report mark)."""
    # TEST: C4 Lua mode at 98.5% of the ask is not short by design at ORACLE 0.05
    share = config.ORACLE if share is None else share
    fig = figures(own)
    out = []
    top = ends(design)
    sushi = sushi_of(design, table)
    for row in table.rows:
        if row.net in sushi:
            continue                # a sushi net's rates are not asked (N10)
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
                               advice="reported only: the score reads the route against Lua "
                                      "mode (C1)"))
    return tuple(out)


def compare(design, table, own, measurement) -> tuple:
    """Part 12's one rule (C1, C2): for each consumer end of the design with a Lua-mode figure,
    the routed measurement's share of it. An end the oracle gave no row for, or no figure, has
    share 0 (with a warning); an end Lua mode makes nothing at has no share and refuses the entry
    (``makes-nothing``). Each intermittent connection is reported against its rate alone (a
    warning under ``config.ORACLE``, a report mark), no share. A sushi net has no share (N10).
    -> (rows ((port, own figure, measured or None, share or None), ...), findings)."""
    # TEST: C1 a share is the measured figure over the design's own, above 1 when it is above
    # TEST: C2 a consumer end the oracle gave no row for is share 0
    fig = figures(own)
    top = ends(design)
    sushi = sushi_of(design, table)
    rows, findings = [], []
    rows_of = tuple(getattr(measurement, "rows", ()) or ())
    seen = set()
    for r in rows_of:
        if r.net in sushi:
            continue
        if r.intermittent:
            if r.role == "consumer" and not (r.alone is not None
                                             and config.admits(r.asked, r.alone)):
                findings.append(Finding("rate-not-carried", r.port,
                                        f"an intermittent connection carries {r.alone} of its "
                                        f"rate {r.asked:g}/s alone (reported only)",
                                        step="corpus", warning=True))
            continue
        ref = fig.get(r.port)
        if r.role != "consumer" or ref is None or r.port not in top or r.port in seen:
            continue
        seen.add(r.port)
        got = None if r.got is None else float(r.got)
        if ref <= 0:
            if r.asked:
                # TEST: C2 an end Lua mode makes nothing at refuses ("not zero")
                rows.append((r.port, ref, got, None))
                findings.append(Finding("makes-nothing", r.port,
                                        f"the design makes nothing there in Lua mode (asked "
                                        f"{r.asked:g}/s): a share of nothing is no score (the "
                                        "owner, 2026-12-13: an entry must not be zero)",
                                        step="corpus"))
            continue
        rows.append((r.port, ref, got, (got or 0.0) / ref))
        if got is None:
            findings.append(Finding("unmeasured-end", r.port, f"the oracle measured nothing "
                                    f"there; its own figure is {ref:g}/s (share 0)",
                                    step="corpus", warning=True))
    for row in getattr(table, "rows", ()) or ():   # no row from the oracle: share 0
        ref = fig.get(row.port)
        if row.net in sushi or row.port in seen or row.intermittent:
            continue
        if row.role != "consumer" or ref is None or row.port not in top:
            continue
        seen.add(row.port)
        if ref <= 0:
            continue
        rows.append((row.port, ref, None, 0.0))
        findings.append(Finding("unmeasured-end", row.port, f"the oracle gave no row for it; "
                                f"its own figure is {ref:g}/s (share 0)", step="corpus",
                                warning=True))
    return tuple(rows), tuple(findings)


def least(rows) -> float | None:
    """The least share of ``compare``'s rows, or of ``((port, share), ...)``; None: none."""
    got = [r[-1] for r in rows if r[-1] is not None]
    return min(got) if got else None


def against(stored, rows, noise=None) -> tuple:
    """Each end's share now against the entry's stored one (``Entry.scores``): -> (fell, rose),
    each ((port, stored, now), ...), an end counted only where it moved by more than ``noise``
    (default ``config.SCORE_NOISE``) of the share. An end stored and not scored now fell to 0."""
    # TEST: C1 a share 1.0 stored and 0.97 now fell; 0.99 now is noise; 1.03 rose
    noise = config.SCORE_NOISE if noise is None else noise
    now = {r[0]: r[-1] for r in rows if r[-1] is not None}
    fell, rose = [], []
    for port, was in stored:
        s = now.get(port, 0.0)
        if s < was - noise:
            fell.append((port, was, s))
        elif s > was + noise:
            rose.append((port, was, s))
    return tuple(fell), tuple(rose)


def score(entry, design, layout, table, *, own=None, measurement=None, judged=None,
          factorio=None) -> Scored:
    """Score a routed layout (C1).

    ``own``: the design's Lua-mode figures (default: the entry's, else ``lua_mode``).
    ``measurement`` and ``judged``: the oracle's and the judge's results for ``layout`` where the
    caller has them already (default: measure and judge here). The entry's stored ``scores``
    (where it has them) give ``fell`` and ``rose``.
    """
    # TEST: C2 each of the two refusals alone refuses; nothing else does
    from .. import api
    from ..oracle.oracle import adopt
    layout = adopt(design, layout)
    if getattr(entry, "research", ""):
        api.force(research=entry.research)        # F2: the force the entry is measured for
    if own is None:
        own = getattr(entry, "own", ()) or api.lua_mode(design, table, factorio=factorio)
    fig = figures(own)
    if measurement is None:
        measurement = api.measure(design, layout, table, factorio=factorio)
    if judged is None:
        judged = api.judge(design, layout, table)
    findings = list(short_by_design(design, table, fig))
    findings.extend(unsteady(measurement))
    rows, cfind = compare(design, table, fig, measurement)
    findings.extend(cfind)
    srows, sfind = sushi_joined(design, table, measurement)
    findings.extend(sfind)
    for n in judged.nets:           # the reach modes: the judge's connection test, reported
        if not n.connected:
            findings.append(Finding("not-connected", n.net, n.reason or "a driver does not "
                                    "reach every consumer as the reach mode asks",
                                    step="corpus", warning=True))
    refused = any(f.code in REFUSALS for f in findings)
    lo = None if refused else least(rows)
    fell, rose = ((), ()) if refused else against(getattr(entry, "scores", ()) or (), rows)
    return Scored(refused=refused, rows=tuple(rows), least=lo, sushi=srows, fell=fell,
                  rose=rose, findings=tuple(findings),
                  lines=tuple([f"{entry.name}: {score_text(refused, lo, fell, rose, findings)}"]
                              + [f.text() for f in findings]))


def score_text(refused, lo, fell=(), rose=(), findings=()) -> str:
    """The words of a score in the report: refused (and why), or the least share and what fell
    and rose against the stored scores."""
    if refused:
        why = sorted({f.code for f in findings if f.code in REFUSALS})
        return "refused (" + ", ".join(why) + "): no score"
    out = "score " + ("-" if lo is None else f"{lo:.1%}") + " (least share)"
    if fell:
        out += ", FELL " + ", ".join(f"{p} {a:.1%} -> {b:.1%}" for p, a, b in fell)
    if rose:
        out += ", rose " + ", ".join(f"{p} {a:.1%} -> {b:.1%}" for p, a, b in rose)
    return out

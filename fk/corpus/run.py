"""The corpus run: two results for each design (C1, C5, C6).

1. Whether it routes complete, as the judge grades it, and at which round (C6).
2. For each consumer, what the routed layout carries in the oracle as a share of the design's
   own figure in Lua mode: the route's result with the design's capacity taken out.

The judge is accurate when its figure is within the judge tolerance of the oracle's, above or
below; a larger gap is a fault in the judge or the lane physics, not in the design (C5).

A sushi net (N7) is not among the consumers given a share or compared with the judge: it is
admitted on joining (``fk.corpus.admit.sushi_joined``; PROVISIONAL, C1/C2/N10), and its result is
``DesignResult.sushi``.

Code that needs a game (the oracle's measure and Lua mode) takes ``factorio``, the game's
executable (``fk.oracle`` finds it when None). Nothing here talks to a game itself.
"""
from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass

from .. import config
from ..report import Finding, Misuse, Result
from . import entry as _entry
from .admit import ends, figures, short_by_design, sushi_joined, sushi_of, tolerance_only, unsteady
from .rounds import ROUNDS

__all__ = ["DesignResult", "CorpusResult", "run", "route_rounds", "judge_accuracy"]


@dataclass(frozen=True)
class DesignResult:
    name: str
    complete: bool
    round: int | None               # the first round that met its asks (C6)
    shares: tuple = ()              # ((consumer port, carried / own figure), ...) (C1)
    judge_gaps: tuple = ()          # ((port, judge figure, oracle figure, within), ...) (C5)
    #: a sushi net's consumers on joining (provisional, N10):
    #: ((net, port, ((item, arrived), ...), joined), ...)
    sushi: tuple = ()
    steady: bool | None = None      # the oracle's measurement settled (O4); None: not measured
    #: REPORT ONLY: the oracle-tolerance comparisons of part 12 hold at ``config.ORACLE_MARK``
    #: (90%) and not at ``config.ORACLE`` (95%), so the owner can choose between the two
    mark: bool = False
    #: part 12 met on this run (C2): a settled measurement, every consumer end within the oracle
    #: tolerance of Lua mode, every intermittent connection carrying its rate, the reach modes
    #: connected; neither the judge's verdict nor short by design is a condition (the owner,
    #: 2026-12-13); None: not measured
    admitted: bool | None = None


@dataclass(frozen=True)
class CorpusResult(Result):
    designs: tuple = ()
    game_version: str = ""          # C3


def route_rounds(design, table, standing):
    """Route a design round by round (``fk.corpus.rounds.ROUNDS``) until the judge says
    complete. Returns (round or None, Routed, Judged); the Routed and the Judged are the last
    round's when none was complete. Rounds are numbered from 1."""
    # TEST: C6 the round recorded is the first that met the asks
    from .. import api
    routed = judged = None
    for n, options in enumerate(ROUNDS, 1):
        routed = api.route(design, standing, table, options=options)
        judged = api.judge(design, routed.layout, table, routed=routed, options=options)
        if judged.verdict.complete:
            return n, routed, judged
    return None, routed, judged


def judge_accuracy(judged, measurement, design=None, table=None) -> tuple:
    """Each connection's judge figure against the oracle's (C5, ``fk.config.JUDGE``):
    ((port, judge figure, oracle figure, within), ...). Given the design, only its ends are
    compared: the oracle drives those at their asks, while a connection inside the design is
    graded at full speed (A2), so the judge's figure there is a capacity the game never
    meters."""
    # TEST: C5 an interior row is not compared when the design is given
    oracle = {r.port: r for r in measurement.rows}
    top = ends(design) if design is not None else None
    sushi = sushi_of(design, table) if design is not None and table is not None else frozenset()
    out = []
    for r in judged.rows:
        if getattr(r, "net", None) in sushi:
            continue                # joining only, no figure (N10, provisional)
        m = oracle.get(r.port)
        if m is None or r.got is None or m.got is None:
            continue
        if top is not None and r.port not in top:
            continue
        out.append((r.port, float(r.got), float(m.got),
                    config.within(float(r.got), float(m.got), config.JUDGE)))
    return tuple(out)


def _shares(design, table, measurement, fig) -> tuple:
    """For each consumer end of the design: what it carried as a share of its own figure (C1)."""
    sushi = sushi_of(design, table)
    asked = {r.port: r for r in table.rows if r.net not in sushi}
    top = ends(design)
    out = []
    for r in measurement.rows:
        if r.net in sushi:
            continue                # admitted on joining, no share (N10, provisional)
        a = asked.get(r.port)
        if a is None or a.role != "consumer" or a.intermittent or r.port not in top:
            continue
        ref = fig.get(r.port)
        if ref is None:
            continue
        out.append((r.port, 1.0 if ref <= 0 else float(r.got or 0.0) / ref))
    return tuple(out)


def _one(e, oracle, factorio, research=None):
    """One entry: (DesignResult, findings, game version). The entry's force (its ``research``
    line, or ``research`` for every entry) is stated before anything reads a hand (F2)."""
    from .. import api
    research = research or e.research
    api.force(research=research)
    from ..build.context import run_script
    from ..layout import text as ltext
    from ..oracle.oracle import adopt
    findings = []
    design = api.elaborate(e.source)
    table = api.asks(design)
    layout = judged = None
    rnd = None
    if e.script:
        with tempfile.TemporaryDirectory() as out:
            built = run_script(e.script, out, echo=lambda _l: None, research=research)
            layout = adopt(design, ltext.load(built.written[-1])) if built.written else None
        complete = bool(built.verdict and built.verdict.complete)
        rnd = e.round if complete else None
        findings.extend(built.findings)
        if layout is not None:
            judged = api.judge(design, layout, table)
    else:
        standing = api.standing_layout(design, None)
        rnd, routed, judged = route_rounds(design, table, standing)
        complete = rnd is not None
        layout = routed.layout if routed is not None else None
        findings.extend(judged.findings if judged is not None else ())
    if not complete:
        findings.append(Finding("not-complete", e.name, "the design does not route complete in "
                                f"any of the {len(ROUNDS)} rounds" if not e.script else
                                "the build does not end complete", step="corpus"))
    shares, gaps, version, sushi, steady, mark, admitted = (), (), "", (), None, False, None
    if oracle and layout is not None:
        own = e.own or api.lua_mode(design, table, factorio=factorio)
        fig = figures(own)
        findings.extend(short_by_design(design, table, fig))
        m = api.measure(design, layout, table, factorio=factorio)
        version = m.game_version
        shares = _shares(design, table, m, fig)
        sushi, sfind = sushi_joined(design, table, m)      # provisional (C1/C2/N10)
        findings.extend(sfind)
        still = unsteady(m)                                 # O4: no steady state to read
        findings.extend(still)
        steady = not still
        # TEST: C2 an entry at 94.4% is marked as passing at the report mark only
        mark = bool(steady and not tolerance_only(design, table, fig, m, config.ORACLE)
                    and tolerance_only(design, table, fig, m, config.ORACLE_MARK))
        # TEST: C2 an entry not complete at any round is admitted on its last round's layout
        # when it matches Lua mode
        admitted = bool(steady and tolerance_only(design, table, fig, m, config.ORACLE)
                        and all(ok for *_x, ok in sushi)
                        and (judged is None or all(n.connected for n in judged.nets)))
        if judged is not None and not still:
            gaps = judge_accuracy(judged, m, design, table)
            for port, jf, of, ok in gaps:
                if not ok:
                    findings.append(Finding(
                        "judge-fault", port, f"the judge says {jf:g}/s, the oracle {of:g}/s "
                        f"(tolerance {config.JUDGE:.0%}): a fault in the judge or the lane "
                        "physics, not in the design", step="corpus"))   # C5
    return (DesignResult(e.name, complete, rnd, shares, gaps, sushi, steady, mark, admitted),
            findings, version)


def run(names=None, *, oracle: bool = True, root=None, factorio=None,
        research=None) -> CorpusResult:
    """Run the corpus, or the named entries. ``oracle=False`` gives the first result only."""
    # TEST: C1 both results are given for every design
    # TEST: C3 a result names the game version it was measured on
    # TEST: C5 a gap above the judge tolerance is reported as a fault of the judge
    from .. import GAME_VERSION
    every = _entry.entries(root)
    if names:
        have = {e.name: e for e in every}
        missing = [n for n in names if n not in have]
        if missing:
            raise Misuse(f"corpus: no entry {', '.join(missing)}; there are "
                         f"{', '.join(sorted(have)) or 'none'}")
        every = tuple(have[n] for n in names)
    designs, findings, lines, version = [], [], [], ""
    for e in every:
        d, fs, v = _one(e, oracle, factorio, research)
        designs.append(d)
        findings.extend(fs)
        version = version or v
        share = (f", least share {min(s for _p, s in d.shares):.0%}" if d.shares else "")
        if d.steady is False:
            share += ", NOT STEADY (no admission on it)"
        if d.sushi:
            share += (", sushi joined" if all(j for *_x, j in d.sushi) else ", sushi not joined")
        if d.admitted is not None:
            share += ", meets part 12" if d.admitted else ", does not meet part 12"
        if d.mark:
            share += (f", within {1 - config.ORACLE_MARK:.0%} but not {1 - config.ORACLE:.0%} "
                      "(report mark only)")
        lines.append(f"{e.name}: " + (f"complete at round {d.round}" if d.complete
                                      else f"not complete (measured on round {len(ROUNDS)}'s "
                                      "layout)" if d.steady is not None and not e.script
                                      else "not complete") + share)
        lines.extend(f"  {f.text()}" for f in fs)
    version = version or GAME_VERSION
    lines.append(f"{len(designs)} designs, "
                 f"{sum(1 for d in designs if d.complete)} complete (game {version})")
    return CorpusResult(designs=tuple(designs), game_version=version, findings=tuple(findings),
                        lines=tuple(lines))

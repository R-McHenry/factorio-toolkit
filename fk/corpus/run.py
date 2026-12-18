"""The corpus run: two results for each design (C1, C5, C6).

1. Whether it routes complete, as the judge grades it, and at which round (C6).
2. Its score: for each consumer end, what the routed layout carries in the oracle as a share of
   the design's own figure in Lua mode (the route's result with the design's capacity taken
   out), and the least of them. No threshold: the report says when a score fell or rose against
   the entry's stored one by more than ``config.SCORE_NOISE`` (``fk.corpus.score``). Refused,
   with no score: an end where Lua mode makes nothing, or a measurement that did not settle.

The judge is accurate when its figure is within the judge tolerance of the oracle's, above or
below; a larger gap is a fault in the judge or the lane physics, not in the design (C5).

A sushi net (N7) is not among the consumers given a share or compared with the judge: its
joining is reported (``fk.corpus.score.sushi_joined``, N10) as ``DesignResult.sushi``.

What the oracle generated for the measurement (stand-in ground, supplies, free ingredients,
research: ``Measurement.generated``) is ``DesignResult.generated`` and printed under the entry.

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
from .score import (REFUSALS, against, compare, ends, figures, least, score_text,
                    short_by_design, sushi_joined, sushi_of, unsteady)
from .rounds import ROUNDS

__all__ = ["DesignResult", "CorpusResult", "run", "route_rounds", "judge_accuracy"]


@dataclass(frozen=True)
class DesignResult:
    name: str
    complete: bool
    round: int | None               # the first round that met its asks (C6)
    shares: tuple = ()              # ((consumer port, carried / own figure), ...): the score (C1)
    judge_gaps: tuple = ()          # ((port, judge figure, oracle figure, within), ...) (C5)
    #: a sushi net's consumers on joining (provisional, N10):
    #: ((net, port, ((item, arrived), ...), joined), ...)
    sushi: tuple = ()
    steady: bool | None = None      # the oracle's measurement settled (O4); None: not measured
    #: refused a score on this run (C2): an end where Lua mode makes nothing, or a measurement
    #: that did not settle; None: not measured
    refused: bool | None = None
    fell: tuple = ()                # ((port, stored share, share now), ...) beyond SCORE_NOISE
    rose: tuple = ()
    generated: tuple = ()           # the measurement's ``generated`` lines (O2)

    @property
    def least(self) -> float | None:
        """The least share (the score); None: none."""
        return least(self.shares)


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
    """For each consumer end of the design: what it carried as a share of its own figure (C1),
    by ``compare``, the one rule; an end with no share (Lua mode makes nothing) is left out."""
    rows, _f = compare(design, table, fig, measurement)
    return tuple((p, s) for p, _o, _g, s in rows if s is not None)


def _one(e, oracle, factorio, research=None):
    """One entry: (DesignResult, findings, game version). The entry's force (its ``research``
    line, or ``research`` for every entry) is stated before anything reads a hand (F2)."""
    from .. import api
    research = research or e.research
    api.force(research=research)
    from ..compile.context import run_script
    from ..layout import text as ltext
    from ..oracle.oracle import adopt
    findings = []
    design = api.elaborate(e.source)
    table = api.asks(design)
    layout = judged = None
    rnd = None
    if e.script:
        with tempfile.TemporaryDirectory() as out:
            compiled = run_script(e.script, out, echo=lambda _l: None, research=research)
            layout = adopt(design, ltext.load(compiled.written[-1])) if compiled.written else None
        complete = bool(compiled.verdict and compiled.verdict.complete)
        rnd = e.round if complete else None
        findings.extend(compiled.findings)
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
                                "the compile does not end complete", step="corpus"))
    shares, gaps, version, sushi, steady, refused = (), (), "", (), None, None
    fell, rose, generated = (), (), ()
    if oracle and layout is not None:
        own = e.own or api.lua_mode(design, table, factorio=factorio)
        fig = figures(own)
        findings.extend(short_by_design(design, table, fig))
        m = api.measure(design, layout, table, factorio=factorio)
        version = m.game_version
        generated = tuple(getattr(m, "generated_lines", ()) or ())
        rows, cfind = compare(design, table, fig, m)        # the one rule (C1, C2)
        findings.extend(cfind)
        sushi, sfind = sushi_joined(design, table, m)      # reported (N10)
        findings.extend(sfind)
        still = unsteady(m)                                 # O4: no steady state to read
        findings.extend(still)
        steady = not still
        if judged is not None:
            for n in judged.nets:
                if not n.connected:
                    findings.append(Finding("not-connected", n.net, n.reason or "a driver does "
                                            "not reach every consumer as the reach mode asks",
                                            step="corpus", warning=True))
        # TEST: C2 an entry not complete at any round is scored on its last round's layout
        refused = any(f.code in REFUSALS for f in findings)
        if not refused:
            shares = tuple((p, s) for p, _o, _g, s in rows if s is not None)
            fell, rose = against(getattr(e, "scores", ()) or (), rows)
        if judged is not None and not still:
            gaps = judge_accuracy(judged, m, design, table)
            for port, jf, of, ok in gaps:
                if not ok:
                    findings.append(Finding(
                        "judge-fault", port, f"the judge says {jf:g}/s, the oracle {of:g}/s "
                        f"(tolerance {config.JUDGE:.0%}): a fault in the judge or the lane "
                        "physics, not in the design", step="corpus"))   # C5
    return (DesignResult(e.name, complete, rnd, shares, gaps, sushi, steady, refused, fell, rose,
                         generated), findings, version)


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
        share = ""
        if d.refused is not None:
            share = ", " + score_text(d.refused, d.least, d.fell, d.rose, fs)
            stored = getattr(e, "least", None)
            if not d.refused and not d.fell and not d.rose:
                share += (" (no stored score)" if stored is None else
                          f" (as stored, {stored:.1%})")
        elif d.shares:
            share = f", least share {d.least:.0%}"
        if d.sushi:
            share += (", sushi joined" if all(j for *_x, j in d.sushi) else ", sushi not joined")
        lines.append(f"{e.name}: " + (f"complete at round {d.round}" if d.complete
                                      else f"not complete (measured on round {len(ROUNDS)}'s "
                                      "layout)" if d.steady is not None and not e.script
                                      else "not complete") + share)
        lines.extend(f"  {f.text()}" for f in fs)
        lines.extend(f"  {g}" for g in d.generated)
    version = version or GAME_VERSION
    lines.append(f"{len(designs)} designs, "
                 f"{sum(1 for d in designs if d.complete)} complete (game {version})")
    return CorpusResult(designs=tuple(designs), game_version=version, findings=tuple(findings),
                        lines=tuple(lines))

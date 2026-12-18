"""A module compiled and tested alone (the prototype's ``alone``, ``fk lab`` and ``standin``).

Given a source file and a module kind with its parameters, compile that module by itself in its
own frame (B9: its edge ports are the ends of its nets, its asks its own), judge it, and, when
asked, measure it in a private game (the oracle, O1). Uses only ``fk.api`` (B18).

The stand-ins are the oracle's own: a loose edge port of the module (nothing built outside it)
gets a chest and a loader that supply it or drain it (O2). A rate the script asks for a port is
written onto the port (``alter(..., rate=, rate_written=True)``) before the asks are taken,
exactly as a ``rate=`` written in the source would be (A5). On a consumer it is the row's figure:
the judge grades against it and the oracle caps the sink at it. On a driver it is what the port
supplies, and the row's figure is the lesser of that and what the net's consumers draw (A4: a
driver is owed no more than is taken): the judge grades against that figure and the oracle
meters the supply at it. So ``ore_in`` written 2.0 into a furnace that draws 1.062 ore/s for
1.19 plates/s is asked 1.062 (measured, pass 58).

    from scripts.alone import alone
    a = alone("corpus/chain-redchain/design.fk", "FurnCell",
              {"plate": "iron-plate", "ore": "iron-ore"}, rates={"ore_in": 2.0})
    print(a.judged.verdict, a.lines)
    a = alone(..., game="routed")      # also measured in a private game: a.measured
"""
from __future__ import annotations

import dataclasses
import os
import sys

if __package__ in (None, ""):                       # run as a file: the repo root on the path
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fk.api import (Options, Misuse, alter, asks, elaborate, judge, lua_mode, measure, route,
                    say, standing_layout)


@dataclasses.dataclass(frozen=True)
class Alone:
    """What ``alone`` returns: the module's design, its ask table, the route, the judge's
    verdict, and the measured figures per port when it was measured."""
    design: object
    table: object
    routed: object
    judged: object
    #: {port: (asked, got)} at the module's own edge ports, from the game; None if not measured
    measured: dict | None = None
    #: the oracle's whole Measurement (its lines name the force and what it generated, O8)
    measurement: object = None
    lines: tuple = ()

    @property
    def layout(self):
        return self.routed.layout


def edge_ports(design) -> tuple:
    """The module's own edge ports (``.name``): its ends when it stands alone (B9)."""
    return tuple(sorted(p for p, q in design.ports.items()
                        if p.startswith(".") and q.kind in ("edge", "cell")))


def with_rates(design, rates) -> object:
    """``design`` with each ``{port: items/s}`` written on its port, as ``rate=`` in the source
    would be. A port is named as ``ore_in`` or ``.ore_in``."""
    for name, rate in (rates or {}).items():
        path = name if name in design.ports else "." + name.lstrip(".")
        if path not in design.ports:
            raise Misuse(f"alone: the module has no port {name!r}",
                         advice="its ports: " + ", ".join(edge_ports(design)))
        design = alter(design, path, rate=float(rate), rate_written=True)
    return design


def alone(source, kind, params=None, *, rates=None, options: Options = Options(),
          committed=None, game=None, research=None, ticks=3600, factorio=None,
          catalog=None) -> Alone:
    """Compile module ``kind`` of ``source`` alone with ``params``; judge it; measure it when
    ``game`` is ``"routed"`` (the oracle's standard test of the routed layout, ``measure``) or
    ``"lua"`` (the design's own figure, ``lua_mode``, O6/O7). ``rates``: {port: items/s} at the
    module's edge ports (the stand-ins' rates). ``committed``: a layout routed before (S2)."""
    # TEST: B9 alone on a corpus cell is the same route as route_module(source, kind, params)
    # TEST: O2 A4 a rate given for a consumer port is that row's figure; one given for a driver
    #       above what its consumers draw is cut to the draw, and the oracle meters it there
    d = elaborate(source, params, module=kind)        # route_module's own three steps (pass 44)
    d = with_rates(d, rates)
    t = asks(d)
    r = route(d, standing_layout(d, committed), t, options=options, catalog=catalog)
    j = judge(d, r.layout, t, routed=r, options=options, catalog=catalog)
    lines = [f"{kind} alone: {len(r.layout.entities)} entities, "
             f"{'complete' if j.verdict.complete else 'not complete'} "
             f"(unrouted {j.verdict.unrouted}, leaking {j.verdict.leaking}, "
             f"design-bound {j.verdict.design_bound})"]
    for n in j.nets:
        lines.append(f"  net {n.net}: asked {n.asked:.3f}/s, can carry {n.got:.3f}/s"
                     f"{'' if n.met else '  SHORT'}{'' if n.routed else '  UNROUTED'}"
                     f"{'  ' + n.reason if n.reason else ''}")
    measured = m = None
    if game is not None:
        if game == "routed":
            m = measure(d, r.layout, t, ticks=ticks, factorio=factorio, research=research)
        elif game == "lua":
            m = lua_mode(d, t, ticks=ticks, factorio=factorio, research=research,
                         layout=r.layout)
        else:
            raise Misuse(f"alone: game={game!r}", advice='game is None, "routed" or "lua"')
        ends = set(edge_ports(d))
        measured = {}
        for row in m.rows:
            if row.port in ends:
                got = row.alone if row.intermittent else row.together
                measured[row.port] = (row.asked, got)
        lines.append(f"  measured ({game}, {m.ticks} ticks, steady {m.steady}):")
        for p, (a, g) in sorted(measured.items()):
            lines.append(f"    {p}: asked {a:.3f}/s, got {'-' if g is None else f'{g:.3f}'}/s")
    for ln in lines:
        say(ln)
    return Alone(d, t, r, j, measured, m, tuple(lines))


# -- the example: a corpus cell alone ---------------------------------------------------------

def _example(live=False):
    from fk.api import force
    from scripts._common import EXPRESS, corpus
    force("all")                                    # the entry's force (chain-redchain: all)
    src = corpus("chain-redchain")
    a = alone(src, "FurnCell", {"plate": "iron-plate", "ore": "iron-ore"},
              rates={"ore_in": 2.0, "pl_out": 1.19}, options=EXPRESS,
              game="routed" if live else None)
    for ln in a.lines:
        print(ln)
    b = alone(src, "SciCell", options=EXPRESS)
    for ln in b.lines:
        print(ln)
    return a, b


if __name__ == "__main__":
    _example(live="--live" in sys.argv)

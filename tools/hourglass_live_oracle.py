"""hourglass_live_oracle: tools/hourglass_live.py's bench (DESIGN-M2M.md, release 3: "the lab"),
measured in the oracle (``fkcore.oracle``, SPEC O1-O5).

    python tools/hourglass_live_oracle.py [--only NAME[,NAME]] [--routers m2m,today,balancer] [--big]
                                  [--warm 120] [--secs 180] [--out FILE]

Each case's layout (``tools/hourglass.py``) is placed in its own oracle, a private bare world
(``tools/hourglass_oracle.py`` runs the same with more set-ups). As before:

- a producer gets its rate's worth of plates into its chest (the oracle meters it in at its
  ``rate=``, a steel chest standing in for the requester chest); what its inserter can't put on
  the belt stays in its chest;
- a consumer gives up at most its rate (the oracle's sink capped at its ``rate=``: a few
  chunks' worth of room in its chest, past that its inserter stops).

After ``--warm`` seconds the plates each consumer received over ``--secs`` seconds are its rate,
counted tick-exact by the oracle. The table: per layout the demand, the model's max-flow, the
total the consumers took, the lowest and the highest consumer against its rate, the spread (the
population standard deviation over the mean, the coefficient of variation), the plates the
producers could not put on (their rate less what left their chests, over the window), and the
time. Balanced is every consumer at its rate.

tools/hourglass_live.py has its own Lua meter and sleeps between steps; this one sends no Lua
and never sleeps (no ``--step``: the oracle services its ends every 120 ticks). The old tool is
retired when the router branch merges.
"""
from __future__ import annotations

import argparse
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

import hourglass                                                 # noqa: E402
from hourglass_oracle import run_case                            # noqa: E402

from fkcore.catalog import Catalog                               # noqa: E402


def stats(m, got):
    rows = [r for r in got if r.connected is not None and r.asked]
    ratios = [r.got / r.asked for r in rows]
    mean = sum(ratios) / len(ratios) if ratios else 0.0
    sd = math.sqrt(sum((x - mean) ** 2 for x in ratios) / len(ratios)) if ratios else 0.0
    drivers = [r for r in got if r.connected is None and r.asked]
    unput = sum(max(0.0, r.asked - r.got) for r in drivers) * got.ticks / 60.0
    return {"demand": m["demand"], "maxflow": m["maxflow"], "total": sum(r.got for r in rows),
            "low": min(ratios) if ratios else 0.0, "high": max(ratios) if ratios else 0.0,
            "cv": sd / mean if mean else 0.0, "waiting": round(unput),
            "consumers": [(r.connection, r.got, r.asked) for r in rows]}


def table(stats_):
    head = ("case", "router", "demand", "maxflow", "took", "took%", "low", "high", "spread",
            "unput")
    rows = [head]
    for (name, router), s in stats_.items():
        rows.append((name, router, f"{s['demand']:.1f}", f"{s['maxflow']:.1f}",
                     f"{s['total']:.1f}", f"{100 * s['total'] / s['demand']:.0f}%",
                     f"{s['low']:.2f}", f"{s['high']:.2f}", f"{s['cv']:.3f}",
                     str(s["waiting"])))
    w = [max(len(r[i]) for r in rows) for i in range(len(head))]
    lines = ["  ".join(c.ljust(w[i]) if i < 2 else c.rjust(w[i]) for i, c in enumerate(r))
             for r in rows]
    lines.insert(1, "  ".join("-" * x for x in w))
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--only")
    ap.add_argument("--routers", default="m2m,today,balancer")
    ap.add_argument("--big", action="store_true")
    ap.add_argument("--warm", type=int, default=120)
    ap.add_argument("--secs", type=int, default=180)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    cat = Catalog.load()
    cases = a.only.split(",") if a.only else list(hourglass.CASES) + (
        list(hourglass.BIG) if a.big else [])
    out = {}
    for name in cases:
        for router in a.routers.split(","):
            m = hourglass.measure(name, cat, router=router)
            if m["failed"]:
                print(f"{name} {router}: not laid ({m['line'][:80]})")
                continue
            t0 = time.time()
            got = run_case(m, ("meter",), a.warm, a.secs)
            out[(name, router)] = stats(m, got["meter"])
            print(f"{name:7} {router:8}: {time.time() - t0:.0f} s, boot {got['_boot']:.1f} s, "
                  f"Factorio {got['_version']}", flush=True)
    text = table(out)
    print(text)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n\n")
            for (name, router), s in out.items():
                fh.write(f"{name} {router}: " + ", ".join(
                    f"{src.split('/')[0]} {g:.2f}/{rt:g}" for src, g, rt in s["consumers"]) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

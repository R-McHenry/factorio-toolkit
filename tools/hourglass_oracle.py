"""hourglass_oracle: the hourglass bench (``tools/hourglass.py``) measured in the oracle
(``fkcore.oracle``, SPEC.md O1-O5): ``tools/hourglass_live.py``'s run with no Lua of its own and no
wall-clock sleeps.

    python tools/hourglass_oracle.py [--only NAME[,NAME]] [--routers m2m,today,balancer] [--big]
                                     [--warm 120] [--secs 180] [--modes free,meter,all]

Each case's layout is placed in its own oracle (a private bare world), its requester chests (the
producers) and provider chests (the consumers) stood in by steel chests, and measured over
``--secs`` game seconds after ``--warm``, in up to three set-ups:

- ``free``: what ``feed`` does: free supply at every producer, every consumer capped at its ask
  (the case's share of the total);
- ``meter``: each producer metered in at its rate (hourglass_live's set-up), consumers capped;
- ``all``: producers metered, every consumer taking everything that reaches it (``cap=inf``,
  a diagnostic): an upstream consumer then takes more than its ask and starves the ones behind.

Per case and set-up one line: demand, what the consumers got in all, the lowest and highest
consumer against its ask, how many consumers are within 1% (A7) and within 5% (C2) of their ask,
and how many got nothing. ``--out FILE`` also writes every consumer's row.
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

from fkcore import oracle, tolerances                            # noqa: E402
from fkcore.catalog import Catalog                               # noqa: E402

MODES = ("free", "meter", "all")


def run_case(m, modes, warm, secs):
    """{mode: Measurement} of one laid case, in a fresh oracle."""
    out = {}
    with oracle.Oracle(name=f"hg-{m['case']}-{m['router']}") as o:
        p = o.place(m["layout"], flat=m["flat"])
        if p.dark:
            raise oracle.OracleError(f"{m['case']}: {p.dark} entities without power")
        o.feed(p)
        for mode in modes:
            for name, e in p.connections.items():
                if not e.open:
                    continue
                if "driver" in e.roles:
                    o.supply(p, name, rate=None if mode == "free" else e.rate)
                else:
                    o.sink(p, name, cap=math.inf if mode == "all" else e.rate,
                           intermittent=mode != "all" and e.rate is None)
            out[mode] = o.measure(p, secs * 60, warm=warm * 60)
        out["_boot"] = o.boot_seconds
        out["_version"] = o.version
    return out


def line(case, router, mode, m, rows):
    cons = [r for r in rows if r.connected is not None and r.asked]
    got = sum(r.got for r in cons)
    ratios = [r.got / r.asked for r in cons]
    within1 = sum(1 for x in ratios if x >= tolerances.ASK)              # A7
    within5 = sum(1 for x in ratios if x >= 1 - tolerances.ORACLE)       # C2
    none = sum(1 for r in cons if not r.connected)
    return (f"{case:7} {router:8} {mode:5} demand {m['demand']:5.1f}  got {got:6.2f} "
            f"({100 * got / m['demand']:4.0f}%)  low {min(ratios):.2f} high {max(ratios):.2f}  "
            f"at ask {within1}/{len(cons)} (1%) {within5}/{len(cons)} (5%)  nothing {none}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--only")
    ap.add_argument("--routers", default="m2m")
    ap.add_argument("--big", action="store_true")
    ap.add_argument("--warm", type=int, default=120)
    ap.add_argument("--secs", type=int, default=180)
    ap.add_argument("--modes", default=",".join(MODES))
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    cat = Catalog.load()
    cases = a.only.split(",") if a.only else list(hourglass.CASES) + (
        list(hourglass.BIG) if a.big else [])
    modes = a.modes.split(",")
    lines, detail = [], []
    for name in cases:
        for router in a.routers.split(","):
            m = hourglass.measure(name, cat, router=router)
            if m["failed"]:
                lines.append(f"{name:7} {router:8} not laid ({m['line'][:80]})")
                print(lines[-1], flush=True)
                continue
            t0 = time.time()
            got = run_case(m, modes, a.warm, a.secs)
            for mode in modes:
                lines.append(line(name, router, mode, m, got[mode]))
                print(lines[-1], flush=True)
                detail.append(f"{name} {router} {mode}: " + ", ".join(
                    f"{r.connection.split('/')[0]} {r.got:.3f}/{r.asked:g}" for r in got[mode]
                    if r.connected is not None))
            print(f"  ({time.time() - t0:.0f} s, boot {got['_boot']:.1f} s, "
                  f"Factorio {got['_version']})", flush=True)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n\n" + "\n".join(detail) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

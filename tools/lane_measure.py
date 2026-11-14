"""lane_measure: what ``pairs.route_lanes`` lays on the pair jobs the pairs modules route (PLAN-4.0
N3's table; N1's one-off comparison with the 48-part enumeration is in docs/notes-40-lanes.md).

    python tools/lane_measure.py [--modules M ...]

Runs the pairs test modules (test_lanes_pairs, test_lane_goal, test_port_pairs by default) with
``pairs.route_lanes`` wrapped: every pair job it lays is recorded once (routed, carriers, cost by
``pairs._cost``: belts, undergrounds, splitters, as the search prices them; seconds; the order,
the meet point and the shared tiles from the report text). A Markdown table on stdout; nothing is
wired into the build. Stdlib only.
"""
from __future__ import annotations

import argparse
import io
import os
import re
import sys
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TREE = os.path.dirname(HERE)
sys.path.insert(0, TREE)

from fkcore import pairs  # noqa: E402

ROWS = []


def wrapped(real):
    def route_lanes(cat, job, ents, frames, js, box, limit, terrain=(), avoid=(), spans=None,
                    allow=frozenset()):
        t0 = time.time()
        got, text = real(cat, job, ents, frames, js, box, limit, terrain, avoid, spans, allow)
        took = round(time.time() - t0, 3)
        kind = "wide" if job.wide else "pin" if job.pin else "pair"
        laid = got or []
        first = re.search(r", (\S+) first", text or "")
        meet = re.search(r"meeting at (\S+ [NESW])", text or "")
        shared = re.search(r"(\d+) belt tiles shared", text or "")
        ROWS.append({"net": job.net, "kind": kind, "ok": got is not None, "n": len(laid),
                     "cost": pairs._cost(cat, laid)[0] if got is not None else None, "s": took,
                     "first": first.group(1) if first else "", "meet": meet.group(1) if meet else "",
                     "shared": shared.group(1) if shared else "",
                     "why": "" if got is not None else str(text)[:90],
                     "box": f"{box[2] - box[0]}x{box[3] - box[1]}"})
        return got, text
    return route_lanes


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--modules", nargs="*",
                    default=["tests.test_lanes_pairs", "tests.test_lane_goal", "tests.test_port_pairs"])
    a = ap.parse_args(argv)
    real = pairs.route_lanes
    pairs.route_lanes = wrapped(real)
    pairs.route = lambda *args, **kw: pairs.route_lanes(*args, **kw)
    t0 = time.time()
    try:
        suite = unittest.defaultTestLoader.loadTestsFromNames(a.modules)
        out = io.StringIO()
        result = unittest.TextTestRunner(stream=out, verbosity=0).run(suite)
    finally:
        pairs.route_lanes = real
        pairs.route = lambda *args, **kw: pairs.route_lanes(*args, **kw)
    seen, rows = set(), []
    for r in ROWS:
        key = (r["net"], r["kind"], r["ok"], r["n"], r["cost"], r["box"])
        if key in seen:
            continue
        seen.add(key)
        rows.append(r)
    print(f"tests: {result.testsRun} run, {len(result.failures)} failed, {len(result.errors)} errors, "
          f"{time.time() - t0:.1f} s; {len(ROWS)} pair jobs laid, {len(rows)} distinct")
    print()
    print("| job | kind | box | routed | carriers | cost | s | first | meet | shared | note |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        print(f"| {r['net']} | {r['kind']} | {r['box']} | {'ok' if r['ok'] else 'FAIL'} | {r['n']} | "
              f"{r['cost'] if r['cost'] is not None else ''} | {r['s']} | {r['first']} | {r['meet']} | "
              f"{r['shared']} | {r['why']} |")
    ok = [r for r in rows if r["ok"]]
    print()
    print(f"jobs {len(rows)}; routed {len(ok)}; carriers {sum(r['n'] for r in ok)}, cost "
          f"{sum(r['cost'] for r in ok):.1f}; seconds {sum(r['s'] for r in ROWS):.2f} over every call")
    return 0


if __name__ == "__main__":
    sys.exit(main())

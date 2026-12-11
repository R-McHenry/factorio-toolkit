"""oracle_pool_bench: corpus entries measured serially and with ``oracle.pool`` (n at once), for
the wall time. Each entry as the corpus admits it (``tools/corpus.py``: its asks, its force's
hands, its Flat for ports), settled with 60 s windows.

    python tools/oracle_pool_bench.py [--n 4] [--only a,b] [--serial]
"""
from __future__ import annotations

import argparse
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

import corpus as ct  # noqa: E402

from fkcore import fkp, oracle  # noqa: E402
from fkcore.catalog import Catalog  # noqa: E402

CAT = Catalog.load()
#: the twelve entries that are neither bays, chains nor mods
TWELVE = ("hourglass-8to8", "hourglass-16to16", "hourglass-16to4", "hourglass-4to16",
          "hourglass-uneven", "hourglass-wall", "hourglass-24to24", "hourglass-32to16",
          "hourglass-32to32", "balancer-4x4", "balancer-4x4-rory", "smelter-stack")


def one(name):
    """Measure one entry; -> (name, consumers met / consumers, windows, wall seconds)."""
    t0 = time.time()
    e = ct.Entry(os.path.join(ROOT, "corpus", name))
    lay_path = e.path("layout.fkp")
    asks = ct.oracle_asks(e)
    flat = None
    if any("/" in end for end in asks):
        flat = ct.elaborate(e, CAT, layout=fkp.load(lay_path))
    hands = ct.force_hands(e)
    stack = int((e.build.get("force") or {}).get("belt_stack", 1))
    with oracle.Oracle(name=f"pool-{name}", hands=hands, belt_stack=stack) as o:
        p = o.place(lay_path, flat=flat)
        o.feed(p, asks=asks)
        m = o.measure(p, 3600, asks=asks, warm="settle")
    rows = ct._named(list(m), m)
    cons = [d for d in rows if e.connections.get(d["connection"], {}).get("role") == "consumer"]
    # C2: within the oracle tolerance (fkcore/tolerances.py, read by corpus.py by path)
    met = sum(1 for d in cons if d["asked"]
              and d["got"] >= (1 - ct.ORACLE_TOL) * d["asked"] - 1e-9)
    return name, f"{met}/{len(cons)}", m.windows, round(time.time() - t0, 1)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--n", type=int, default=4)
    ap.add_argument("--only")
    ap.add_argument("--serial", action="store_true", help="also run them one after another")
    a = ap.parse_args(argv)
    names = a.only.split(",") if a.only else list(TWELVE)
    out = {}
    if a.serial:
        t0 = time.time()
        out["serial"] = [one(n) for n in names]
        out["serial_s"] = time.time() - t0
    t0 = time.time()
    out["pool"] = oracle.pool(one, names, n=a.n)
    out["pool_s"] = time.time() - t0
    for k in ("serial", "pool"):
        if k in out:
            print(f"{k}: {out[k + '_s']:.0f} s")
            for r in out[k]:
                print("  ", r)
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""route_orders: one design routed with its nets in shuffled orders (router 5.0, the finish's W12).

    python tools/route_orders.py [NAME | PATH.fk ...] [--orders 3] [--nets] [--bar 2.0]

The measure of "order effects out": each source is routed from scratch in the order of the file
and in ``--orders`` shuffled ones (``route --first`` with every net of the design, shuffled by
a fixed seed 1, 2, ...), and per order it prints the route carriers (belts and inserters apart),
the nets that failed, the nets left open and the leaks by ``fkcore.connect``, the rounds each
level negotiated and the seconds. Per source: the spread, (most - fewest) / fewest carriers,
against ``--bar`` percent (the design's 2). ``--nets``: the carriers of each net too.

Default sources: early-mall, compact-mall and redgreen (``NAMES``).

Exit status: 0 when every order of every source routes every net with no leak and the spread
is within the bar; 1 when a net failed, is open or leaks in some order; 3 when only the spread
is over the bar. Stdlib and fkcore only; nothing is written.
"""
from __future__ import annotations

import argparse
import collections
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

NAMES = {"early-mall": "agent/docs/examples/early-mall.fk",
         "compact-mall": "agent/docs/examples/compact-mall.fk",
         "redgreen": "games/redgreen/main.fk"}


def placed(path, cat):
    """(flat, layout) of the source at ``path``, placed by its hints (nothing routed). The
    layout is the router's (``centres.enter``): this tool only routes."""
    from fkcore import centres, expand, lang
    from fkcore.elaborate import elaborate
    with open(path, encoding="utf-8") as fh:
        f = lang.parse(fh.read(), path)
    flat = elaborate(f, dict(f.modules), cat, os.path.splitext(os.path.basename(path))[0])
    return flat, centres.enter(expand.expand_factory(flat, cat)[0], cat)


def order_of(flat, seed):
    """``route --first`` for order ``seed``: () the order of the file (None), else every net
    of the design shuffled by ``random.Random(seed)``."""
    if seed is None:
        return ()
    nets = sorted(flat.nets)
    random.Random(seed).shuffle(nets)
    return tuple(nets)


def routed(flat, lay, cat, seed):
    """One order -> {carriers, belts, inserters, by net, failed, open, leaks, zero (the nets
    with an end at 0.00 of its ask), rounds, secs}."""
    from fkcore import connect, route
    t0 = time.perf_counter()
    r = route.route_layout(flat, lay, cat, first=order_of(flat, seed))
    secs = time.perf_counter() - t0
    by, hands = collections.Counter(), 0
    for key, e in r.layout.entities.items():
        if key.startswith("~"):
            by[key[1:].rsplit("/", 1)[0]] += 1
            hands += "inserter" in e.name
    rep = connect.connect(r.layout, cat, connect.endpoints(flat), route._ports(flat))
    # the nets the judge reads at nothing of what an end asks ("short  net:item 0.00/x")
    zero = sorted({ln.split()[1].split(":")[0] for ln in r.lines
                   if ln.startswith("short") and ln.split()[2].startswith("0.00/")})
    return {"seed": seed, "carriers": sum(by.values()), "inserters": hands, "zero": zero,
            "belts": sum(by.values()) - hands, "nets": dict(by), "failed": sorted(r.failed),
            "open": sorted(n for n, x in rep.nets.items() if x.status != "connected"),
            "leaks": len(rep.leaks), "secs": secs,
            "rounds": {u or ".": p.get("rounds") for u, p in (r.pressure or {}).items()}}


def spread(rows):
    """(most - fewest) / fewest carriers of ``rows``, in percent."""
    tot = [x["carriers"] for x in rows]
    return 100.0 * (max(tot) - min(tot)) / max(1, min(tot))


def measure(path, cat, orders=3):
    """``path`` in the order of the file and in ``orders`` shuffled ones -> [``routed``]."""
    flat, lay = placed(path, cat)
    return [routed(flat, lay, cat, seed) for seed in [None] + list(range(1, orders + 1))]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("sources", nargs="*", help="a name of NAMES or a .fk path")
    ap.add_argument("--orders", type=int, default=3)
    ap.add_argument("--nets", action="store_true")
    ap.add_argument("--bar", type=float, default=2.0)
    a = ap.parse_args(argv)
    sys.path.insert(0, ROOT)
    from fkcore.catalog import Catalog
    cat = Catalog.load()
    bad = wide = False
    for name in a.sources or list(NAMES):
        path = NAMES.get(name, name)
        if not os.path.isabs(path):
            path = os.path.join(ROOT, path) if name in NAMES else os.path.abspath(path)
        rows = measure(path, cat, a.orders)
        for x in rows:
            what = "the file's" if x["seed"] is None else f"shuffle {x['seed']}"
            wrong = "".join(f"; {k} {x[k]}" for k in ("failed", "open") if x[k]) + \
                (f"; {x['leaks']} leaks" if x["leaks"] else "")
            bad = bad or bool(wrong)
            print(f"{name:14} {what:10} {x['carriers']:4} carriers ({x['belts']} belts, "
                  f"{x['inserters']} inserters){wrong}; rounds {x['rounds']}; "
                  f"{x['secs']:.1f} s", flush=True)
            if a.nets:
                print("    " + " ".join(f"{n}={c}" for n, c in sorted(x["nets"].items())))
        tot = [x["carriers"] for x in rows]
        pct = spread(rows)
        wide = wide or pct > a.bar
        print(f"{name:14} spread     {min(tot)} to {max(tot)} carriers: {pct:.1f}% "
              f"({'within' if pct <= a.bar else 'over'} the bar of {a.bar:g}%)")
    return 1 if bad else 3 if wide else 0


if __name__ == "__main__":
    sys.exit(main())

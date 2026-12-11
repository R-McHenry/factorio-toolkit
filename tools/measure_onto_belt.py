"""measure_onto_belt: what an inserter puts on an empty moving belt, as a share of what it moves
chest to chest, measured in the oracle (``fkcore.oracle``) for every inserter type, hand size and
belt tier. ``fkcore.lanes.inserter_rate`` (``onto_belt=``) is the judge's and the router's figure
for it, printed beside each measurement as ``model``.

    python tools/measure_onto_belt.py [--ticks N]     writes out/onto-belt-oracle.json

One oracle per hand setting (the force's hand and bulk hand), each with one chest-to-chest
fixture per inserter and one chest-to-belt fixture per inserter and belt. The belt runs east
past the inserter's drop tile and a counted sink takes everything at its head.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from fkcore import fkp, lanes, oracle  # noqa: E402
from fkcore.catalog import Catalog  # noqa: E402

OUT = os.path.join(ROOT, "out", "onto-belt-oracle.json")
CAT = Catalog.load()
ARMS = ("inserter", "long-handed-inserter", "fast-inserter", "bulk-inserter", "stack-inserter")
BELTS = ("transport-belt", "fast-transport-belt", "express-transport-belt", "turbo-transport-belt")
#: (hand, bulk hand) of the force: the non-bulk hands 1 to 4 and the bulk hands 1 to 12
HANDS = ((1, 1), (2, 2), (3, 4), (4, 8), (4, 12))
CELL = 24


def fixture(arm, belt):
    """A supplied chest, ``arm`` picking from it and dropping south: into a chest (``belt`` None)
    or onto a 12-tile belt running east. -> (layout, source key, meter)."""
    lay = fkp.Layout(level="factory", name=f"onto-{arm}-{belt or 'chest'}", size=None)
    n = [0]

    def add(name, x, y, d=None, **attrs):
        n[0] += 1
        key = f"~x/e{n[0]}"
        attrs.setdefault("net", "x")
        lay.put(key, name, x, y, d, {k: str(v) for k, v in attrs.items()})
        return key
    reach = 2 if arm == "long-handed-inserter" else 1
    add(arm, 7, 6, 0)                                   # picks from the north, drops south
    src = add("steel-chest", 7, 6 - reach, item="iron-plate", net="")
    if belt is None:
        return lay, src, add("steel-chest", 7, 6 + reach, net="")
    keys = [add(belt, x, 6 + reach, 4) for x in range(2, 14)]
    return lay, src, keys[-1] + ".out"


def measure(hands, ticks):
    rows = []
    with oracle.Oracle(name=f"onto-{hands[0]}-{hands[1]}", research="none", hands=hands) as o:
        arms = [a for a in ARMS if CAT.has_entity(a)]
        belts = [b for b in BELTS if CAT.has_entity(b)]
        i = 0
        for arm in arms:
            chest = None
            for belt in (None,) + tuple(belts):
                lay, src, meter = fixture(arm, belt)
                p = o.place(lay, at=((i % 8) * CELL, (i // 8) * CELL + 40))
                i += 1
                o.supply(p, src, item="iron-plate")
                o.sink(p, meter, cap=math.inf)
                m = o.measure(p, ticks, warm=600)
                got = next(r.got for r in m if r.connection == meter)
                if belt is None:
                    chest = got
                _rot, bulk, own = lanes._proto(CAT, arm)
                n = (hands[1] if bulk else hands[0]) + own
                rows.append({"arm": arm, "hand": n, "belt": belt, "got": round(got, 3),
                             "chest": round(chest, 3),
                             "share": round(got / chest, 3) if chest else None,
                             "model": round(lanes.inserter_rate(
                                 arm, hands[0], hands[1], onto_belt=belt or False, cat=CAT), 3)})
        return {"hands": o.hands, "factorio": o.version, "rows": rows}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--ticks", type=int, default=3600)
    a = ap.parse_args(argv)
    got = oracle.pool(lambda h: measure(h, a.ticks), HANDS, n=len(HANDS))
    seen = set()
    print(f"{'arm':<22} {'hand':>4}  {'belt':<24} {'got':>7} {'chest':>7} {'share':>6} {'model':>7}")
    for run in got:
        for r in run["rows"]:
            k = (r["arm"], r["hand"], r["belt"])
            if k in seen:
                continue
            seen.add(k)
            print(f"{r['arm']:<22} {r['hand']:>4}  {r['belt'] or 'chest':<24} {r['got']:>7.3f} "
                  f"{r['chest']:>7.3f} {r['share']:>6.3f} {r['model']:>7.3f}")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(got, fh, indent=1)
    print(f"written {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

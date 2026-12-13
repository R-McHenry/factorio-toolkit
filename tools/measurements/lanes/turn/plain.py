"""plain.py ARM OUT: the plain cases for one arm (burner-inserter | inserter | fast-inserter).

Positions: straight; turnR_N (right turn, hand on the side the hourglass's p0 stands);
turnR_E (same turn, hand beyond it); turnL_S (left turn, traffic on its inner = left lane);
before (the straight tile just before a right turn); after (the straight tile just after it).
A hand at a turn always drops onto the turn's inner lane (probe.log), so the traffic rides the
inner lane in every turn case. Traffic on that lane: none; fast inserters upstream metered at
1.875 | 1.875+1.875 | 2.0+1.6+1.2 (the entry's p1-p3) | 2.0+2.0+2.0; or a lane feed (packed
runs) at 1.875 | 3.75 | 4.8 | 6.0 /s (25, 50, 64, 80% of 7.5/s).
The test hand's chest is supplied freely; warm 3600 ticks, 6 windows of 3600 ticks."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import turnlib as L
arm, out = sys.argv[1], sys.argv[2]
POS = ("straight", "turnR_N", "turnR_E", "turnL_S", "before", "after")
TRAFFIC = [("none", ())]
TRAFFIC += [("ins", r) for r in ((1.875,), (1.875, 1.875), (2.0, 1.6, 1.2), (2.0, 2.0, 2.0))]
TRAFFIC += [("run", (r,)) for r in (1.875, 3.75, 4.8, 6.0)]
fx = [(arm, pos, kind, rates, "L" if pos == "turnL_S" else "R")
      for pos in POS for kind, rates in TRAFFIC]
cases = L.write_design(out, fx)
logf = open(os.path.join(out, "run.log"), "w")
def log(s):
    print(s, flush=True); logf.write(s + "\n"); logf.flush()
wins, lanes = L.run(os.path.join(out, "design.fk"), warm=3600, nwin=6, log=log, lanes=True)
log("LANES " + lanes)
use = wins[2:]
def mean(p):
    return sum(w.get(p, 0.0) for w in use) / len(use)
def spread(p):
    v = [w.get(p, 0.0) for w in use]
    return max(v) - min(v)
for c in cases:
    k = c["k"]
    feed = [f".u{k}_{j}" for j in range(len(c["rates"]))] if c["kind"] == "ins" else (
        [f".f{k}"] if c["kind"] == "run" else [])
    c["traffic"] = sum(mean(p) for p in feed)
    c["drop"] = mean(f".t{k}")
    c["drop_spread"] = spread(f".t{k}")
    c["out"] = mean(f".o{k}")
    c["windows"] = [round(w.get(f".t{k}", 0.0), 3) for w in wins]
alone = next(c["drop"] for c in cases if c["pos"] == "straight" and c["kind"] == "none")
for c in cases:
    c["alone"] = alone
    c["bound"] = min(alone, L.LANE - c["traffic"])
    c["share"] = c["drop"] / c["bound"] if c["bound"] > 0 else None
    log(f"{c['pos']:<9} {c['kind']:<4} asked {sum(c['rates']):5.3f} traffic {c['traffic']:5.3f} "
        f"drop {c['drop']:5.3f} (+-{c['drop_spread']:.3f}) bound {c['bound']:5.3f} "
        f"share {100 * (c['share'] or 0):5.1f}%  w {c['windows']}")
with open(os.path.join(out, "result.json"), "w") as fh:
    json.dump(cases, fh, indent=1)

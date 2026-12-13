"""run.py OUT: build the five fixtures in OUT, run the game, write result.json and run.log."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ugsidelib as L
out = sys.argv[1]
cases = L.write_design(out)
logf = open(os.path.join(out, "run.log"), "w")
def log(s):
    print(s, flush=True); logf.write(s + "\n"); logf.flush()
wins, lanes, version = L.run(os.path.join(out, "design.fk"), log=log)
log("LANES " + lanes)
belts = {}
for tok in lanes.split():
    x, y, d, ug, a, b = tok.split(",")
    belts[(int(x), int(y))] = (int(d), ug, a, b)
res = {"version": version, "windows": wins, "cases": []}
for c in cases:
    k = c["k"]
    rate = {it: sum(w.get(f".o{k}.{it}", 0.0) for w in wins[1:]) / max(1, len(wins) - 1)
            for it in ("iron-plate", "copper-plate")}
    fl = [(tuple(t), belts.get(tuple(t))) for t in [c["feed"], [c["feed"][0], c["feed"][1] + 1]]]
    down = [(t, belts.get(tuple(t))) for t in c["watch"]]
    log(f"CASE {c['name']}: sink iron {rate['iron-plate']:.3f}/s copper {rate['copper-plate']:.3f}/s (windows 2-4)")
    for t, v in fl:
        log(f"   feed belt {t}: left {v[2] if v else '?'} | right {v[3] if v else '?'}")
    for t, v in down:
        log(f"   {t}: {v}")
    res["cases"].append({**c, "rate": rate, "feed_lanes": [[list(t), v] for t, v in fl],
                         "downstream": [[list(t), v] for t, v in down]})
json.dump(res, open(os.path.join(out, "result.json"), "w"), indent=1)

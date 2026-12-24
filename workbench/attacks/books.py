"""What ``cloud.jsonl`` says, a line for each part of the time: where pollution went and who came."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from scripts.timeplan.attacks import NESTS, reaching
W = float(sys.argv[1]) if len(sys.argv) > 1 else 30
key = None
for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cloud.jsonl")):
    r = json.loads(l)
    if (r["rate"], r["seed"]) != key: key, prev = (r["rate"], r["seed"]), dict(nests=0, rest=0, made=0, n=0)
    if r["minutes"] % W == 0 and r["minutes"]:
        n, d = sum(r["came"].values()), r["made"] - prev["made"]
        a, b = r["nests"] - prev["nests"], r["rest"] - prev["rest"]
        mid = r["minutes"] - W / 2; rule = reaching(mid * 60, r["rate"] * mid, NESTS["near" if r["seed"] else "far"])
        print(f"{r['rate']:>7g}/min map {r['seed']} {r['minutes']:>4g} min: to nests {a / d:5.1%}, rule {rule:5.1%} ({a / W:6.0f}/min), ground and trees {b / d:4.0%} ({b / W:6.0f}/min), evolution {r['evo']:.2f}, {n - prev['n']:5d} came, {a / max(1, n - prev['n']):5.1f} pollution each")
        prev = dict(nests=r["nests"], rest=r["rest"], made=r["made"], n=n)

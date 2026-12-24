"""distance_report.py SCREEN STAGE: turrets, stone lost and toll at each size, a line a design."""
import json, os, sys
from price import toll
from bench import HERE, STAGES
R = [json.loads(l) for l in open(os.path.join(HERE, "results", "distance.jsonl"))]
R = [r for r in R if r["screen"] == sys.argv[1] and r["stage"] == sys.argv[2]]
sizes = sorted({r["n"] for r in R})
print(f"{'':44}" + "".join(f"{str(n) + ': held turrets stone toll':>32}" for n in sizes))
for nm in dict.fromkeys(r["name"] for r in R):
    out = f"{nm:44}"
    for n in sizes:
        g = [r for r in R if r["name"] == nm and r["n"] == n]
        if not g: continue
        k = len(g); f = lambda x: sum(map(x, g)) / k
        out += f"{str(sum(r['held'] for r in g)) + '/' + str(k):>12}{f(lambda r: r['turrets']):>7.1f}{f(lambda r: r['lost'].get('stone-wall', 0)):>6.1f}{f(lambda r: sum(toll(r, STAGES[r['stage']]['ammo']).values())):>7.0f}"
    print(out)

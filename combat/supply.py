"""FireWall fed by its own pipe and belt from one end, through ten waves of 200: how much oil and how many rounds a second it needs, and
whether the far end of a longer wall starves. Nothing is mended. (The figures in README.md
are of the module with one row of stone at 6 tiles; it has two now.) supply.py -> results/supply.jsonl"""
import json, os, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
os.environ.setdefault("FK_FACTORIO", os.path.expanduser("~/factorio-2.1.28/factorio/bin/x64/factorio"))
from fk.api import asks, elaborate, force, plan_routes, route, run_waves, standing_layout
ST = json.load(open(os.path.join(HERE, "stages.json")))
SRC = """import FireWall from "defence.fk"
box (0, 0) (%d, 15)
wall = Stack<cell=FireWall, n=%d, gap=6> @(0, 0)
port oil: in crude-oil @(0, 10, w)%s
port rounds: in piercing-rounds-magazine @(0, 14, w)%s
net oil: oil -> wall[0].i.fluid
net rounds: rounds -> wall[0].i.ammo
"""

def one(a):
    st, n, oil, rounds, fill, seed = a
    rate = lambda v: "" if v is None else f" rate={v}/s"                      # noqa: E731
    force("none")
    with tempfile.TemporaryDirectory() as t:
        p = os.path.join(t, "w.fk"); open(p, "w").write(SRC % (8 * n - 1, n, rate(oil), rate(rounds)))
        d = elaborate(p); tb = asks(d); b = standing_layout(d, None); lay = route(d, b, tb, plan=plan_routes(d, b, tb)).layout
        m = run_waves(d, lay, waves=(200,) * 10, evolution=ST[st]["evo"], table=tb, warmup=fill, seed=seed, research=",".join(ST[st]["research"]))
    return dict(stage=st, cells=n, oil=oil, rounds=rounds, fill=fill, seed=seed, held=sum(w.held for w in m.waves), lost=[dict(w.lost) for w in m.waves],
                empty=[f.text() for f in m.findings if f.code == "turret-empty"])

if __name__ == "__main__":
    J = [("blue", 8, o, r, f, s) for o, r, f in ((None, None, 200), (5, 1, 200), (1, 1, 200), (0.2, 1, 200), (None, 0.1, 200), (5, 1, 20)) for s in (1, 2)]
    J += [("yellow", 8, None, None, 200, s) for s in (1, 2)] + [("blue", 24, None, None, 200, s) for s in (1, 2)]
    with ProcessPoolExecutor(4) as ex, open(os.path.join(HERE, "results", "supply.jsonl"), "w") as f:
        for r in ex.map(one, J):
            f.write(json.dumps(r) + "\n"); f.flush()
            fell = {}
            for w in r["lost"]:
                for k, v in w.items(): fell[k] = fell.get(k, 0) + v
            print(f"{r['stage']:7}{8 * r['cells']:4} tiles oil {r['oil']} rounds {r['rounds']} fill {r['fill']} s seed {r['seed']}: held {r['held']}/10 fell {fell} empty in {len(r['empty'])} waves", (r["empty"] or [""])[-1][:120], flush=True)

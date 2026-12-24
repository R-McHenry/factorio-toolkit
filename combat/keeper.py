"""The Keeper: six waves of 200 on examples/defence/kept_wall.fk with its clock and with the clock off, by robots a roboport and seconds between waves. keeper.py STAGE"""
import json, os, sys, dataclasses, tempfile
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
os.environ.setdefault("FK_FACTORIO", os.path.expanduser("~/factorio-2.1.28/factorio/bin/x64/factorio"))
from fk.api import asks, elaborate, force, lay_tracks, merge, place_poles, place_wires, plan_routes, power_ids, power_switches, route, run_waves, standing_layout
ST = json.load(open(os.path.join(HERE, "stages.json")))
#: robot speed a player has by then, beside the war research
BOTS = {"black": "worker-robots-speed-2", "blue": "worker-robots-speed-3", "yellow": "worker-robots-speed-5"}
STOCK = {"land-mine": 800, "repair-pack": 100, "stone-wall": 200, "flamethrower-turret": 10, "gun-turret": 20}
EX = os.path.join(os.path.dirname(HERE), "examples", "defence", "kept_wall.fk")

def built(src):
    d = elaborate(src); t = asks(d); b = standing_layout(d, None); lay = route(d, b, t, plan=plan_routes(d, b, t)).layout
    lay = place_wires(d, lay).layout
    return d, merge(lay, place_poles(lay, ids=power_ids(d, lay), switches=power_switches(d)).layout), t

def one(a):
    st, wait, robots, rest, seed = a
    force("none")
    with tempfile.TemporaryDirectory() as t:
        p = os.path.join(t, "w.fk"); open(p, "w").write(open(EX).read().replace("keep = Keeper @", f"keep = Keeper<wait={wait}> @"))
        d, lay, tb = built(p)
        m = run_waves(d, lay, waves=(200,) * 6, evolution=ST[st]["evo"], research=",".join(ST[st]["research"] + [BOTS[st]]), table=tb, warmup=240, robots=robots, stock=STOCK, rest=rest, seed=seed)
    return dict(stage=st, wait=wait, robots=robots, rest=rest, seed=seed, waves=[dataclasses.asdict(w) for w in m.waves])

if __name__ == "__main__":
    for st in sys.argv[1:]:
        J = [(st, w, 25, 60, seed) for seed in (1, 2) for w in (900, 0)]
        with ProcessPoolExecutor(4) as ex, open(os.path.join(HERE, "results", "keeper.jsonl"), "a") as f:
            for r in ex.map(one, J):
                f.write(json.dumps(r) + "\n"); f.flush(); W = r["waves"]
                print(f"{st:7}{'clock' if r['wait'] else 'none '} {r['robots']:3} robots rest {r['rest']:3}: held {sum(w['held'] for w in W)}/6, robots lost {[w['robots'] for w in W]}, missing at the end {dict(W[-1]['missing'])}", flush=True)

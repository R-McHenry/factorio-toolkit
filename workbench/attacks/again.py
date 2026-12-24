"""Wave after wave on mines alone, with robots that put them back: ten waves of 200, two roboports with 60 robots behind (``siege.py`` of the combat
study). A line a siege in ``again.jsonl``. COMBAT=PATH python3.12 again.py REST ROWS EVOLUTION[:RESEARCH] ..."""
import json, os, sys
from mines import HERE, bench, field
import siege
if __name__ == "__main__":
    rest, rows, jobs = int(sys.argv[1]), int(sys.argv[2]), []
    for a in sys.argv[3:]:
        evo, _, war = a.partition(":")
        bench.STAGES[a] = {"evo": float(evo), "research": ["land-mine", *([war] if war else [])], "ammo": {}}
        jobs += [((f"{rows} rows", field(2, rows)[1]), a, 200, 10, True, seed, rest) for seed in (1, 2)]
    with bench.ProcessPoolExecutor(4) as ex:
        for r in ex.map(siege.siege, jobs):
            with open(os.path.join(HERE, "again.jsonl"), "a") as f: f.write(json.dumps(r) + "\n")
            w = r["waves"][-1]
            print(f"evolution {r['stage']} {r['name']} rest {rest} s seed {r['seed']}: stood {r['stood']} of 10; mines laid again {dict(w['used'] or {}).get('land-mine')}, robots left {w['robots']} of 60", flush=True)

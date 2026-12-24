"""The library's walls, compiled, through the toolkit's own waves (scripts/hold.py), at each stage: library.py fire_wall mined_wall -> results/library.jsonl"""
import json, os, sys, dataclasses
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
os.environ.setdefault("FK_FACTORIO", os.path.expanduser("~/factorio-2.1.28/factorio/bin/x64/factorio"))
from fk.api import elaborate, read_layout
from scripts.hold import holds
ST = json.load(open(os.path.join(HERE, "stages.json")))
EX = os.path.join(os.path.dirname(HERE), "examples", "defence")
for name in sys.argv[1:]:
    d, lay = elaborate(os.path.join(EX, name + ".fk")), read_layout(os.path.join(EX, "out", name + ".fkp"))
    for st in ("black", "blue", "yellow"):
        got = holds(d, lay, sizes=(100, 200, 400, 800), evolution=ST[st]["evo"], research=",".join(ST[st]["research"]), ammo={"gun-turret": ST[st]["ammo"]["gun-turret"]}, fluid="crude-oil")
        print(name, st); print("\n".join(got.lines), flush=True)
        with open(os.path.join(HERE, "results", "library.jsonl"), "a") as f:
            f.write(json.dumps(dict(name=name, stage=st, holds=got.holds, price=got.price, front=got.front, rungs=[dict(size=r.size, held=r.held, toll=r.toll, waves=[dataclasses.asdict(w) for w in r.waves]) for r in got.rungs])) + "\n")

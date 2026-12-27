"""The departure gate shown on the freighter (blocks/freighter.fk), in a game of its own (.game/aqship):
    python3.12 keystone/bench/aqship_gate.py SCRATCH [NEED]
The ship is put up (compiled into SCRATCH), flies one round, and at Nauvis its belts are emptied of rounds by hand. It
must stay in port until they hold NEED magazines again (750), then leave. Given free as in freighter_bench.py."""
import json, os, subprocess, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "keystone", "bench"))
import freighter_bench as fb

OUT = os.path.abspath(sys.argv[1])
NEED = int(sys.argv[2]) if len(sys.argv) > 2 else 700
fb.G = os.path.join(ROOT, ".game", "aqship")
fb.SHIP[0] = os.path.join(fb.G, "surface")

def gate(*w):
    return fb.fk("game", "--sim", "--folder", fb.G, "--file", os.path.join(ROOT, "keystone", "bench", "aqship_gate.lua"),
                 fb.surface(), str(NEED), *w)

def build():
    for n in ("make", "deck"):                         # the freighter's own scripts, writing into this game's folder
        src = open(os.path.join(ROOT, "keystone", "bench", "freighter_%s.py" % n)).read()
        src = src.replace('".game", "freighter"', '".game", "aqship"').replace(
            'ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))', "ROOT = %r" % ROOT)
        path = os.path.join(OUT, "gate_%s.py" % n)
        open(path, "w").write(src)
        c, out, err = fb.sh(path)
        if c:
            raise SystemExit(err)
    fb.lua("tech", *fb.TECH)
    surf = fb.lua("build", "x").splitlines()[-1]
    open(fb.SHIP[0], "w").write(surf)
    cells = ["%d,%d" % (x - 12, y - 67) for x, y in json.load(open(os.path.join(fb.G, "cells.json")))]
    for i in range(0, len(cells), 300):
        fb.lua("tiles", surf, *cells[i:i + 300])
    fb.fk("paste", os.path.join(fb.G, "freighter.fkp"), "@-12,-67", "--sim", "--folder", fb.G, "on", surf)
    fb.lua("ins", surf)

def now():
    return json.loads(gate("report").splitlines()[-1])

def watch(label, seconds, step, stop=None):
    for _ in range(seconds // step):
        fb.run(step)
        o = now()
        print("%-22s t %6d  %-8s d %5.2f v %3.0f  rounds on the belts %4d, the hub hears %4d" % (
            label, o["tick"] // 60, o.get("at") or "flying", o["d"], o["v"], o["real"], o["heard"]), flush=True)
        if stop and stop(o):
            return o
    return o

build()
print(fb.lua("speed", fb.surface(), "30"))
fb.run(360)
print(fb.lua("fly_init", fb.surface(), "120"))
print(gate())
watch("first departure", 1800, 120, lambda o: not o.get("at"))
watch("to Vulcanus and back", 2400, 120, lambda o: o.get("at") == "nauvis")
o = now()
drain = os.path.join(OUT, "drain.lua")
open(drain, "w").write('local s=game.surfaces[ARGS.words[1]] for _,b in pairs(s.find_entities_filtered{type={"transport-belt",'
    '"underground-belt","splitter"}}) do for i=1,b.get_max_transport_line_index() do '
    'b.get_transport_line(i).remove_item{name="firearm-magazine",count=1000} end end rcon.print("drained")\n')
print(fb.fk("game", "--sim", "--folder", fb.G, "--file", drain, fb.surface()))
watch("drained, in port", 1800, 60, lambda o: not o.get("at"))

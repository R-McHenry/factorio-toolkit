"""Calcite tests on the bench: foundry_run_calcite.py share|ship   (game .game/fndy, started afresh)
Given free beyond foundry_bench.py: the calcite belt pieces between blocks; calcite itself, put into a feeder chest every 10 s
(share) or into a landing pad as ship loads (ship)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from foundry_bench import *
def calc(*a): return lua("calc", *a)
def start(area_):
    subprocess.run([sys.executable, "-m", "fk", "sim", "stop", "--folder", B], env=ENV, capture_output=True)
    fk("sim", "start", "--kickoff", "--folder", B); print(lua("setup", area_), flush=True)
def lay(k, x, y, kind, ore):
    BLOCKS[k] = (x, y, kind, ore, (17, 33)); paste(k, kind)
    a = [w("in", k, 1, ore), *[w("out", k, r) for r in (17, 33)], f"power@{x - 7},{y + 4}"]
    lua("rig", *a)
def made(k, a, b):
    m = (b[k]["tick"] - a[k]["tick"]) / 3600
    g = lambda n: (b[k].get("made." + n, 0) - a[k].get("made." + n, 0)) / m
    plate = 2 * (g("casting-iron") + g("casting-copper")); steel = g("casting-steel")
    cal = g("iron-ore-melting") + g("copper-ore-melting")
    return f"{k} plate {plate:5.0f} steel {steel:4.0f} calcite {cal / 1.5:5.1f}/min"
WIDE = 33
def area(k):
    x, y = BLOCKS[k][:2]; return f"{k}:{x - 3},{y},{x + 30},{y + 42}"
import foundry_bench; foundry_bench.area = area
def line(label, minutes, keys, step=None):
    a = stat(keys)
    if step: step(minutes)
    else: run(minutes)
    b = stat(keys)
    st = {k: {n[3:]: int(v) for n, v in b[k].items() if n.startswith("st.")} for k in keys}
    print(f"{label:26} " + " | ".join(made(k, a, b) for k in keys), flush=True)
    print(f"{'':26} " + " ".join(f"{k}:{st[k]}" for k in keys), flush=True)
if sys.argv[1] == "share":
    start("970,280,1075,345")
    lay("A", 1000, 300, "iron-4-4-2", "iron-ore"); lay("B", 1040, 300, "copper-4-4-3", "copper-ore")
    calc("belt@1024,1036,300"); calc("feeder@997,300")
    def feed(rate):
        def step(minutes):
            owed = 0.0
            for i in range(int(minutes * 6)):
                owed += rate / 6; n = int(owed); owed -= n
                if n: calc(f"feed:{n}@997,300")
                run(1 / 6)
        return step
    line("warm, 56/min (all)", 5, "AB", feed(56))
    line("56/min", 5, "AB", feed(56))
    line("50 %: 28/min, settle", 10, "AB", feed(28))
    line("50 %: 28/min", 15, "AB", feed(28))
    line("25 %: 14/min, settle", 10, "AB", feed(14))
    line("25 %: 14/min", 15, "AB", feed(14))
    line("back 56/min, first 3", 3, "AB", feed(56))
    line("back 56/min, +10", 10, "AB", feed(56))
else:
    start("960,-50,1200,50")
    order = [("A", 1000, "iron-4-4-2", "iron-ore"), ("B", 1040, "iron-4-4-2", "iron-ore"), ("E", 1080, "iron-2-2-1", "iron-ore"),
             ("C", 1120, "copper-4-4-3", "copper-ore"), ("D", 1160, "copper-4-4-3", "copper-ore")]
    for k, x, kind, ore in order: lay(k, x, 0, kind, ore)
    calc("belt@1024,1036,0", "belt@1064,1076,0", "belt@1092,1116,0", "belt@1144,1156,0")
    calc("pad@970,-12,4")                       # belt row y -1, from x 970 to 995
    calc("turnin@996,-1")
    keys = "ABECD"
    calc("belt@995,995,-1")
    def look(): return calc("look@970,-12")
    def period(label, load, minutes):
        msg = calc(f"load:{load}@970,-12") if load else "no load"
        a = stat(keys); run(minutes); b = stat(keys)
        stopped = sum(int(v) for k in keys for n, v in b[k].items() if n in ("st.fluid_ingredient_shortage", "st.item_ingredient_shortage"))
        total = 0; parts = []
        for k in keys:
            t = made(k, a, b); parts.append(t); total += float(t.split("calcite")[1].split("/")[0])
        print(f"{label:14} {msg:18} used {total:5.1f}/min  short foundries {stopped:2d}  {look()}  || " + " | ".join(p.replace(' calcite', ' ca') for p in parts), flush=True)
    loads = [2000, 3000, 2500, 2000, 3000, 2500]
    for i, n in enumerate(loads): period(f"ship {i + 1}", n, 17.5)
    # one ship (the only freighter) an hour late: 77.5 minutes between two loads
    period("late, 0-17", 0, 17.5); period("late, 17-35", 0, 17.5); period("late, 35-77", 0, 42.5)
    period("late ship in", 2500, 17.5)
    for i, n in enumerate(loads): period(f"after {i + 1}", n, 17.5)
    # the same lateness with the buffer filled first (stand-in: the pad and chests topped up)
    for k in range(4): calc("load:3000@970,-12")
    period("filled", 2000, 17.5); period("full late 0-35", 0, 35); period("full late 35-77", 0, 42.5); period("full late in", 2500, 17.5)

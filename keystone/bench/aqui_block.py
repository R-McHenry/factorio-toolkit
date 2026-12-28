"""One Aquilo block on flat ground, fed free: python3.12 keystone/bench/aqui_block.py NAME [STEPS...]  (game .game/aqb, started)
STEPS: build | run T (10m, 1h) | stat | shut ITEM | open ITEM | cut ITEM | give ITEM | freeze | thaw. Rates are a minute, over the run before."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aqui_bench import fk, lua, paste, run
X, Y = 4000, 0
AREA = ("3980", "-20", "4070", "50")
# the ports: (item, cell, the way it runs) fed and drained; pipes (cell the infinity pipe stands on, fluid, mode)
BLOCKS = {
 "qp": dict(feed=[("processing-unit", (0, 3), "E"), ("tungsten-carbide", (0, 6), "E"), ("superconductor", (0, 17), "E"),
                  ("carbon-fiber", (0, 20), "E"), ("lithium-plate", (0, 24), "E"), ("tungsten-plate", (0, 27), "E")],
            drain=[("quantum-processor", (44, 11), "E"), ("railgun-turret", (44, 24), "E")],
            pipe=[((-1, 14), "fluoroketone-cold", "at-least"), ((-1, 10), "fluoroketone-hot", "at-most")], tower=(-1, 7)),
 "lithium": dict(feed=[("holmium-plate", (-3, 15), "E"), ("solid-fuel", (-3, 19), "E")], drain=[("lithium-plate", (48, 16), "E")],
                 pipe=[((-4, 2), "lithium-brine", "at-least"), ((-4, 8), "ammonia", "at-least"), ((21, 24), "fluorine", "at-least"),
                       ((49, 11), "fluoroketone-cold", "at-most"), ((49, 5), "fluoroketone-hot", "at-least")], tower=(-4, 10)),
 "packs": dict(feed=[("ice", (0, 1), "E"), ("lithium-plate", (0, 3), "E")], drain=[("cryogenic-science-pack", (50, 1), "E")],
               pipe=[((-1, 15), "fluoroketone-cold", "at-least"), ((-1, 13), "fluoroketone-hot", "at-most")], tower=(-1, 8)),
 "balance": dict(drain=[("ice", (44, 10), "E"), ("solid-fuel", (44, 14), "E"), ("rocket-fuel", (44, 18), "E")], feed=[],
                 pipe=[((18, 41), "crude-oil", "at-least"), ((45, 28), "ammonia", "at-most")], water=(-16, -2, -6, 16), tower=(-7, 24)),
}
def setup(n):
    b = BLOCKS[n]
    lua("setup", "flat", 3960, -40, 4080, 70)
    if "water" in b: x0, y0, x1, y1 = b["water"]; lua("setup", "water", X + x0, Y + y0, X + x1, Y + y1)
    print(paste(n, X, Y))
    for item, (x, y), d in b["feed"]: lua("setup", "feed", X + x, Y + y, d, item, "inf")
    for item, (x, y), d in b["drain"]: lua("setup", "drain", X + x, Y + y, d)
    for (x, y), fluid, mode in b["pipe"]: lua("setup", "pipe", X + x, Y + y, fluid, mode)
    if "tower" in b: lua("setup", "tower", X + b["tower"][0], Y + b["tower"][1])
    lua("setup", "power", 3980, -20, 4060, 50)
def stat():
    o = lua("gstat", *AREA)
    d = {}; rest = []
    for l in o.split("\n"):
        p = l.split()
        if p[0] == "tick": d["tick"] = int(p[1])
        elif p[0] in ("made", "used"): d[(p[0], p[1])] = int(p[2])
        else: rest.append(l)
    return d, rest
def rates(a, b):
    m = (b["tick"] - a["tick"]) / 3600
    keys = sorted({k for k in b if k != "tick"}, key=lambda k: (k[1], k[0]))
    return " | ".join(f"{k[0]} {k[1]} {(b[k] - a.get(k, 0)) / m:.1f}" for k in keys if b[k] - a.get(k, 0))
BLOCKS["packsm"] = BLOCKS["packs"]
if __name__ == "__main__":
    name, steps = sys.argv[1], sys.argv[2:]
    last = None
    while steps:
        s = steps.pop(0)
        if s == "build": setup(name); last = stat()[0]
        elif s == "run":
            t = steps.pop(0); last = stat()[0]; run(t); now, rest = stat()
            print(f"--- {t} to tick {now['tick']}  per minute: {rates(last, now)}\n    " + "; ".join(rest)); last = now
        elif s in ("cut", "give"): print(lua("mode", *AREA, s, steps.pop(0)))
        elif s in ("freeze", "poweroff", "poweron"): print(lua("mode", *AREA, s))
        elif s in ("shut", "open", "full", "empty"):
            what = steps.pop(0)
            at = [(X + x, Y + y) for item, (x, y), d in BLOCKS[name]["drain"] if item == what]
            print(lua("gate", *AREA, s, what, *(at[0] if at else ())))

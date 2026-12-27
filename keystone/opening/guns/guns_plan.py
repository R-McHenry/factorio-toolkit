"""Writes opening/guns.plan: home.plan (its pieces bench left out), standing turret and magazine benches from minute 50, and
the spider's line that clears the five nest groups with turret blocks (steps.py, from clear_gen.py).
    python3.12 keystone/opening/guns/clear_gen.py && python3.12 keystone/opening/guns/guns_plan.py [END [early]]"""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); UP = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from steps import STEPS
AM = "assembling-machine-1"

def cond(item, n):
    return (" connect_to_logistic_network=true logistic_condition='{\"first_signal\":{\"type\":\"item\",\"name\":\"%s\"},"
            "\"comparator\":\"<\",\"constant\":%d}'" % (item, n))
def fkp(name, rows):
    out = [f"fkp 3 {name}"] + [f"e {name}/e{i} {r}" for i, r in enumerate(rows)]
    open(os.path.join(HERE, "out", name + ".fkp"), "w").write("\n".join(out) + "\n")

TURRETS, MAGS = 110, 1400
# "early": the benches from minute 50 whether or not the science block stands (all five groups cleared, the studies not finished)
EARLY = "early" in sys.argv[2:]
# the benches: standing from here on, never changed again
fkp("b_ga", ["fast-inserter -9,30 W", "inserter -7,28 S" + cond("firearm-magazine", MAGS)])
fkp("b_u2", ["fast-inserter 25,8 W", "long-handed-inserter 24,10 N", "fast-inserter 26,10 N", "inserter 27,12 W" + cond("gun-turret", TURRETS)])
fkp("b_c2", ["requester-chest 24,8 trash_not_requested=true request_filters='{\"sections\":[{\"filters\":[{\"comparator\":\"=\",\"count\":200,\"index\":1,\"name\":\"iron-plate\",\"quality\":\"normal\"},{\"comparator\":\"=\",\"count\":100,\"index\":2,\"name\":\"copper-plate\",\"quality\":\"normal\"}],\"index\":1}]}'"])
fkp("b_u4", ["fast-inserter 25,-16 W", "long-handed-inserter 24,-14 N", "inserter 26,-14 N", "inserter 27,-12 W" + cond("gun-turret", TURRETS)])
fkp("b_c4", ["requester-chest 24,-16 trash_not_requested=true request_filters='{\"sections\":[{\"filters\":[{\"comparator\":\"=\",\"count\":200,\"index\":1,\"name\":\"iron-plate\",\"quality\":\"normal\"},{\"comparator\":\"=\",\"count\":100,\"index\":2,\"name\":\"copper-plate\",\"quality\":\"normal\"}],\"index\":1}]}'"])
fkp("b_u5", ["long-handed-inserter 24,18 N", "inserter 27,20 W" + cond("firearm-magazine", MAGS)])
fkp("b_c5", ["requester-chest 24,16 trash_not_requested=true request_filters='{\"sections\":[{\"filters\":[{\"comparator\":\"=\",\"count\":200,\"index\":1,\"name\":\"iron-plate\",\"quality\":\"normal\"}],\"index\":1}]}'"])
benches = [
    "when time >= 50m" if EARLY else "when built scicu and built scilabs and built scired and built scigreen and built sciin",
    "decon -7,28,-7,28", "decon -9,30,-9,30",
    *[f"decon {x},{y},{x},{y}" for x, y in ((25, 8), (24, 10), (26, 10), (27, 12), (25, -16), (24, -14), (26, -14), (27, -12), (24, 8), (24, -16), (25, 16), (24, 18), (26, 18), (27, 20), (24, 16))],
    "at +15s",
    f"recipe @-7,30 {AM} firearm-magazine",
    f"recipe @27,8 {AM} iron-gear-wheel", f"recipe @25,12 {AM} gun-turret", f"recipe @27,-16 {AM} iron-gear-wheel", f"recipe @25,-12 {AM} gun-turret", f"recipe @25,20 {AM} firearm-magazine",
    "request @-10,30 requester-chest iron-plate=200",
    "paste guns/out/b_c2.fkp @0,0 ghosts",
    "paste guns/out/b_c4.fkp @0,0 ghosts",
    "paste guns/out/b_c5.fkp @0,0 ghosts", "paste guns/out/b_u5.fkp @0,0 ghosts",
    "paste guns/out/b_ga.fkp @0,0 ghosts", "paste guns/out/b_u2.fkp @0,0 ghosts", "paste guns/out/b_u4.fkp @0,0 ghosts",
]

S = "game --file spider.lua"
def go(*pts): return [f"{S} go " + " ".join(f"{x},{y}" for x, y in pts), "at +3s", "when arrived kit-spider"]
# the way to each group without crossing a living worm's 25 tiles
ORDER = [("n5", ((470, -75),)), ("n4", ((468, -100),)), ("n3", ()), ("n2", ((200, -215),)), ("n1", ((150, -270), (130, -335), (60, -335)))]
WAVES = {"n5": 2, "n4": 3, "n3": 4, "n2": 2, "n1": 3}
ports = ("8,8", "14,38", "33,-9", "43,32", "-36,20", "-44,66")
def clearing():
    out = []
    for g, via in ORDER:
        if g == "n1":
            # back for more robots and turrets before the last group, the one with the most worms
            out += go((30, -200), (14, 4)) + [f"carry construction-robot 20 out @{p}" for p in ports] + ["at +90s"]
        if via: out += go(*via)
        for stand, name, cells in STEPS[g]:
            out += go(stand)
            for w in range(WAVES[g]):
                out += [f"paste guns/out/{name}.fkp @0,0 ghosts", "at +20s"]
    return out

spider = [
    "when time >= 62m",
    *[f"carry construction-robot 20 out @{p}" for p in ports], "at +30s",
    *[f"carry construction-robot 20 out @{p}" for p in ports], "at +30s",
    f"{S} requests clear trash=no construction-robot=60 gun-turret=100 firearm-magazine=1100",
    "when time >= 64m and have gun-turret >= 88 and have firearm-magazine >= 500",
    *clearing(),
    *go((30, -200), (14, 4)),
    "warn \"spider home\"",
]

txt = open(os.path.join(UP, "home.plan")).read()
# the science's pastes get names, so that the benches wait until it stands: its belts and hands come from the benches they replace
open(os.path.join(HERE, "out", "b_belt.fkp"), "w").write(open(os.path.join(UP, "home", "out", "lim_u2_belt.fkp")).read().replace('"constant":420', '"constant":560'))
txt = txt.replace("paste home/out/lim_u2_belt.fkp", "paste guns/out/b_belt.fkp")
for n in ("scicu", "scilabs", "scired", "scigreen", "sciin"):
    txt = txt.replace(f"paste home/out/{n}.fkp", f"{n}: paste home/out/{n}.fkp")
# drop the track that turns u2 and u4 into piece benches
tracks = re.findall(r"(?ms)^  \[\n.*?^  \]\n", txt)
for t in tracks:
    if "lim_gear_furnace" in t: txt = txt.replace(t, "")
txt = txt.replace("logistics logistic-science-pack", "gun-turret logistics logistic-science-pack")
extra = "".join("  [\n" + "\n".join("    " + l for l in t) + "\n  ]\n" for t in (benches, spider))
k = txt.rindex("  )\n")
txt = txt[:k] + extra + txt[k:]
txt = re.sub(r"(?m)^end \+.*$", "end +" + (sys.argv[1] if len(sys.argv) > 1 else "85m"), txt)
txt = txt.replace("on queue repeat", "on mon repeat 5s when time >= 58m do game --file guns/mon2.lua\non queue repeat")
open(os.path.join(UP, "guns_early.plan" if EARLY else "guns.plan"), "w").write(txt)

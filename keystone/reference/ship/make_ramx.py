"""Ram with its engine room: out/ramx.fkp, from ram.py's hull (ents/ram.ent) and ramx.fk. python3.12 keystone/ship/ram.py --bow --spread --walls --engine --pierce; python3.12 keystone/ship/make_ramx.py"""
import os, sys
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
from base import *
SHIP = os.path.dirname(os.path.abspath(__file__))
cell = lambda n, c, k: f"""circuit_enabled=true circuit_condition='{{"first_signal":{{"type":"{c}","name":"{n}"}},"comparator":"<","constant":{k}}}'"""
B = "fast-transport-belt"; U = "fast-underground-belt"
E = ["post: medium-electric-pole -2,-5",
     "cells: inserter 0,4 N use_filters=true filters='[{\"index\":1,\"name\":\"uranium-fuel-cell\",\"quality\":\"normal\",\"comparator\":\"=\"}]' " + cell("uranium-fuel-cell", "item", 2),
     f"way: {B} 0,5 S circuit_read_hand_contents=true circuit_contents_read_mode=2", "cell: inserter 0,20 N " + cell("signal-T", "virtual", 600)]
E += [f"{B} 0,{y} S" for y in (*range(6, 11), *range(15, 20))] + [f"{U} 0,11 S ug=in", f"{U} 0,14 S ug=out"]
for x in (-1, 1):      # what the presses make comes back, each side by a hand of its own
    E += [f"{B} {x},{y} N" for y in (*range(5, 11), *range(15, 20))] + [f"{U} {x},14 N ug=in", f"{U} {x},11 N ug=out", f"fast-inserter {x},4 S"]
E += [f"{B} {x},19 E" for x in range(-16, -1)] + [f"{B} {x},19 W" for x in range(2, 17)]
E += [f"src1: bulk-inserter 2,4 N use_filters=true circuit_set_filters=true", "src2: bulk-inserter 3,4 N use_filters=true circuit_set_filters=true", f"{B} 2,5 E"] + [f"{B} 3,{y} S" for y in range(5, 12)]
E += [f"{B} {x},12 E" for x in range(-20, 20)] + [f"{B} 20,12 S", f"{B} 20,13 W", f"{B} -20,13 N"] + [f"read: {B} -19,13 W circuit_read_hand_contents=true circuit_contents_read_mode=2"] + [f"{B} {x},13 W" for x in range(-18, 20)]
E += [f"solar-panel {x},-6" for x in (-19, -15, -11, 9, 13, 17)] + [f"medium-electric-pole {x},-6" for x in (-17, -13, -9, 6, 11, 15)] + ["medium-electric-pole -2,4", "medium-electric-pole 2,7"]
open(os.path.join(SHIP, "ents", "engine.ent"), "w").write("# written by make_ramx.py\n" + "\n".join(E) + "\n")
if __name__ == "__main__":
    force(research="all"); d = elaborate(os.path.join(SHIP, "ramx.fk")); base = standing_layout(d); say = [f for f in d.findings if not f.warning]; own = cells(base)
    hull = rect(-30, -34, 29, 32); hub = rect(-4, -4, 3, 3); n = {}
    for k, e in base.entities.items():
        for c in base.cells(CAT, e):
            if tuple(c) in n: print("OVERLAP", c, k, n[tuple(c)])
            n[tuple(c)] = k
    print("outside", sorted(own - hull)[:5], "on the hub", sorted(own & hub)[:5])
    off = frozenset(((rect(-42, -46, 41, 44) - rect(-22, 4, 21, 20) - rect(-29, 21, 28, 32)) | hub) - own); t = asks(d)
    r = route(d, base, t, options=Options(keep_off=off, cross=Scoped(("hull",)), effort=Scoped(Effort(lanes=False, ground=True, inserters=(), tier="fast-transport-belt")))); say += [f for f in judge(d, r.layout, t, routed=r).findings if not f.warning]
    w = place_wires(d, r.layout, pole="medium-electric-pole", keep_off=frozenset(hub | (rect(-42, -46, 41, 44) - hull))); say += [f for f in w.findings if not f.warning]; lay = w.layout
    c = place_poles(lay, pole="medium-electric-pole", standing=[k for k, e in lay.entities.items() if is_pole(e)], keep_off=frozenset(hub | (rect(-42, -46, 41, 44) - hull))); say += [f for f in c.findings if not f.warning]
    lay = join_islands(plain_names(merge(lay, c.layout)), hub | (rect(-42, -46, 41, 44) - hull))
    write_layout(lay, os.path.join(SHIP, "out", "ramx.fkp"))
    f = open(os.path.join(SHIP, "out", "ramlwp_floor.lua")).read().replace("{-30, -34, 29, 28}", "{-30, -34, 29, 32}"); open(os.path.join(SHIP, "out", "ramx_floor.lua"), "w").write(f)
    print(len(lay.entities), "pieces |", bill(lay))
    for x in say[:20]: print("  ", x.code, x.where, x.msg[:260])

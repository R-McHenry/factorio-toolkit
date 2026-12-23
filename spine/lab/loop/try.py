"""python lab/loop/try.py NAME: compiles NAME.fk of this folder by itself; the verdict, what the router laid, and the layout as letters."""
import os, sys, time
from fk.api import *
here = os.path.dirname(os.path.abspath(__file__)); name = sys.argv[1]
W, H = 14, 6
ring = [(x, 0, "E") for x in range(W)] + [(W, y, "S") for y in range(H)] + [(x, H, "W") for x in range(W, 0, -1)] + [(0, y, "N") for y in range(H, 0, -1)]
with open(os.path.join(here, "ents", "ring.ent"), "w", newline="\n") as f:
    f.write("# the ring without its read tile\n" + "".join(f"$belt {x},{y} {d}\n" for x, y, d in ring if (x, y) != (W, 3)))
force(research="all")
t0 = time.time()
d = elaborate(os.path.join(here, name + ".fk")); show = lambda fs: [print("  ", f.code, f.where, f.msg[:330]) for f in fs]
show(d.findings)
t = asks(d); base = standing_layout(d)
off = frozenset((x, y) for x in range(-22, 37) for y in range(-22, 29) if not (-10 <= x <= 24 and -10 <= y <= 16))
r = route(d, base, t, options=Options(keep_off=off, **({"cross": Scoped((), nets=(("parts", ("loop",)),))} if name in "klm" else {}), effort=Scoped(Effort(inserters=("inserter", "fast-inserter", "long-handed-inserter"), lanes=True, ground=True, tier="transport-belt"))))
j = judge(d, r.layout, t, routed=r); show(j.findings)
print(name, j.verdict, f"{time.time() - t0:.1f}s")
for k, e in r.layout.entities.items():
    if k not in base.entities: print("   laid:", e.name, r.layout.xy(e), "NESW"[(r.layout.dir(e) or 0) // 4])
w = place_wires(d, r.layout, keep_off=off, pole="medium-electric-pole"); show(w.findings)
for k, e in w.layout.entities.items():
    if k not in r.layout.entities: print("   pole:", e.name, w.layout.xy(e))
write_layout(w.layout, os.path.join(here, name + ".fkp"))

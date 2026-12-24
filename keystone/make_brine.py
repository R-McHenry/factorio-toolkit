"""Aquilo's two further brine wells, at 90,10 and 92,17, onto the first one's pipe, warm all the way: out/aquilo_brine.fkp."""
from base import *
pipe = [(x, 11) for x in range(75, 82)] + [(x, 11) for x in range(86, 89)] + [(88, 12), (89, 12), (90, 12), (90, 16)]
ptg = [(82, 11, "W"), (85, 11, "E"), (90, 13, "N"), (90, 15, "S")]
heat = [(79, y) for y in (7, 8, 9, 10)] + [(x, 10) for x in (76, 77, 78)] + [(x, 10) for x in range(80, 89)] + [(83, y) for y in (11, 12, 13, 14)] + [(x, 14) for x in range(84, 92)] + [(91, 15), (89, 13), (89, 15), (89, 16), (89, 17)]
MOD = """items='[{"id":{"name":"speed-module-2"},"items":{"in_inventory":[{"inventory":2,"stack":0},{"inventory":2,"stack":1}]}}]'"""      # twice the wells' brine is worth more than anything else there: 24 packs a minute for 4, on 9.8 MW
E = ["j0 pumpjack 79,2 S " + MOD, "j1 pumpjack 90,10 S " + MOD, "j2 pumpjack 92,17 W " + MOD] + [f"p{i} pipe {x},{y}" for i, (x, y) in enumerate(pipe)] + [f"g{i} pipe-to-ground {x},{y} {d}" for i, (x, y, d) in enumerate(ptg)] + [f"h{i} heat-pipe {x},{y}" for i, (x, y) in enumerate(heat)]
E += ["a medium-electric-pole 86,8", "b medium-electric-pole 88,15", "old medium-electric-pole 78,7", "d medium-electric-pole 80,4"]
open(os.path.join(OUT, "aquilo_brine.fkp"), "w").write("fkp 3 aquilo_brine\n" + "".join(f"e {l}\n" for l in E) + "w 0 copper a b\nw 0 copper old a\nw 0 copper old d\n")
l = read_layout(os.path.join(OUT, "aquilo_brine.fkp")); from collections import Counter
print([c for c, n in Counter(tuple(c) for e in l.entities.values() for c in l.cells(CAT, e)).items() if n > 1], bill(l))
src = open(os.path.join(HERE, "..", "spine", "out", "aquilo_lines_floor.lua")).read().split("\n"); i = next(k for k, s in enumerate(src) if s.startswith("local T = ") or "for _, t in" in s)
T = sorted({tuple(c) for e in l.entities.values() for c in l.cells(CAT, e) if e.name != 'pumpjack' or c[0] > 82})
src[0] = "-- The floor of aquilo_brine: ice platform on the sea, concrete under what stands on ice (written by make_brine.py, after Spine's aquilo_lines_floor.lua)"
src[i] = "for _, t in ipairs{" + ", ".join('{"%s", %d, %d}' % (n, x, y) for x, y in T for n in ("ice-platform", "concrete")) + "} do"
open(os.path.join(OUT, "aquilo_brine_floor.lua"), "w").write("\n".join(src)); print(len(T), "cells")

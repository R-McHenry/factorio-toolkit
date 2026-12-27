"""The power plant of phase one on the real ground at the coal field 393,-148 (PLAN.md, "Power stands at the coal").
    python3.12 keystone/bench/power_make.py [N M [STANDING.fkp]]     -> keystone/fields/power_plant.fk, .game/mod/power-N-M.fkp
N Steam segments (18 MW each) and M segments of each of the three coal strips. With STANDING.fkp the layout is grown
from that one by the toolkit's plan (nothing standing moves).

The plant stands north of the field, coal on its north side and flowing west: from the field north, through the
plant's own three boilers (the pilot grid: pilot engines and the plant's drills, no wire to the main grid), then on into
Steam<N>, whose segments grow west. Rows of the coal/water line: coal y -190, water y -188, engines -186..-177.
The south of the field (y -143 and below) is left for the coal belt that leaves later. For 144 MW a second Steam row
goes north of this one (rows -206..-193, x 189..260 clear of cliffs) on further strips south of these."""
import os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *

N = int(sys.argv[1]) if len(sys.argv) > 1 else 4
M = int(sys.argv[2]) if len(sys.argv) > 2 else 4
standing = sys.argv[3] if len(sys.argv) > 3 else None
T = time.time()
def say(*a): print(f"[{time.time() - T:5.1f}]", *a, flush=True)

CELL = 'fuel=coal, boiler=boiler, engine=steam-engine, belt=fast-transport-belt, hand=burner-inserter'
POLES = "\n".join(f"pp{i} = PilotPole @({x}, {y})" for i, (x, y) in enumerate(
    [(368, -183), (368, -178), (361, -183), (361, -178), (370, -171), (372, -165)]))
src = f"""# The power plant at the coal field 393,-148. World cells: paste at @0,0. Written by keystone/bench/power_make.py
# (N={N} Steam segments, M={M} segments a coal strip); ground: keystone/fields/east.ground.
#   Steam<{N}>: {18 * N} MW on the main grid, x {340 - 35 * N}..340, y -190..-177, growing west.
#   pilot: 3 SteamCells (5.4 MW) at x 358..367, the plant's own grid: they and the drills, nothing else.
#   coal: three Mine strips at 371,-164 (y -164..-144), out north, west along y -190: pilot first, then the plant.
#   water: three offshore pumps on the south shore of the lake at y -224, one line along y -188.
import OffshorePump, SteamCell from "power.fk"
import Mine from "../blocks/mine.fk"
import Steam from "../blocks/steam.fk"

# one pole of the plant's own grid, each a module of its one cell so the coal may pass between them
module PilotPole box (0, 0) (0, 0) {{
  b = Literal<file="pole.ent"> @(0, 0)
}}

s = Steam<n={N}> @(340, -177, rot 2)

pilot = Stack<cell=SteamCell, n=2, {CELL}, along=fuel_out> @(366, -188, rot 2)
third = SteamCell<{CELL}> @(359, -188, rot 2)
# east of pilot cell 0 and between cells 1 and 2, then two down to the mine's head pole at 372,-160
{POLES}

m0 = Mine<ore=coal, n={M}> @(371, -164)
m1 = Mine<ore=coal, n={M}> @(371, -157)
m2 = Mine<ore=coal, n={M}> @(371, -150)

p0 = OffshorePump @(370, -224)
p1 = OffshorePump @(372, -224)
p2 = OffshorePump @(374, -224)

net j1: m1.out -> m0.more
net j2: m2.out -> m1.more
net coal: m0.out -> pilot[0].fuel_in
net on: pilot[-1].fuel_out -> third.fuel_in
net main: third.fuel_out -> s.coal
net water: p0.out, p1.out, p2.out -> pilot[*].water, third.water, s.water
"""
path = os.path.join(ROOT, "keystone", "fields", "power_plant.fk")
open(path, "w").write(src)

force(research="logistics")
g = read_terrain(os.path.join(ROOT, "keystone", "fields", "east.ground"))
off = frozenset(set(g.blocking()) | g.cliffs | {c for cells in g.rocks.values() for c in cells})
d = elaborate(path); t = asks(d)
say("elaborated")
opts = Options(keep_off=off, effort=Scoped(default=Effort(ground=True, tier="fast-transport-belt")))
if standing:
    start = standing_layout(d, standing)
    p = plan_routes(d, start, t, options=opts)
    r = route(d, p.layout, t, options=opts, plan=p)
else:
    r = route(d, standing_layout(d), t, options=opts)
say("routed")
j = judge(d, r.layout, t, routed=r)
for x in (*d.findings, *j.findings):
    if x.code not in ("unmated",): print("  ", "warn" if x.warning else "ERR", x.code, x.where, x.msg[:300])
say("verdict", "complete" if j.verdict.complete else j.verdict)
layout = r.layout
cat = Catalog.load()
hit = [(k, c) for k, e in layout.entities.items() for c in layout.cells(cat, e) if c in off]
say("pieces on water, cliff or rock:", hit[:8] or "none")
for x in check_power_budget(layout, ids=power_ids(d, layout)):
    print("  ", x.code, x.msg[:200])
print(power_budget(layout))
os.makedirs(os.path.join(ROOT, ".game", "mod"), exist_ok=True)
out = os.path.join(ROOT, ".game", "mod", f"power-{N}-{M}.fkp")
dry = [f for f in check_ground(layout, g) if "dry-drill" in f.msg]; print("  drills over no ore, which the game will refuse:", len(dry))
write_layout(layout, out)
from collections import Counter
say("written", out, len(layout.entities), dict(Counter(e.name for e in layout.entities.values())))

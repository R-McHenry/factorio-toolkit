"""Compile the yard with its water pump, poles and the roboport chain to the farms:
python3.12 keystone/bench/gleb_yard_make.py -> .game/mod/gleb-yard.fkp (farm and chain layouts are only read)."""
import math, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *
force(research="logistics")
G = read_terrain(os.path.join(ROOT, "keystone", "fields", "gleb_base.ground"))
cat = Catalog.load(); wet = set(G.blocking())
MOD = os.path.join(ROOT, ".game", "mod")
farm = read_layout(os.path.join(MOD, "gleb-farm.fkp")); chain = read_layout(os.path.join(MOD, "gleb-chain-1.fkp"))
def cells(lay, at=(0, 0)): return {(c[0] + at[0], c[1] + at[1]) for e in lay.entities.values() for c in lay.cells(cat, e)}
taken = cells(farm) | cells(chain, (8, -12)) | {(x, y) for x in range(46, 84) for y in range(-12, 34)}      # the second segment's ground
src = os.path.join(MOD, "gleb-top-yard.fk")
open(src, "w").write('import GlebYard from "../../keystone/blocks/gleb_yard.fk"\nyard = GlebYard @(-48, 0)\n')
dz = elaborate(src); t = asks(dz)
r = route(dz, standing_layout(dz), t)
j = judge(dz, r.layout, t, routed=r)
for x in (*dz.findings, *j.findings):
    if not x.warning: print("   ERR", x.code, x.where, x.msg[:250])
w = place_wires(dz, r.layout, keep_off=frozenset(set(G.cliffs) | taken))
for x in w.findings: print("   wire", x.code, x.msg[:200])
lay = w.layout
# water: an offshore pump at the near shore and a pipe to the yard's south edge at -40,46, under whatever lies between
def pipeway(a, b):
    hard = taken | wet | set(G.cliffs) | {(x, y) for x in range(-48, 3) for y in range(0, 46)}
    prev = {a: None}; front = [a]
    while front:
        nxt = []
        for c in front:
            for dx, dy, dn, back in ((1, 0, "E", "W"), (-1, 0, "W", "E"), (0, 1, "S", "N"), (0, -1, "N", "S")):
                for k in [0] + list(range(1, 10)):          # 0: the next cell; k: an underground pair from the next cell, k on
                    first = (c[0] + dx, c[1] + dy); end = (c[0] + dx * (k + 1), c[1] + dy * (k + 1))
                    if first in hard or end in hard or end in prev or abs(end[0] + 20) > 120 or not 0 < end[1] < 110: continue
                    prev[end] = (c, [("pipe", first, "")] if k == 0 else [("pipe-to-ground", first, back), ("pipe-to-ground", end, dn)])
                    nxt.append(end)
                    if end == b:
                        out = []
                        while prev[end]: end, bits = prev[end]; out = bits + out
                        return out
        front = nxt
    raise SystemExit("no way for the water")
PUMP = min((c for c, d in pump_places(G) if d == 8 and (c[0], c[1] - 1) not in set(G.cliffs) | taken | wet), key=lambda c: math.dist(c, (-40, 48)))
water = [("pipe", (PUMP[0], PUMP[1] - 1), "")] + pipeway((PUMP[0], PUMP[1] - 1), (-40, 46))
yard_off = frozenset(taken | wet | set(G.cliffs))
cover = place_poles(lay, pole="medium-electric-pole", keep_off=yard_off)
for f in cover.findings: print("   pole:", f.code, f.msg[:300])
lay = merge(lay, cover.layout)
# roboports from the yard out to each farm post, along the farm's poles, so that one network reaches the posts
occ = taken | cells(lay) | wet | set(G.cliffs)
soil = {tuple(map(int, l.split())) for l in open(os.path.join(ROOT, "keystone", "fields", "gleb_soil.txt"))}
towers = [min(farm.cells(cat, e)) for e in farm.entities.values() if e.name == "agricultural-tower"]
soil = {c for c in soil if any(abs(c[0] - tx) < 14 and abs(c[1] - ty) < 14 for tx, ty in towers)}      # only what a tower plants
bad_ground = occ | soil
def free(x, y): return not any((x + i, y + j) in bad_ground for i in range(-2, 2) for j in range(-2, 2))
ports = []
def chain_to(start, goal):
    """Roboports, each within 46 of the last by the larger of the two differences, from one that stands at start to goal."""
    at = start
    while max(abs(at[0] - goal[0]), abs(at[1] - goal[1])) > 46:
        cands = [(x, y) for x in range(at[0] - 46, at[0] + 47, 2) for y in range(at[1] - 46, at[1] + 47, 2)
                 if math.dist((x, y), goal) < math.dist(at, goal) - 8]
        cands.sort(key=lambda c: (math.dist(c, goal), c))
        at = next((c for c in cands if free(*c)), None)
        if at is None: raise SystemExit(f"no ground for a port on the way {start} -> {goal}")
        ports.append(at); bad_ground.update((at[0] + i, at[1] + j) for i in range(-2, 2) for j in range(-2, 2)); occ.update((at[0] + i, at[1] + j) for i in range(-2, 2) for j in range(-2, 2))
def posts():
    return [min(farm.cells(cat, e)) for e in farm.entities.values() if e.name == "roboport"]
for c in posts():
    c = (c[0] + 2, c[1] + 2)
    if c[1] > 100: chain_to((-28, 40), c)
    elif c[1] < -100: chain_to((0, 24), c)
text = [f"e +water/pump offshore-pump {PUMP[0]},{PUMP[1]} S"] + [f"e +water/{i} {n} {c[0]},{c[1]} {d}".rstrip() for i, (n, c, d) in enumerate(water)]
for k, (x, y) in enumerate(ports):
    text.append(f"e +port/{k} roboport {x},{y}")
    p = next((q for q in ((x + dx, y + dy) for dx in (2, -3, 0, 1, -1) for dy in (0, -1, 1, 2, -3)) if q not in occ), None)
    if p: text.append(f"e +port/p{k} medium-electric-pole {p[0]},{p[1]}"); occ.add(p)
os.makedirs(MOD, exist_ok=True)
out = os.path.join(MOD, "gleb-yard.fkp")
write_layout(lay, out)
body = open(out).read().rstrip("\n").split("\n")
open(out, "w").write("\n".join(body + text) + "\n")
lay = read_layout(out)
for f in check_ground(lay, G): print("   ground:", f.where, f.msg[:150])
bad = cells(lay) & taken
print("complete" if j.verdict.complete else j.verdict, len(lay.entities), "pieces,", len(ports), "ports to the farms, overlaps with farm and chain:", sorted(bad)[:8])
# power: the whole base at full work
for name, l in (("yard", lay), ("farm", farm), ("chain", chain)):
    for f in check_power_budget(l): print("   power", name, f.code, f.msg[:250])

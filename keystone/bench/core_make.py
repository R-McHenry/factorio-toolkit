"""Compile the core as one design: python3.12 keystone/bench/core_make.py core|core_grown OUTDIR [STANDING.fkp]
Routes the whole design, judges it, covers it with wires and poles -> OUTDIR/<name>.fkp. The router keeps to the box's inside
of the room the plan keeps free (the bench's sources stand outside the box)."""
import os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "keystone", "bench"))
from fk.api import *
import core_gen as G
name, W = sys.argv[1], sys.argv[2]; out = os.path.basename(name); standing = sys.argv[3] if len(sys.argv) > 3 else None
os.makedirs(W, exist_ok=True)
t0 = time.time()
def say(*a): print(f"[{time.time() - t0:5.0f}s]", *a, flush=True)
def box(x0, y0, x1, y1): return {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}
# kept free: second rows of circuits, plastic and red; the growth of acid, lubricant and batteries
ROOM = {"circuits row 2": box(212, 44, 280, 65), "plastic row 2": box(214, 111, 260, 122), "red row 2": box(212, 169, 350, 186),
        **{k: box(*v) for k, v in G.GROWTH.items()}}
off = set().union(*ROOM.values())
off |= box(-12, -12, G.WIDTH + 12, -1) | box(-12, 0, -1, G.HEIGHT + 12)     # the bench's ground, north and west
wy = G.BLOCKS["works"][2]
off |= box(212, wy + 38, 455, wy + 48)          # the bench's ports and their poles, over the works
for px, py in G.PORTS: off |= box(px, py, px + 6, py + 3)   # ... its further ports, each with a pole east of it
force(research="logistics")
d = elaborate(os.path.join(ROOT, "keystone", name + ".fk")); t = asks(d)
say("elaborated", len(d.findings), "findings")
for f in [f for f in d.findings if f.code != "unmated"][:30]: say("  d", f.code, f.where, f.msg[:300])
for x in os.environ.get("HOLD", "").split(","):     # a standing route that may gain pieces and lose none (S5)
    if x: d = hold(d, x)
start = standing_layout(d, standing) if standing else standing_layout(d)
cat = Catalog.load()
for k, e in start.entities.items():
    both = set(start.cells(cat, e)) & off
    if both and not standing: say("  a block stands in kept room:", k, sorted(both)[:3]); break
n = [0]
def prog(line):
    n[0] += 1
    if n[0] % 25 == 0: say("net", n[0], str(line)[:150])
units = G.UNITS + tuple(x for x in os.environ.get("UNITS", "").split(",") if x)
opts = Options(skip=tuple(x for x in os.environ.get("SKIP", "").split(",") if x), keep_off=frozenset(off), effort=Scoped(default=Effort(lanes=True, ground=True, tier="fast-transport-belt")))
plan = None
if standing:    # growth: what stands stays where it is (S4)
    plan = plan_routes(d, start, t, units=units, options=opts); start = plan.layout; say("planned on what stands")
r = route(d, start, t, units=units, progress=prog, options=opts, plan=plan)
say("routed", len(r.layout.entities), "pieces")
write_layout(r.layout, os.path.join(W, out + ".routed.fkp"))
j = judge(d, r.layout, t, routed=r)
say("VERDICT", j.verdict)
for f in j.findings:
    say("  ", "warn" if f.warning else "ERR", f.code, f.where, f.msg[:500])
lay = r.layout
w = place_wires(d, lay)
for x in w.findings: say("  wire", x.code, x.msg[:200])
lay = w.layout
if standing:    # the cover's poles that stand stay: taken as lines of the standing file, under keys of their own
    used = {c for e in lay.entities.values() for c in lay.cells(cat, e)}
    old = open(standing).read().split("\n")
    poles = os.path.join(W, "standing_poles.fkp")
    ren = lambda l: l.replace("+power/p", "+power/kept")
    keep = [f"fkp 3 {out}", old[1]] + [ren(l) for l in old if l.startswith("e +power/")]
    keep += [ren(l) for l in old if l.startswith("w ") and l.split()[3].startswith("+power/") and l.split()[4].startswith("+power/")]
    open(poles, "w").write("\n".join(keep) + "\n")
    lay = merge(lay, read_layout(poles))
    # every copper wire that stands is kept, those to a design's own poles too: place_poles
    # alone joins poles its own way, and dropped one wire of the standing layout
    pairs = {frozenset((w.a, w.b)) for w in lay.wires if w.colour == "copper"}
    stood = []
    for w in read_layout(standing).wires:
        a, b = (k.replace("+power/p", "+power/kept") for k in (w.a, w.b))
        if w.colour == "copper" and frozenset((a, b)) not in pairs and a in lay.entities and b in lay.entities:
            stood.append(type(w)(w.net, w.colour, a, b))
    lay = lay._replace(wires=tuple(lay.wires) + tuple(stood))
c = place_poles(lay, pole="medium-electric-pole", standing=[k for k, e in lay.entities.items() if e.name.endswith("electric-pole")], keep_off=frozenset(off))
for x in c.findings[:20]: say("  pole", x.code, x.msg[:300])
lay = merge(lay, c.layout)
write_layout(lay, os.path.join(W, out + ".fkp"))
pos = [p for e in lay.entities.values() for p in lay.cells(cat, e)]
say("footprint x", min(p[0] for p in pos), max(p[0] for p in pos), "y", min(p[1] for p in pos), max(p[1] for p in pos), "entities", len(lay.entities))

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
# core3 (phase one and a half, stage = the last letter of core3a..core3d): its design is written into OUTDIR
source = os.path.join(ROOT, "keystone", name + ".fk"); stage = name[5:] if name.startswith("core3") else None
if stage:
    source = os.path.join(os.path.abspath(W), out + ".fk")
    G.write3(source, stage, imports=os.path.relpath(os.path.join(ROOT, "keystone", "blocks"), os.path.dirname(source)) + "/")
    G.SOUTH = G.SOUTH3
# the ground (nothing on water, a cliff or a rock; trees are left to the paste), the ground kept for growth (core_gen.ROOM), the
# wells, what lies outside the box (the bench's sources stand there, and nothing goes west) and the bench's ports
g = read_terrain(os.path.join(ROOT, "keystone", "fields", "middle.ground" if stage else "core.ground"))
ground = set(g.blocking()) | g.cliffs | {c for cells in g.rocks.values() for c in cells}
off = set(ground) | set().union(*(box(*v) for v in G.ROOM.values())) | box(*G.WELLS)
others = {}     # cell -> the neighbour's layout that has a piece on it
for n in G.NEIGHBOURS:
    p = os.path.join(ROOT, n)
    if not os.path.exists(p): say("not here, so not kept off:", n); continue
    lay_n, cat_n = read_layout(p), Catalog.load()
    others.update({c: n for e in lay_n.entities.values() for c in lay_n.cells(cat_n, e)})
if stage:     # everything else of the whole base, the nuclear plant and the western copper; the second reactor cluster's room,
    cat_n = Catalog.load()      # the crude source's cell, and every box a later stage will stand in
    for n in ("whole2", "nuclear_new", "copper-west-new"):
        lay_n = read_layout(os.path.join(ROOT, ".game", "mod", n + ".fkp"))
        others.update({c: n for k, e in lay_n.entities.items() if not k.startswith("core2__") for c in lay_n.cells(cat_n, e)})
    off |= box(231, -36, 277, 56) | {(160, 282)}
    later = G.STAGES[G.STAGES.index(stage) + 1:]
    for n, (s_, mod, f, x, y, w, h) in G.BLOCKS3.items():
        if s_ in later: off |= box(x, y, x + w - 1, y + h - 1)
    for s_ in later:
        for x, y in G.PORTS3[s_]: off |= box(x, y, x + 3, y + 3)
        for gr, (item, x, lanes, how, y, rate) in G.JOINS3.items():
            if s_ == "c" and gr == "ld": off |= box(x, y, x + 7, y + 21)
    for gr, user, y, ports in G.TAPS3:
        x = (G.GROUPS.get(gr) or G.JOINS3[gr])[1]
        if min(ports) in later: off |= box(x, y, x + 4, y + 14)
off |= set(others)
if stage and standing:      # nothing kept may lie on a standing piece: it would be moved
    lay_s, cat_s = read_layout(standing), Catalog.load()
    bad = sorted({c for e in lay_s.entities.values() for c in lay_s.cells(cat_s, e)} & (off - set(others) - ground))
    if bad: say("kept room over standing pieces:", len(bad), bad[:8])
off |= box(G.WEST - 12, G.NORTH - 12, G.EAST + 12, G.NORTH - 1) | box(G.WEST - 12, G.SOUTH + 1, G.EAST + 12, G.SOUTH + 12)
off |= box(G.WEST - 12, G.NORTH, G.WEST - 1, G.SOUTH) | box(G.EAST + 1, G.NORTH, G.EAST + 12, G.SOUTH)
for px, py in G.PORTS: off |= box(px, py, px + 6, py + 3)   # the bench's ports, each with a pole east of it
# the way on of every lane, south of where it ends (green's second lane among them): kept clear, so a lane can be laid on by
# plan when its next user comes. Others cross it underground
for gr, (item, gx, lanes, *_) in G.GROUPS.items():
    if gr == "gc": lanes = 2 if name == "core_grown" else 1
    off |= box(gx, G.end_row(gr) + 1, gx + lanes - 1, G.SOUTH)
if name != "core_grown": off |= box(85, G.end_row("gc") + 1, 85, G.SOUTH)
force(research="logistics")
d = elaborate(source); t = asks(d)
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
    kept = "+power/kept" + (stage or "")     # a stage grown on a stage: the last one's kept poles keep their keys
    while any(kept in l for l in old): kept += "x"      # ... also when a stage is grown on its own output
    ren = lambda l: l.replace("+power/p", kept)
    keep = [f"fkp 3 {out}", old[1]] + [ren(l) for l in old if l.startswith("e +power/")]
    keep += [ren(l) for l in old if l.startswith("w ") and l.split()[3].startswith("+power/") and l.split()[4].startswith("+power/")]
    open(poles, "w").write("\n".join(keep) + "\n")
    lay = merge(lay, read_layout(poles))
    # every copper wire that stands is kept, those to a design's own poles too: place_poles
    # alone joins poles its own way, and dropped one wire of the standing layout
    pairs = {frozenset((w.a, w.b)) for w in lay.wires if w.colour == "copper"}
    stood = []
    for w in read_layout(standing).wires:
        a, b = (ren(k) for k in (w.a, w.b))
        if w.colour == "copper" and frozenset((a, b)) not in pairs and a in lay.entities and b in lay.entities:
            stood.append(type(w)(w.net, w.colour, a, b))
    lay = lay._replace(wires=tuple(lay.wires) + tuple(stood))
c = place_poles(lay, pole="medium-electric-pole", standing=[k for k, e in lay.entities.items() if e.name.endswith("electric-pole")], keep_off=frozenset(off))
for x in c.findings[:20]: say("  pole", x.code, x.msg[:300])
lay = merge(lay, c.layout)
write_layout(lay, os.path.join(W, out + ".fkp"))
pos = [p for e in lay.entities.values() for p in lay.cells(cat, e)]
say("cells shared with the neighbours:", sorted(set(pos) & set(others))[:10] or "none")
say("pieces on water, cliff or rock:", sorted(set(pos) & ground)[:10] or "none", " west of x 66:", sum(x < G.WEST for x, y in pos))
say("footprint x", min(p[0] for p in pos), max(p[0] for p in pos), "y", min(p[1] for p in pos), max(p[1] for p in pos), "entities", len(lay.entities))
if stage:     # what a growth must show: nothing standing changed, clean ground, what was added
    old, was = read_layout(standing), {}
    at = lambda l, e: (e.name, l.xy(e), l.dir(e) or 0)
    now = {at(lay, e) for e in lay.entities.values()}
    gone = [at(old, e) for e in old.entities.values() if at(old, e) not in now]
    have = {at(old, e) for e in old.entities.values()}
    say("standing pieces", len(old.entities), "changed or gone", len(gone), gone[:8])
    say("pieces added", len(now - have))
    f = check_ground(lay, g)
    say("check_ground", len(f), [x.msg[:150] for x in f[:5]])
    say("cells twice", len(pos) - len(set(pos)))

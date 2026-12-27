"""Compile the core: python3.12 keystone/bench/core_make.py STEP  -> .game/k1/parts/*.fkp (each block and tap by itself, as
its own bench compiles it) and .game/k1/core-STEP.fkp (the links of core.fk), with .game/k1/core-STEP.paste (file x y)."""
import os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "keystone", "bench"))
from fk.api import *
import core_gen as G
step = int(sys.argv[1]); W = os.path.join(ROOT, ".game", "k1"); P = os.path.join(W, "parts"); os.makedirs(P, exist_ok=True)
t0 = time.time()
def say(*a): print(f"[{time.time() - t0:5.0f}s]", *a, flush=True)
force(research="logistics")
FAST = "fast-transport-belt"
def errors(what, d, j):
    say(what, "complete" if j.verdict.complete else j.verdict)
    errs = [x for x in (*d.findings, *j.findings) if not x.warning]
    for x in errs[:30]: say("  ", x.code, x.where, x.msg[:400])
def poles(lay):
    c = place_poles(lay, pole="medium-electric-pole", standing=[k for k, e in lay.entities.items() if e.name.endswith("electric-pole")])
    for x in c.findings[:8]: say("  pole", x.code, x.msg[:200])
    return merge(lay, c.layout)
def build(name, text, tier=None, wires=False, cover=True, keep_off=frozenset(), out=None):
    src = os.path.join(P, name + ".fk"); open(src, "w").write(text)
    d = elaborate(src); t = asks(d)
    eff = Effort(lanes=True, ground=True, **({"tier": tier} if tier else {}))
    r = route(d, standing_layout(d), t, options=Options(effort=Scoped(default=eff), keep_off=keep_off))
    j = judge(d, r.layout, t, routed=r); errors(name, d, j)
    lay = r.layout
    if wires:
        w = place_wires(d, lay)
        for x in w.findings: say("  wire", x.code, x.msg[:200])
        lay = w.layout
    if cover: lay = poles(lay)
    write_layout(lay, out or os.path.join(P, name + ".fkp"))
    return lay
B = os.path.relpath(os.path.join(ROOT, "keystone"), P)
def top(file, mod, par): return f'import {mod} from "{B}/{file}"\nc = {mod}{par} @(0, 0)\n'
KINDS = {"circuits": lambda: build("circuits", top("blocks/circuits.fk", "Circuits", "<n=2>")),
         "red": lambda: build("red", top("blocks/red.fk", "RedCircuits", "<n=2>"), tier=FAST),
         "works": lambda: build("works", top("blocks/works.fk", "Works", ""), tier=FAST),
         "plastic": lambda: build("plastic", top("blocks/oil.fk", "Refinery", "").replace("oil.fk", "plastic.fk").replace("Refinery", "Plastic").replace("c = Plastic", "c = Plastic<n=3>"), wires=True, cover=False),
         "refinery": lambda: build("refinery", top("blocks/oil.fk", "Refinery", "<n=2>"), wires=True, cover=False),
         "science": lambda: build("science", top("blocks/science.fk", "Science", "<n=2>"), tier=FAST),
         "TapE1": lambda: build("TapE1", top("blocks/lanes.fk", "TapE1", ""), cover=False),
         "TapE2": lambda: build("TapE2", top("blocks/lanes.fk", "TapE2", ""), cover=False),
         "TapE4": lambda: build("TapE4", top("blocks/lanes.fk", "TapE4", ""), cover=False),
         "CoreTap": lambda: build("CoreTap", top("core_taps.fk", "CoreTap", ""), cover=False)}
taps, links = G.layout(step)
placed = [(b, at) for b, (kind, at, s) in G.BLOCKS.items() if s <= step] + [(piece, (x, y)) for _, piece, x, y in taps]
cat = Catalog.load()
off = set()
def area(x0, y0, x1, y1): off.update((x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1))
for kind, (x, y) in placed:
    f = os.path.join(P, kind + ".fkp")
    if not os.path.exists(f): KINDS[kind]()
    lay = read_layout(f)
    cells = {(x + c[0], y + c[1]) for e in lay.entities.values() for c in lay.cells(cat, e)}
    ports = {(px - 1, py) for px, py in (G.port_cell(f"{b}.{p}") for b in G.ROWS for p in G.ROWS[b])}
    if cells & ports: say("block pieces on a link's port cell:", kind, x, y, sorted(cells & ports))
    both = cells & off
    if both and not kind.startswith(("Tap", "Core")): say("pieces overlap:", kind, x, y, sorted(both)[:8])
    elif both: say("tap overlaps what is placed:", kind, x, y, sorted(both)[:8])
    off |= cells
# whole boxes of the blocks, and what the bench stands there: lane heads, endless pipes, pack drains, ports over the works
for b, (w, h) in {"circuits": (36, 22), "red": (93, 18), "works": (240, 38), "plastic": (13, 13), "refinery": (71, 21), "science": (62, 36)}.items():
    x, y = G.BLOCKS[b][1]
    if G.BLOCKS[b][2] <= step: area(x, y, x + w - 1, y + h - 1)
area(112, -20, 165, -5)
if step == 1: area(171, 72, 177, 72)
for y in (134, 213, 215): area(171, y, 176, y)
for y in (241, 274): area(171, y, 177, y)
for k in range(6): area(196 + 46 * k, 147, 200 + 46 * k, 151)
src = os.path.join(W, f"core-{step}.fk"); G.write(step, src)
say("routing", len(links), "links")
d = elaborate(src); t = asks(d)
r = route(d, standing_layout(d), t, options=Options(keep_off=frozenset(off), effort=Scoped(default=Effort(lanes=True, ground=True, tier=FAST))))
j = judge(d, r.layout, t, routed=r); errors("links", d, j)
write_layout(r.layout, os.path.join(W, f"core-{step}.fkp"))
open(os.path.join(W, f"core-{step}.paste"), "w").write("".join(f"{os.path.join(P, k + '.fkp')} {x} {y}\n" for k, (x, y) in placed) + f"{os.path.join(W, f'core-{step}.fkp')} 0 0\n")
say(len(r.layout.entities), "link pieces;", len(placed), "parts")

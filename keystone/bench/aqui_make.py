"""Compile one Aquilo block: python3.12 keystone/bench/aqui_make.py NAME  -> .game/mod/aqui-NAME.fkp
The router lays belts, pipes and hands; bench/aqui_heat.py then lays the heat pipe."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "keystone", "bench"))
from fk.api import *
name = sys.argv[1]
# where a block with no tower takes its heat: a pipe at its edge, which the base's warm tower feeds
ROOTS = {"packsm": [(0, 8)], "packs": [(0, 8)], "balance": [(-6, 24)], "lithium": [(-3, 10)], "qp": [(0, 7)]}
# water the bench puts beside a block: nothing is laid there
WATER = {"balance": frozenset((x, y) for x in range(-16, -5) for y in range(-2, 17))}
# (a) the power tower's own heat network: its cells and pipes
APART = {"power": frozenset({(x, y) for x in (9, 10, 11) for y in (14, 15, 16)} | {(x, 14) for x in (6, 7, 8, 12, 13, 14, 15, 16, 17, 18)} | {(8, 15), (12, 15)})}
# cells kept for heat pipe, which the router must cross underground: (row | col, at, from, to)
SPINES = {"qp": [("row", 7, 0, 42), ("col", 3, 7, 26), ("row", 16, 3, 42), ("col", 29, 7, 16)], "balance": [("col", 6, -2, 14)], "power": [("row", 15, -2, 6), ("row", 16, -2, 6), ("col", -6, 5, 21)],
          "packsm": [("row", 4, 3, 30), ("row", 12, 3, 30), ("col", 3, 4, 12)], "packs": [("row", 4, 3, 44), ("row", 12, 3, 44), ("col", 3, 4, 12)]}
force(research="logistics")
os.makedirs(os.path.join(ROOT, ".game", "mod"), exist_ok=True)
src = os.path.join(ROOT, ".game", "mod", f"aqui-top-{name}.fk")
module = {"packsm": "PacksM", "power": "Power", "balance": "Balance", "lithium": "Lithium", "packs": "Packs", "qp": "Processors"}[name]
open(src, "w").write(f'import {module} from "../../keystone/blocks/aqui_{name}.fk"\nb = {module} @(0, 0)\n')
import aqui_heat
spine = set()
for ax, at, a0, a1 in SPINES.get(name, ()):
    spine |= {(k, at) if ax == "row" else (at, k) for k in range(a0, a1 + 1)}
d = elaborate(src); t = asks(d)
for x in d.findings: print("  elab", x.code, x.msg[:200])
out = os.path.join(ROOT, ".game", "mod", f"aqui-{name}.fkp")
def attempt(keep):
    r = route(d, standing_layout(d), t, options=Options(effort=Scoped(Effort(ground=True, lanes=True)), keep_off=frozenset(keep) | WATER.get(name, frozenset())))
    j = judge(d, r.layout, t, routed=r)
    write_layout(r.layout, out)
    ents = aqui_heat.read(out)
    pipes, left = aqui_heat.cover(ents, ROOTS.get(name, ()), bounds=BOX, extra=WATER.get(name, frozenset()), apart=APART.get(name, frozenset()))
    return r, j, ents, pipes, left
spine |= set(ROOTS.get(name, ()))
keep, spine_all = set(spine), set(spine)
import re
m = re.search(r"^module \w+ box \((-?\d+), (-?\d+)\) \((-?\d+), (-?\d+)\)", open(os.path.join(ROOT, "keystone", "blocks", f"aqui_{name}.fk")).read(), re.M)
BOX = (int(m[1]), int(m[3]), int(m[2]), int(m[4]))          # heat pipe stays in the block: what the bench or a neighbour stands outside it is theirs
best = None
rnd = __import__('random').Random(1)
for turn in range(int(os.environ.get('TURNS', '60'))):
    r, j, ents, pipes, left = attempt(keep)
    errs = [x for x in j.findings if not x.warning and x.code != "unchecked"]
    score = (len(errs), len(left), len(pipes))
    if best is None or score < best[0]: best = (score, r, j, ents, pipes, left, set(spine_all))
    if not errs and not left: break
    if errs or turn % 8 == 7:      # a reservation shut a net out, or we have wandered: back to the best
        keep, spine_all = set(best[6]), set(best[6])
    # reserve a way for heat: from beside the first things left cold, straight to the nearest cell kept for heat
    machines = {c for _, n, cs, *_ in ents for c in cs if n not in ("transport-belt", "underground-belt", "pipe", "pipe-to-ground") and "inserter" not in n}
    k = 0
    for key, n, at in left[turn % 3:]:
        cs = next(e[2] for e in ents if e[0] == key)
        ways = []
        for c in cs:
            for side in aqui_heat.near(c):
                if side in machines or side in cs: continue
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    line, q = [], side
                    for _ in range(20):
                        if q in spine_all: ways.append((len(line), line)); break
                        if q in machines: break
                        line.append(q); q = (q[0] + dx, q[1] + dy)
        if ways:
            line = min(ways)[1][:]
            keep |= set(line); spine_all |= set(line); k += 1
        if k >= 2: break
    if not k:                                        # no straight way: keep a short line somewhere near and see
        if not left: keep, spine_all = set(spine), set(spine); continue
        key, n, at = rnd.choice(left)
        x, y = at[0] + rnd.randint(-3, 3), at[1] + rnd.randint(-3, 3)
        dx, dy = rnd.choice(((1, 0), (0, 1)))
        line = [(x + dx * i, y + dy * i) for i in range(rnd.randint(2, 6))]
        line = [c for c in line if c not in machines]
        keep |= set(line); spine_all |= set(line)
score, r, j, ents, pipes, left, spine_all = best
write_layout(r.layout, out)
for x in j.findings:
    if not x.warning: print("   ERR", x.code, x.where, x.msg[:250])
w = place_wires(d, r.layout)
for x in w.findings: print("  wire", x.code, x.msg[:200])
write_layout(w.layout, out)
ents = aqui_heat.read(out)
pole, copper, unpowered = aqui_heat.poles(ents, pipes)
text = open(out).read().rstrip("\n").split("\n")
at = next(i for i, l in enumerate(text) if l.startswith("e "))
at = min([at] + [i for i, l in enumerate(text) if l.startswith(("net ", "w "))])
text[at:at] = ["inst heat literal origin 0,0 rot 0", "inst pole literal origin 0,0 rot 0"]
text += [f"e heat/{i} heat-pipe {x},{y}" for i, (x, y) in enumerate(sorted(pipes))]
text += [f"e pole/{i} medium-electric-pole {x},{y}" for i, (x, y) in enumerate(pole)]
text += [f"w 0 copper pole/{pole.index(a)} pole/{pole.index(b)}" for a, b in copper]
open(out, "w").write("\n".join(text) + "\n")
read_layout(out)
print(" ", len(pole), "poles, unpowered", unpowered[:5])
print(name, "complete" if j.verdict.complete else j.verdict, len(r.layout.entities), "pieces,", len(pipes), "heat pipe,", sum(aqui_heat.HEAT.get(n, 0) for _, n, *_ in ents) / 1000, "MW heat, unwarmed", len(left), left[:6], "after", turn + 1, "routings")
if "-p" in sys.argv: aqui_heat.draw(ents, pipes)

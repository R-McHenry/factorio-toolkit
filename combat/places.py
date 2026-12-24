"""Where a wall fails: a closed ring attacked on a side and on a corner, a wall whose end stands open, and a gap for a belt or a train. places.py STAGE"""
import sys
from bench import *
from designs import design, ring

def go(cases, name):
    rows = run(cases, say=False); save(rows, name); return rows

def rings(stage, sizes, seeds=(1, 2, 3)):
    cs = []
    for corner in ("", "flame", "flame2", "guns"):
        d = ring(corner=corner)
        for n in sizes:
            for where, start in (("side", (0, -100)), ("corner", (-78, -78))):
                cs += [case((d[0] + " at the " + where, d[1]), n, STAGES[stage]["evo"], stage, seed=s, land=(260, 260), len=130, start=start, goal=(0, 0)) for s in seeds]
    return cs

def ends(stage, sizes, seeds=(1, 2, 3)):
    """A wall of 64 on land of 160: straight at it, at its end, and from the side behind it; and gaps in a wall."""
    f, g = (lambda p: ("flame", p)), (lambda p: ("gun", p))
    d = design("solid:1", 2, (f(8), g(4)))
    cs = []
    for n in sizes:
        for what, start in (("open ends, straight on", (0, -80)), ("open ends, at the end", (40, -80)), ("open ends, from the side", (75, 20))):
            cs += [case((what, d[1]), n, STAGES[stage]["evo"], stage, seed=s, land=(200, 180), start=start, goal=(0, 24)) for s in seeds]
        for gap in (2, 6, 12):
            ents = [e for e in d[1] if not (e[0] == "stone-wall" and abs(e[1]) < gap / 2)]
            cs += [case((f"a gap of {gap} in the stone", ents), n, STAGES[stage]["evo"], stage, seed=s) for s in seeds]
            hole = [e for e in d[1] if not abs(e[1]) < gap / 2 + 1]
            cs += [case((f"a gap of {gap} in stone and turrets", hole), n, STAGES[stage]["evo"], stage, seed=s) for s in seeds]
    return cs

if __name__ == "__main__":
    for stage in sys.argv[1:]:
        sizes = {"black": (100, 200, 400, 800), "blue": (100, 200, 400), "yellow": (50, 100, 200)}[stage]
        for f in (rings, ends):
            t = time.time(); rows = go(f(stage, sizes), "places"); print(stage, f"{time.time() - t:.0f} s"); show(rows); sys.stdout.flush()

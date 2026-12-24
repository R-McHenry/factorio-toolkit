"""How far apart things stand: stone to turrets, one row of turrets to the next, mines to stone. distance.py stone|rows|mines STAGE ...

The turrets stay where they are and what is before them moves out, so the way to the base behind is the same in every fight."""
import sys
from bench import *
from designs import SHORT, SIZE, row, wall

def spread(gap, turrets, stone="solid:1", mines=0, minegap=3, w=64, name=None):
    """``turrets``: rows from the front, (kind, pitch, free tiles before it). ``gap``: free tiles from the stone to the first. ``minegap``: free
    tiles between the stone and the nearest row of mines, below 0 inside the stone: -1 the mines begin one tile behind it."""
    out, y = [], 0
    for kind, pitch, before in turrets:
        y += before; out += row(SHORT[kind], y, w, pitch); y += SIZE[SHORT[kind]][1]
    ws, deep = wall(stone, w)
    out += [[n, x, yy - gap - deep, d] for n, x, yy, d in ws]
    front = -gap - deep
    for r in range(mines):
        yy = front - minegap - 1 - 2 * r if minegap >= 0 else front + deep - minegap - 1 + 2 * r
        out += row("land-mine", yy, w, 2, r % 2)
    label = f"{stone} gap{gap} " + " ".join(f"{k}/{p}" + (f"@{b}" if b else "") for k, p, b in turrets) + (f" mines{mines}@{minegap}" if mines else "")
    return name or label, out

FG, FL = (("flame", 8, 0), ("gun", 4, 0)), (("flame", 8, 0), ("laser", 4, 0))
SETS = {
 "stone": [spread(g, t, s) for t, s in ((FG, "solid:1"), (FL, "solid:1"), (FG, "solid:2")) for g in (0, 2, 4, 6, 8, 10, 12, 14, 16, 18, 21, 25)],
 "rows": [spread(g, (("flame", 8, 0), (k, 4, b))) for k in ("gun", "laser") for g in (6, 12) for b in (0, 3, 6, 10)]
       + [spread(g, ((k, 4, 0), ("flame", 8, b))) for k in ("gun", "laser") for g in (6, 12, 15) for b in (0, 4)],
 "mines": [spread(g, FG, mines=4, minegap=m) for g in (6, 12) for m in (-1, -3, 0, 3, 6, 10, 15)],
}
f, g, l = (lambda p, b=0: ("flame", p, b)), (lambda p, b=0: ("gun", p, b)), (lambda p, b=0: ("laser", p, b))
SETS["cheap"] = ([spread(15, t, s) for s in ("solid:1", "solid:2", "solid:3") for t in ((f(8),), (f(12),), (f(16),), (f(16), g(8)), (f(12), g(8)))]
                 + [spread(15, (f(8), g(4)), s) for s in ("broken:2,6,2", "stagger:1,5,3", "teeth:3")])
SETS["guns"] = [spread(gap, t, s) for s in ("solid:1", "solid:2") for t in ((g(4),), (g(2),), (l(4),)) for gap in (2, 6, 10, 14, 16)]
SIZES = {"blue": (400, 800), "yellow": (200, 400, 800), "green": (400, 800), "black": (200, 400, 800)}

if __name__ == "__main__":
    for st in sys.argv[2:]:
        t = time.time()
        for n in SIZES[st]:
            rows = run([case(d, n, STAGES[st]["evo"], st, seed=s, len=130) for d in SETS[sys.argv[1]] if st in ("blue", "yellow") or "laser" not in d[0] for s in (1, 2, 3)], say=False)
            save([{**r, "screen": sys.argv[1]} for r in rows], "distance")
        print(st, n, f"{time.time() - t:.0f} s", flush=True)

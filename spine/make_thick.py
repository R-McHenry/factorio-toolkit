"""The ring's second stands where most comes: along the far copper's north and east, between the stands of make_lasers.py, for thirteen nests lie a hundred cells north of that corner
and four lasers to every 26 cells went by the forty an hour there. And the uranium's south and west: the ring looked for its southern stands outside the mines and found none, the west
had not even mines, and at fourteen hours what nests beyond both ate the centrifuges."""
from base import *
from make_guard import ROWS
from make_lantern import ent
from make_all import ORDER
from lines import stood
import make_lasers as L
SIDES = [(*r, 26, 1 if r[1][0] > r[0][0] else -1) for r in ROWS if r[0][0] >= 400 and r[1][1] <= -28 and r[0][1] <= -72]      # from, to, a stand every so many cells, which way is in
SIDES += [((412, 136), (500, 136), 13, -1), ((404, 34), (404, 134), 17, 1)]
MINED = [((404, 34), (404, 134), 1)]
L.bad |= Stands([n for n in ORDER if n not in ("thick", "lantern", "swallow")]).cells

if __name__ == "__main__":
    taken, turrets, poles = set(), [], []
    mines = [(x0 + inward * 2 * (i // 2 % 2), y0 + i) for (x0, y0), (x1, y1), inward in MINED for i in range(0, y1 - y0 + 1, 2)]
    mines = [p for p in mines if p not in L.bad and L.near(*p)]
    taken |= set(mines)
    for (x0, y0), (x1, y1), each, sign in SIDES:
        along = x1 > x0
        inward = sign * L.IN
        n = max(x1 - x0, y1 - y0)
        for i in range(0, n + 1, each):                # the ring's own stand at 13, 39, ...
            x, y = (x0 + i, y0 + inward) if along else (x0 + inward, y0 + i)
            got = L.room(x, y, 3, taken) or L.room(x, y, 2, taken)
            if not got:
                print("  no stand at", (x, y))
                continue
            p, ts = got
            poles.append(p); turrets += ts
            for q in (p, *ts):
                taken |= L.box2(*q)
    ent("thick", [f"laser-turret {x},{y}" for x, y in turrets] + [f"land-mine {x},{y}" for x, y in mines])
    print(len(turrets), "lasers,", len(poles), "poles")
    d, lay = district("thick", box=(395, -185, 585, 140), edit=lambda d, lay: (d, stood(lay, poles)))
    own = lambda k: not k.startswith("+stands") and lay.entities[k].name != "medium-electric-pole"      # those the wires added: they tied one corner to the other, over ground no port reaches
    ring = {k for k in lay.entities if own(k)}
    tied = {k for w in lay.wires if w.a in ring or w.b in ring for k in (w.a, w.b) if lay.entities[k].name != "substation"}
    out = os.path.join(OUT, "thick.fkp")
    write_layout(lay.with_entities(remove=[k for k in lay.entities if k not in ring | tied]), out)
    rest = split(read_layout(out), (380, 0, 585, 140), os.path.join(OUT, "thick_south.fkp"))       # apart, for a box round both takes in ground nobody has seen
    write_layout(rest, out)
    for n in ("thick", "thick_south"):
        q = read_layout(os.path.join(OUT, n + ".fkp"))
        print(f"  {n}: {len(q.entities)} pieces, joined to no standing pole:", islands(q))

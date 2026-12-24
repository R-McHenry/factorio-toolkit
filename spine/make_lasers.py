"""The ring of lasers: stands of a big pole with laser turrets against its sides, seven cells inside the mines (make_guard.py), a stand every 26 cells. They want
no magazines, only the lasting power (nuclear.fk), and they hold the fence when the spider has gone to other worlds. A row's poles are one line; where a line
has no standing pole in reach, poles go on from its nearest stand to the nearest of the base. One file a side, as the mines."""
import math
from base import *
from lines import stood
from make_guard import ROWS, PORTS, FAR
from make_lantern import ent
from make_all import ORDER
IN, EACH, WIRE = 7, 26, 29
SIDES = ((0, -1), (0, 2), (-1, 0), (2, 0))              # a turret's origin beside a pole's: 2x2 both, so its cells touch the pole's and lie in its reach
stand = Stands([n for n in ORDER if n not in ("lasers", "thick", "outpost", "lantern", "swallow")])
bad = stand.cells | HARD | SOFT | frozenset(FAR.blocking()) | frozenset(FAR.cliffs)
for f in ("beacons",):
    bad |= cells(read_layout(os.path.join(OUT, f + ".fkp")))
ports = list(dict.fromkeys(list(stand.ports) + PORTS))
near = lambda x, y: any(px - 53 <= x < px + 53 and py - 53 <= y < py + 53 for px, py in ports)
box2 = lambda x, y: rect(x - 1, y - 1, x, y)
OFF = ((0, -2), (0, 2), (-2, 0), (2, 0))
apart = lambda a, b: math.hypot(a[0] - b[0], a[1] - b[1])


def room(x, y, want, taken):
    """the nearest spot to (x, y) with a pole's ground free and `want` turrets' beside it"""
    for _, a, b in sorted((abs(i) + abs(j), x + i, y + j) for i in range(-7, 8) for j in range(-7, 8)):
        if box2(a, b) & (bad | taken) or not near(a, b):
            continue
        got = [(a + i, b + j) for i, j in OFF if not box2(a + i, b + j) & (bad | taken)]
        if len(got) >= want:
            return (a, b), got[:want]


def on(a, b, taken):
    """poles from a to b, no further apart than a wire, on free ground; none if there is no way"""
    out = []
    while apart(a, b) > WIRE:
        best = min(((apart((x, y), b), x, y) for x in range(a[0] - WIRE, a[0] + WIRE + 1) for y in range(a[1] - WIRE, a[1] + WIRE + 1)
                    if apart((x, y), a) <= WIRE and near(x, y) and not box2(x, y) & (bad | taken)), default=None)
        if best is None or best[0] >= apart(a, b) - 1:
            return None
        a = best[1:]
        out.append(a); taken |= box2(*a)
    return out


if __name__ == "__main__":
    standing = [tuple(lay.xy(e)) for n in ORDER if n not in ("lasers", "thick", "outpost", "lantern", "swallow") for f in files(n) for lay in [read_layout(f)]
                for e in lay.entities.values() if e.name == "big-electric-pole"]
    taken, turrets, spots, lines = set(), [], [], []
    for (x0, y0), (x1, y1) in ROWS:
        along = x1 > x0
        n = max(x1 - x0, y1 - y0)
        inward = IN if (y0 < 200 if along else x0 < 200) else -IN
        line = []
        for i in range(min(EACH // 2, n // 2), n + 1, EACH):
            x, y = (x0 + i, y0 + inward) if along else (x0 + inward, y0 + i)
            got = room(x, y, 3, taken) or room(x, y, 2, taken)
            if got:
                p, ts = got
                line.append(p); turrets += ts
                for q in [p, *ts]:
                    taken |= box2(*q)
            else:
                print("  no stand at", (x, y))
        lines.append(line)
    # one grid: every stand that no wire ties to the base yet gets poles to the nearest that has it
    tied, loose = list(standing), [p for l in lines for p in l]
    spots = list(loose)
    while loose:
        d, p, q = min((apart(p, q), p, q) for p in loose for q in tied)
        way = on(p, q, taken) if d > WIRE else []
        if way is None:
            print("  no way for a wire from", p, "to", q); loose.remove(p); continue
        spots += way; tied += [p, *way]; loose.remove(p)
    ent("lasers", [f"laser-turret {x},{y}" for x, y in turrets])
    print(len(turrets), "lasers,", len(spots), "poles")
    d, lay = district("lasers", box=(-110, -200, 600, 350), edit=lambda d, lay: (d, stood(lay, spots)))
    # of all the poles that stand in so wide a box, only those the ring hangs on
    ring = {k for k in lay.entities if not k.startswith("+stands")}
    tied = {k for w in lay.wires if w.a in ring or w.b in ring for k in (w.a, w.b) if lay.entities[k].name != "substation"}      # that one stands turned
    ring_ = lay.with_entities(remove=[k for k in lay.entities if k not in ring | tied])
    # the far fields' stands in a file of their own: one box round all of it takes in the south-east, which nobody has seen, and a paste is refused for one such chunk
    whole = os.path.join(OUT, "lasers.fkp")
    write_layout(ring_, whole)                       # writing joins the poles its wires left out
    rest = split(read_layout(whole), (300, -200, 600, 100), os.path.join(OUT, "lasers_far.fkp"))
    # both files keep the standing poles they hang on; two at the far fields' far side, in the ring's, drew its box over that corner again
    far = [k for k, e in rest.entities.items() if k.startswith("+stands") and rest.xy(e)[0] >= 480]
    write_layout(rest.with_entities(remove=far), whole)
    for n in ("lasers_far", "lasers"):
        q = read_layout(os.path.join(OUT, n + ".fkp"))
        print(f"  {n}: {len(q.entities)} pieces, joined to no standing pole:", islands(q))

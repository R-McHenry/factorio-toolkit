"""What goes beside a long line: the net's way read back off the routed layout, and the big poles along it."""
import dataclasses
from fk.api import Catalog

CAT = Catalog.load()

D = {"N": (0, -1), "E": (1, 0), "S": (0, 1), "W": (-1, 0)}


def way(lay, cell):
    """The cells of the belt that starts at `cell`, in order, till it ends: [(cell, direction, belt | in | out)]. At a splitter it goes straight
    on if a belt does, else on by the other half."""
    at = {}
    for e in lay.entities.values():
        if e.name.endswith("splitter"):
            half = sorted(tuple(c) for c in lay.cells(CAT, e))
            for c, o in (half, half[::-1]):
                at[c] = ("NESW"[lay.dir(e) // 4], "belt", o)
        elif e.name.endswith("belt"):
            at[tuple(lay.xy(e))] = ("NESW"[lay.dir(e) // 4], e.attr("ug") or "belt", e.name)
    out, seen = [], set()
    while cell in at and cell not in seen:
        d, kind, name = at[cell]
        seen.add(cell)
        out.append((cell, d, kind))
        dx, dy = D[d]
        n = (cell[0] + dx, cell[1] + dy)
        if isinstance(name, tuple) and n not in at:
            n = (name[0] + dx, name[1] + dy)
        if kind == "in":
            n = next((q for r in range(1, 12) for q in [(cell[0] + dx * r, cell[1] + dy * r)] if at.get(q, ("", "", ""))[1] == "out" and at[q][0] == d and at[q][2] == name), None)
        cell = n
    return out


def stood(lay, spots, kind="big-electric-pole"):
    """`lay` with poles on these spots, as the cover of poles would have placed them."""
    lay = lay.with_entities(add=[lay.entity(f"+power/b{x}_{y}", kind, x, y) for x, y in spots])
    return dataclasses.replace(lay, covers=tuple(dict.fromkeys(tuple(lay.covers) + ("power",))))


def poles(way, bad, each=28, kind="big-electric-pole", ports=()):
    """Big poles (2x2, wires 32 long) along a trail, each on free ground beside it, as far on as the last one's wire goes.
    Each of `ports` gets one that touches it: the robots of the port before can set it, where a pole further on could only be
    set by the port that waits for its power."""
    cells, out, last, i = {c for c, _, _ in way}, [], None, 0
    stops = sorted((min(range(len(way)), key=lambda j: abs(way[j][0][0] - p[0]) + abs(way[j][0][1] - p[1])), p) for p in ports)

    def free(x, y):
        return not {(x, y), (x - 1, y), (x, y - 1), (x - 1, y - 1)} & (bad | cells) and (last is None or (x - last[0]) ** 2 + (y - last[1]) ** 2 <= 31 ** 2)

    def room(c):
        for _, x, y in sorted(((abs(x) + abs(y), c[0] + x, c[1] + y) for x in range(-6, 7) for y in range(-6, 7))):
            if free(x, y):
                return x, y

    def beside(p):
        near = stops[1][1] if len(stops) > 1 else way[-1][0]                 # the port before it, whose robots set this pole
        for _, _, x, y in sorted((max(abs(p[0] + x - near[0]), abs(p[1] + y - near[1])), abs(x) + abs(y), p[0] + x, p[1] + y)
                                 for x in range(-3, 4) for y in range(-3, 4) if max(abs(x), abs(y)) == 3):
            if free(x, y):
                return x, y
    while i < len(way):
        if stops and (last is None or max(abs(stops[0][1][0] - last[0]), abs(stops[0][1][1] - last[1])) <= each):
            p = beside(stops[0][1])
            if p:
                out.append(p)
                last, i = p, max(i, stops.pop(0)[0] + 1)
                continue
        end = max(i + 1, stops[0][0]) if stops else len(way)
        ahead = [j for j in range(i, end) if last is None or max(abs(way[j][0][0] - last[0]), abs(way[j][0][1] - last[1])) <= each]
        for j in ([0] if last is None else sorted(ahead, reverse=True)):
            p = room(way[j][0])
            if p:
                out.append(p)
                last, i = p, j + 1
                break
        else:
            raise SystemExit(f"no room for a pole near {way[i][0]}")
    return out

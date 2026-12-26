"""From Spine (spine/trail.py). Long lines over open ground, laid cell by cell: a belt (with undergrounds where a cliff or something standing is in the
way) and the big poles beside it. A district's router looks at a box; these run hundreds of cells."""
import heapq

D = [(1, 0), (0, 1), (-1, 0), (0, -1)]
SIDE = "ESWN"


def trail(a, b, bad, start=None, end=None, reach=5, bend=3, wet=frozenset()):
    """The cheapest way from cell a to cell b as [(cell, direction, kind)], kind belt | in | out. `start`: the first
    cell's direction (E S W N), `end`: the last one's. `reach`: the underground belt's; it joins under a cliff, not under
    lava or empty space (`wet`)."""
    near = lambda c: abs(c[0] - b[0]) + abs(c[1] - b[1])
    first = [SIDE.index(start)] if start else range(4)
    x0, x1, y0, y1 = min(a[0], b[0]) - 80, max(a[0], b[0]) + 80, min(a[1], b[1]) - 80, max(a[1], b[1]) + 80
    q, best, back = [], {}, {}
    for i in first:
        best[a, i] = 0
        heapq.heappush(q, (near(a), 0, a, i))
    done = set()
    while q:
        _, g, c, d = heapq.heappop(q)
        if (c, d) in done:
            continue
        done.add((c, d))
        if c == b and (end is None or SIDE[d] == end):
            break
        dx, dy = D[d]
        n = (c[0] + dx, c[1] + dy)          # the belt at c runs on to n; n may turn
        steps = []
        if n not in bad and x0 <= n[0] <= x1 and y0 <= n[1] <= y1:
            steps = [((n, i), g + 1 + (bend if i != d else 0)) for i in range(4) if (i + 2) % 4 != d]
            for r in range(2, reach + 1):       # an entrance on n, its exit r further, and the cell after it
                m = (n[0] + dx * r, n[1] + dy * r)
                if m in wet:
                    break
                if m not in bad:
                    steps.append(((m, d), g + 1 + r + 4))
        for s, w in steps:
            if w < best.get(s, 1e9):
                best[s] = w
                back[s] = (c, d)
                heapq.heappush(q, (w + near(s[0]), w, *s))
    else:
        raise SystemExit(f"no way from {a} to {b}")
    s, way = (c, d), []
    while s:
        way.append(s)
        s = back.get(s)
    way.reverse()
    out = []
    for i, (c, d) in enumerate(way):
        if i and abs(c[0] - way[i - 1][0][0]) + abs(c[1] - way[i - 1][0][1]) > 1:
            p = way[i - 1][0]
            out.append(((p[0] + D[d][0], p[1] + D[d][1]), SIDE[d], "in"))
            out.append((c, SIDE[d], "out"))
        else:
            out.append((c, SIDE[d], "belt"))
    return out


def belts(way, belt="transport-belt"):
    """The entity lines of a trail."""
    under = belt.replace("transport", "underground")
    return [f"{belt} {x},{y} {d}" if k == "belt" else f"{under} {x},{y} {d} ug={k}" for (x, y), d, k in way]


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

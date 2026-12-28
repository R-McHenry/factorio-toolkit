"""Heat pipe for a compiled Aquilo layout: python3.12 keystone/bench/aqui_heat.py IN.fkp [OUT.fkp] [seed x,y ...] [-p]
A heat pipe warms what touches it, corners included (measured: one tile of gap leaves a thing frozen). The pipe is grown
greedily over free cells from the heating towers (or the seed cells), always to the cell that warms most for its distance,
till everything that freezes is warmed; what cannot be reached is named. -p prints the block as text."""
import sys, re
from collections import deque
HEAT = {"transport-belt": 10, "underground-belt": 50, "splitter": 40, "inserter": 30, "fast-inserter": 30, "long-handed-inserter": 50,
        "bulk-inserter": 50, "pipe": 1, "pipe-to-ground": 150, "pump": 30, "storage-tank": 100, "chemical-plant": 100,
        "cryogenic-plant": 100, "electromagnetic-plant": 100, "electric-furnace": 100, "assembling-machine-2": 100, "recycler": 100,
        "roboport": 300, "rocket-silo": 300, "pumpjack": 50, "steam-turbine": 50, "arithmetic-combinator": 50, "decider-combinator": 50}
SIZE = {"chemical-plant": (3, 3), "heating-tower": (3, 3), "assembling-machine-2": (3, 3), "electric-furnace": (3, 3), "storage-tank": (3, 3),
        "solar-panel": (3, 3), "cryogenic-plant": (5, 5), "electromagnetic-plant": (4, 4), "pumpjack": (3, 3), "steam-turbine": (3, 5),
        "heat-exchanger": (3, 2), "splitter": (2, 1), "pump": (1, 2), "accumulator": (2, 2), "substation": (2, 2), "roboport": (4, 4),
        "recycler": (2, 4), "decider-combinator": (1, 2), "arithmetic-combinator": (1, 2), "rocket-silo": (9, 9), "offshore-pump": (1, 1)}
TURN = {"N": 0, "E": 1, "S": 2, "W": 3}
def cells(name, x, y, d):
    w, h = SIZE.get(name, (1, 1)); r = TURN[d]
    if r % 2: w, h = h, w
    def span(c, n, hi):      # an even side lies below the origin, but for a turn that mirrors it (measured by pasting)
        if n % 2: return range(c - n // 2, c + n // 2 + 1)
        return range(c, c + n) if hi else range(c - n // 2, c + n // 2)
    if name == "recycler" and r == 2: return [(i, j) for i in (x, x + 1) for j in range(y - 1, y + 3)]
    hix = name == "splitter" and r == 2 or name == "pump" and r == 1
    return [(i, j) for i in span(x, w, hix) for j in span(y, h, False)]
def read(path):
    ents = []
    for line in open(path):
        if not line.startswith("e "): continue
        p = line.split(); name = p[2]; x, y = map(int, p[3].split(","))
        d = p[4] if len(p) > 4 and p[4] in TURN else "N"
        ents.append((p[1], name, cells(name, x, y, d), d, line))
    return ents
def near(c): return ((c[0] + i, c[1] + j) for i in (-1, 0, 1) for j in (-1, 0, 1))
def cover(ents, seeds=(), bounds=None, extra=frozenset(), apart=frozenset()):
    # apart: cells of a heat network of its own (the power tower's): what it touches is warm, the pipe grown here never joins it
    used = {}
    for k, n, cs, d, _ in ents:
        for c in cs: used[c] = n
    xs, ys = [c[0] for c in used], [c[1] for c in used]
    x0, x1, y0, y1 = bounds or (min(xs) - 3, max(xs) + 3, min(ys) - 3, max(ys) + 3)
    ring = {(x + i, y + j) for x, y in apart for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))}
    free = lambda c: x0 <= c[0] <= x1 and y0 <= c[1] <= y1 and c not in used and c not in extra and c not in ring
    source = {c for c, n in used.items() if n in ("heating-tower", "heat-pipe")}
    for s in seeds: source.add(s)
    want = {}
    for i, (k, n, cs, d, _) in enumerate(ents):
        if HEAT.get(n): want[i] = {c for a in cs for c in near(a)}
    touching = {}
    for i, z in want.items():
        for c in z: touching.setdefault(c, set()).add(i)
    left = {i for i, z in want.items() if not z & source}
    pipes = set(s for s in seeds if free(s))
    while left:
        dist = {c: (0, None) for c in source if c not in apart and used.get(c) != "heating-tower"}
        q = deque(dist)
        while q:
            c = q.popleft()
            for n in ((c[0] + 1, c[1]), (c[0] - 1, c[1]), (c[0], c[1] + 1), (c[0], c[1] - 1)):
                if n not in dist and free(n): dist[n] = (dist[c][0] + 1, c); q.append(n)
        best = None
        for c, (d, _) in dist.items():
            if d and c in touching:
                got = len(touching[c] & left)
                if got:
                    score = (got / (d + 0.5), got, -d, c)
                    if best is None or score > best: best = score
        if best is None: break
        c = best[3]
        while c is not None and c not in source:
            pipes.add(c); source.add(c); left -= touching.get(c, set()); c = dist[c][1]
    return pipes, [(ents[i][0], ents[i][1], ents[i][2][0]) for i in sorted(left)]
def draw(ents, pipes):
    ch = {"transport-belt": None, "pipe": "+", "pipe-to-ground": "U", "cryogenic-plant": "C", "chemical-plant": "H", "electromagnetic-plant": "M",
          "heating-tower": "T", "heat-exchanger": "X", "steam-turbine": "R", "storage-tank": "K", "splitter": "Y", "medium-electric-pole": "P",
          "solar-panel": "s", "accumulator": "a", "electric-furnace": "F", "assembling-machine-2": "A", "offshore-pump": "O", "recycler": "Z"}
    g = {}
    for k, n, cs, d, line in ents:
        for c in cs:
            if n == "transport-belt": g[c] = {"N": "^", "E": ">", "S": "v", "W": "<"}[d]
            elif n == "underground-belt": g[c] = "n" if "ug=in" in line else "u"
            elif "inserter" in n: g[c] = "i" if "long" not in n else "l"
            else: g[c] = ch.get(n, "?")
    for c in pipes: g[c] = "="
    xs, ys = [c[0] for c in g], [c[1] for c in g]
    for y in range(min(ys), max(ys) + 1):
        print(f"{y:4} " + "".join(g.get((x, y), ".") for x in range(min(xs), max(xs) + 1)))
if __name__ == "__main__":
    a = [w for w in sys.argv[1:] if w != "-p"]
    ents = read(a[0]); seeds = [tuple(map(int, w.split(","))) for w in a[2:]]
    pipes, left = cover(ents, seeds)
    total = sum(HEAT.get(n, 0) for _, n, *_ in ents)
    print(f"{len(pipes)} heat pipe, {total/1000:.2f} MW drawn, unwarmed: {left[:12]}{' ...' if len(left) > 12 else ''} ({len(left)})")
    if "-p" in sys.argv: draw(ents, pipes)
    if len(a) > 1:
        text = open(a[0]).read().rstrip("\n").split("\n")
        text += [f"e heat/{i} heat-pipe {x},{y}" for i, (x, y) in enumerate(sorted(pipes))]
        open(a[1], "w").write("\n".join(text) + "\n")

ELECTRIC = ("inserter", "fast-inserter", "long-handed-inserter", "bulk-inserter", "pump", "chemical-plant", "cryogenic-plant", "electromagnetic-plant",
            "electric-furnace", "assembling-machine-2", "recycler", "roboport", "rocket-silo", "pumpjack", "steam-turbine", "solar-panel",
            "accumulator", "offshore-pump", "arithmetic-combinator", "decider-combinator")
def poles(ents, used_extra=frozenset()):
    """Medium poles (supply 7 x 7, wire 9) over everything electric, joined into one net: cells and copper wires."""
    import math
    used = {c for _, n, cs, *_ in ents for c in cs} | set(used_extra)
    need = {i for i, (_, n, cs, *_) in enumerate(ents) if n in ELECTRIC}
    covers = {}
    for i in need:
        for x, y in ents[i][2]:
            for dx in range(-3, 4):
                for dy in range(-3, 4):
                    if (x + dx, y + dy) not in used: covers.setdefault((x + dx, y + dy), set()).add(i)
    chosen, left = [], set(need)
    while left:
        def score(c):
            d = min((math.dist(c, p) for p in chosen), default=0)
            return (len(covers[c] & left) - (0 if d <= 9 else d / 4), -d, c)
        best = max((c for c in covers if covers[c] & left and c not in chosen), key=score, default=None)
        if best is None: break
        chosen.append(best); left -= covers[best]
    wires, inn = [], chosen[:1]
    out = chosen[1:]
    while out:
        d, a, b = min((math.dist(a, b), a, b) for a in inn for b in out)
        if d > 9:                                       # a pole between, on the straight line
            step = [c for c in ((x, y) for x in range(a[0] - 9, a[0] + 10) for y in range(a[1] - 9, a[1] + 10)) if c not in used and c not in chosen and math.dist(a, c) <= 9]
            c = min(step, key=lambda c: math.dist(c, b)); chosen.append(c); wires.append((a, c)); inn.append(c); continue
        wires.append((a, b)); inn.append(b); out.remove(b)
    return chosen, wires, [ents[i][0] for i in left]

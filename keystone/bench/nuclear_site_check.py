"""What the judge does not see across two layouts: python3.12 keystone/bench/nuclear_site_check.py
Of .game/mod/nuclear_site.fkp beside .game/mod/whole2.fkp: every pipe of ours that would touch a standing pipe or fluid box,
and every underground belt or pipe whose partner in the two laid together is not the one it has alone."""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
def read(p):
    out = {}
    for l in open(p).read().split("\n"):
        f = l.split(" ")
        if f[0] == "e":
            x, y = map(int, f[3].split(","))
            d = {"N": 0, "E": 4, "S": 8, "W": 12}.get(next((t for t in f[4:] if t in ("N", "E", "S", "W")), "N"))
            out[(x, y)] = (f[1], f[2], d, next((t[3:] for t in f[4:] if t.startswith("ug=")), None))
    return out
mine, base = read(".game/mod/nuclear_new.fkp"), read(".game/mod/whole2.fkp")
N = ((1, 0), (-1, 0), (0, 1), (0, -1))
STEP = {0: (0, -1), 4: (1, 0), 8: (0, 1), 12: (-1, 0)}
print("pipes of ours beside standing fluid pieces:")
for (x, y), (k, n, d, u) in mine.items():
    if n in ("pipe", "pipe-to-ground", "pump"):
        for dx, dy in N:
            o = base.get((x + dx, y + dy))
            if o and o[1] in ("pipe", "pipe-to-ground", "pump", "chemical-plant", "oil-refinery", "storage-tank", "boiler", "pumpjack", "offshore-pump"):
                print("  ", (x, y), n, "beside", (x + dx, y + dy), o[1], o[0])
def pairs(cells):
    got = {}
    for (x, y), (k, n, d, u) in cells.items():
        if n == "pipe-to-ground":            # its direction is its open end; the tunnel goes the other way
            dx, dy = STEP[(d + 8) % 16]
            for j in range(1, 11):
                o = cells.get((x + dx * j, y + dy * j))
                if o and o[1] == n and o[2] % 8 == d % 8:
                    if o[2] == (d + 8) % 16: got[(x, y)] = (x + dx * j, y + dy * j)
                    break
        elif "underground-belt" in n and u == "in":
            dx, dy = STEP[d]
            for j in range(1, {"underground-belt": 5, "fast-underground-belt": 7, "express-underground-belt": 9}[n] + 1):
                o = cells.get((x + dx * j, y + dy * j))
                if o and o[1] == n and o[2] % 8 == d % 8: got[(x, y)] = (x + dx * j, y + dy * j); break
    return got
alone = {**pairs(mine), **pairs(base)}; both = pairs({**base, **mine})
bad = {k: (alone.get(k), both.get(k)) for k in set(alone) | set(both) if alone.get(k) != both.get(k)}
print("undergrounds that pair otherwise when laid together:", len(bad), list(bad.items())[:8])

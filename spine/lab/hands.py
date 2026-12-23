"""python lab/hands.py [FILE ...] [--bonus N]: machines whose hands carry less than they make or eat at full speed, one item a swing (N more with research).
A row a layout and recipe: how many machines, and what share of their speed the hands allow."""
import sys, collections
sys.path.insert(0, "C:/fk/spine")
from base import *
bonus = int(sys.argv[sys.argv.index("--bonus") + 1]) if "--bonus" in sys.argv else 0
BATCH = ("starter", "beltry", "mall", "mall2", "mall3", "wares", "lantern", "swallow")      # they make a few of each and stand full
names = [a for a in sys.argv[1:] if not a.startswith("-") and not a.isdigit()] or [n for n in order() if n not in BATCH]
D = {0: (0, -1), 4: (1, 0), 8: (0, 1), 12: (-1, 0)}
RATE = {"burner-inserter": 0.6, "inserter": 0.83, "long-handed-inserter": 1.2, "fast-inserter": 2.31, "bulk-inserter": 2.31, "stack-inserter": 2.31}
bad = 0
for f in names:
    p = os.path.join(OUT, f + ".fkp")
    if not os.path.exists(p):
        continue
    l = read_layout(p)
    at, made = {}, {}
    for k, e in l.entities.items():
        r = e.attr("recipe")
        row = CAT.entity(e.name)
        if e.name.endswith("furnace") and not r:
            r = {"steel": "steel-plate"}.get(f, "iron-plate")
        if r and row.get("crafting_speed"):
            need, make = CAT.recipe_rates(r, row["crafting_speed"])
            solid = lambda d: sum(v for i, v in d.items() if not CAT.is_fluid(i))
            made[k] = [r, solid(need), solid(make), 0.0, 0.0, e.name]
            for c in l.cells(CAT, e):
                at[tuple(c)] = k
    for k, e in l.entities.items():
        if e.name in RATE:
            x, y = l.xy(e)
            dx, dy = D[l.dir(e) or 0]
            n = 2 if e.name.startswith("long") else 1
            v = RATE[e.name] * (1 + bonus + (1 if e.name.startswith("bulk") else 0))
            a, b = at.get((x + dx * n, y + dy * n)), at.get((x - dx * n, y - dy * n))
            if a is not None:
                made[a][4] += v
            if b is not None:
                made[b][3] += v
    rows = collections.defaultdict(list)
    for r, need, make, i, o, m in made.values():
        s = min(i / need if need and i else 9, o / make if make and o else 9)
        rows[r, m].append((s, "in" if need and i and i / need == s else "out"))
    for (r, m), v in sorted(rows.items()):
        low = [s for s in v if s[0] < 0.95]
        if low:
            bad += 1
            print(f"{f:18} {m.replace('assembling-machine', 'am'):22} {r:28} {len(low)} of {len(v)} at {min(low)[0]:.0%} ({min(low)[1]})")
print(f"hands: {bad} rows short, one hand holding {1 + bonus}")

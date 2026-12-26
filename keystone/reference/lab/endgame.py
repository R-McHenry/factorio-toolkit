"""The research bill of the ship chosen, and what sizes of factory do with it. python3.12 keystone/lab/endgame.py [bill|sizes]
SHIP is what the ship leans on beyond the way to the edge; WORKS is what the factory needs to be big enough. Change a line and everything follows."""
import math, os, re, sys
from collections import Counter, defaultdict
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."), os.path.dirname(os.path.abspath(__file__))]
from techs import T, closure
EDGE = [n for n in T if n.endswith("solar-system-edge")]
SHIP = {"physical-projectile-damage-6": 6, "weapon-shooting-speed-6": 6, "uranium-ammo": 1}      # the ship without launchers; before it: railgun speed 2, damage 4, speed 4, explosives 4
WORKS = {n: 1 for n in ("nuclear-power", "construction-robotics", "logistic-system", "effect-transmission", "speed-module-2", "productivity-module-2", "automation-3", "bulk-inserter",
         "electric-energy-distribution-2", "logistics-3", "worker-robots-speed-4", "worker-robots-storage-2", "research-speed-6", "biolab", "productivity-module-3", "mining-productivity-2",
         "land-mine", "kovarex-enrichment-process", "elevated-rail")}
def count(n, level):
    u = T[n].unit
    if u["count"]: return u["count"]
    return eval(u["count_formula"].replace("^", "**"), {"L": level})
def items(goals):
    """(name, level, units, seconds a unit, packs) in an order the tree allows"""
    out = []
    for n in closure(list(goals)):
        if T[n].unit is None: continue
        base = T[n].level or 1
        for L in range(base, max(goals.get(n, base), base) + 1): out.append((n, L, count(n, L), T[n].unit["time"], T[n].unit["ingredients"]))
    return out
def bill(rows):
    c = Counter(); s = 0
    for n, L, k, t, ing in rows:
        for p, a in ing.items(): c[p] += a * k
        s += k * t
    return c, s
W = {n: 1 for n in EDGE}
if __name__ == "__main__":
    sets = [("the shortest way", W), ("+ what the ship leans on", {**W, **SHIP}), ("+ what the factory needs", {**W, **SHIP, **WORKS})]
    done = None; cols = []
    for name, g in sets:
        r = items(g); c, s = bill(r); cols.append((name, r, c, s))
        print(f"{name:28} {len(r):4} levels, {sum(x[2] for x in r):7,.0f} units, {s/1e6:5.2f}M lab-seconds")
    packs = sorted(cols[-1][2], key=lambda p: -cols[-1][2][p]); print()
    for p in packs: print(f"{p.replace('-science-pack',''):16}" + "".join(f"{c[p]:12,.0f}" for _, _, c, _ in cols))
    # units by the packs they take, biolabs using half of each pack from the point where they are known
    rows = cols[-1][1]; order = [r[0] for r in rows]
    early = [r for r in rows if len(r[4]) <= 3]; late = [r for r in rows if len(r[4]) > 3]
    bio = set(closure(["biolab"]))
    a = [r for r in late if r[0] in bio]; b = [r for r in late if r[0] not in bio]
    U = lambda x: sum(r[2] for r in x)
    print(f"\nunits of up to three packs {U(early):,.0f}; four or more, before biolabs {U(a):,.0f}; after {U(b):,.0f}")
    print("\nsets/min  hours of research: plain labs / biolabs for the last part (half the packs)   lab-equivalents busy (60 s units)")
    for R in (30, 60, 90, 120, 180, 240):
        plain = (U(early) + U(a) + U(b)) / R / 60; half = (U(early) + U(a) + U(b) / 2) / R / 60
        print(f"{R:6}   {plain:6.1f} / {half:5.1f}      {R:4} before, {2*R:4} after biolabs")

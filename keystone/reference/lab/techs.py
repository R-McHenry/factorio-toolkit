"""The technologies on the way to a goal, in an order the tree allows, and what they cost.
    python3.12 keystone/lab/techs.py [GOAL ...]      (default: the solar system edge)"""
import os, sys
from collections import Counter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from fk.api import technologies

T = technologies()

def closure(goals):
    out, seen = [], set()
    def go(n):
        if n in seen: return
        seen.add(n)
        for p in T[n].prerequisites: go(p)
        out.append(n)
    for g in goals: go(g)
    return out

if __name__ == "__main__":
    goals = sys.argv[1:] or [n for n in T if n.endswith("solar-system-edge")]
    names = closure(goals)
    packs, secs, by_set = Counter(), 0.0, Counter()
    for n in names:
        t = T[n]
        if t.unit is None:
            print(f"{n:45} trigger {t.trigger}"); continue
        u = t.unit
        if u["count"] is None: print(n, "FORMULA", u); continue
        for p, k in u["ingredients"].items(): packs[p] += k * u["count"]
        secs += u["count"] * u["time"]
        short = "+".join(sorted(p.replace("-science-pack", "")[:5] for p in u["ingredients"]))
        by_set[short] += u["count"] * u["time"]
        print(f"{n:45} {u['count']:6} x {u['time']:4.0f}s  {short}")
    print(len(names), "technologies,", sum(T[n].unit is None for n in names), "by trigger")
    for p, k in packs.most_common(): print(f"  {p:32} {k:8.0f}")
    print(f"  lab-seconds {secs:,.0f} = {secs/3600/20:.1f} h for 20 plain labs")
    for s, k in by_set.most_common(): print(f"  {k:10,.0f}  {s}")

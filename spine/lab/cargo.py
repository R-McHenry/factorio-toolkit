"""What a set of layouts takes, in launches: python lab/cargo.py FILE... (lift by weight, from the game)"""
import sys, os, subprocess, json, re
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import *
ITEM = {"curved-rail-a": "rail"}
def lift(names):
    lua = "for _,n in ipairs{%s} do local p=prototypes.item[n] if p then rcon.print(n..' '..math.floor(1000000/p.weight)) end end" % ",".join(f"'{n}'" for n in names)
    p = os.path.join(os.environ["TEMP"], "lift.lua"); open(p, "w").write(lua)
    r = subprocess.run([sys.executable, "-m", "fk", "game", "--file", p, "--sim", "--folder", r"C:\fk\.game\spine-lab"], capture_output=True, text=True, cwd=r"C:\fk").stdout
    return {a: int(b) for a, b in (l.split() for l in r.splitlines() if len(l.split()) == 2)}
def cargo(files):
    c = Counter()
    for f in files:
        l = read_layout(os.path.join(OUT, f + ".fkp"))
        for k, e in l.entities.items():
            c[ITEM.get(e.name, e.name)] += 1
        t = os.path.join(OUT, f + "_floor.lua")
        if os.path.exists(t):
            for n, m in re.findall(r"-- (\w[\w-]*) (\d+)", open(t).read()): c[n] += int(m)
    return c
if __name__ == "__main__":
    c = cargo(sys.argv[1:]); L = lift(c)
    print('too heavy, made there:', *[f'{n} {c.pop(n)}' for n in list(c) if not L.get(n)])
    tot = 0
    for n, k in sorted(c.items(), key=lambda t: -t[1] / L.get(t[0], 1)):
        r = k / L.get(n, 1); tot += r
        print(f"{n} {k} ({r:.1f})", end="; ")
    print(f"\n{tot:.1f} launches")

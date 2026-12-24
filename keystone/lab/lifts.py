"""How many rockets the pieces of some layouts are, by the weights of the game: lifts.py FILE.fkp ...   (an item lifts min(1000 kg / its weight); see lua/freight.lua)"""
import os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import *
from collections import Counter
tot, G = Counter(), os.path.join(ROOT, ".game", os.environ.get("BENCH", "planets"))      # BENCH=run: any bench whose game runs
for f in sys.argv[1:]:
    c = Counter()
    for l in bill_of(read_layout(f)).lines: c[l.item] += l.count
    tot += c
out = subprocess.run([sys.executable, "-m", "fk", "game", "--file", "keystone/lua/freight.lua", *tot, "--sim", "--folder", G], cwd=ROOT, capture_output=True, text=True).stdout
lift = {m[1]: int(m[2]) for m in re.finditer(r"^([\w-]+): (\d+) a rocket", out, re.M)}
r = {k: v / lift[k] for k, v in tot.items() if lift.get(k)}; print(f"{sum(r.values()):.1f} rockets;", ", ".join(f"{k} {tot[k]:g} = {v:.1f}" for k, v in sorted(r.items(), key=lambda x: -x[1])[:14]), "| no weight:", [k for k in tot if k not in r])

"""Pieces of a layout that want power and lie outside the supply of its own poles and those that stand: dark.py READING FILE ... (out/FILE.fkp)"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import *
R = {"small-electric-pole": 2, "medium-electric-pole": 3, "big-electric-pole": 2, "substation": 9}
WANT = ("inserter", "assembling", "drill", "plant", "refinery", "foundry", "lab", "roboport", "pump", "electric-furnace", "radar", "beacon", "silo", "centrifuge", "crusher")
st = Stands(*sys.argv[1].split(",")); P = [(tuple(r.layout.xy(e)), R[e.name]) for r in st.readings for e in r.layout.entities.values() if is_pole(e)]
for f in sys.argv[2:]:
    p = os.path.join(OUT, f + ".fkp"); l = read_layout(p); own = [(tuple(l.xy(e)), R[e.name]) for e in l.entities.values() if is_pole(e)]
    for g in (f + "_frame",):
        if os.path.exists(os.path.join(OUT, g + ".fkp")): m = read_layout(os.path.join(OUT, g + ".fkp")); own += [(tuple(m.xy(e)), R[e.name]) for e in m.entities.values() if is_pole(e)]
    bad = [(e.name, *l.xy(e)) for e in l.entities.values() if any(w in e.name for w in WANT) and "burner" not in e.name and not any(abs(c[0] - q[0]) <= r and abs(c[1] - q[1]) <= r for c in map(tuple, l.cells(CAT, e)) for q, r in P + own)]
    if bad: print(f, "DARK", bad[:10])

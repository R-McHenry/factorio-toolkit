"""Can a district light itself? From the ports that stand, robots build what poles and ports they reach; a new port works once a wire of built poles brings power to it, and reaches further from there.
What never gets its turn is printed. python3.12 keystone/lab/lit.py READING PREFIX ...   (out/PREFIX_frame.fkp and out/PREFIX_ports.fkp together; several prefixes go one after the other)"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import *
R = {"small-electric-pole": (7.5, 2), "medium-electric-pole": (9, 3), "big-electric-pole": (30, 1), "substation": (18, 8)}      # wire, cells of supply either side
def lit(readings, prefixes):
    st = Stands(*readings); P, W, ports, live = {}, {}, set(), set()
    for r in st.readings:
        for e in r.layout.entities.values():
            c = tuple(r.layout.xy(e))
            if is_pole(e): P[c] = e.name; live.add(c)
            if e.name == "roboport": ports.add(c)
    on = set(ports); bad = 0
    for p in prefixes:
        new, np = {}, set()
        for part in ("_frame", "_ports", ""):
            f = os.path.join(OUT, p + part + ".fkp")
            if not os.path.exists(f): continue
            l = read_layout(f); key = {k: tuple(l.xy(e)) for k, e in l.entities.items()}
            for e in l.entities.values():
                c = tuple(l.xy(e))
                if is_pole(e) and c not in P: new[c] = e.name
                if e.name == "roboport" and c not in ports: np.add(c)
            for w in l.wires:
                if w.colour == "copper" and w.a in key and w.b in key: W.setdefault(key[w.a], set()).add(key[w.b]); W.setdefault(key[w.b], set()).add(key[w.a])
        P.update(new); built = set(); go = True
        while go:
            go = False
            for c in set(new) - built:
                if built_from(on, c): built.add(c); go = True
            for c in built - live:
                if W.get(c, set()) & live: live.add(c); go = True
            for c in np - on:
                if built_from(on, c) and any(max(c[0] - 2 - q[0], q[0] - c[0] - 1, c[1] - 2 - q[1], q[1] - c[1] - 1) <= R[P[q]][1] for q in live if abs(q[0] - c[0]) < 14 and abs(q[1] - c[1]) < 14): on.add(c); go = True
        ports |= np; dark = sorted(set(new) - live); off = sorted(np - on); bad += bool(dark or off)
        print(p, "lights itself" if not dark and not off else f"DARK poles {dark[:12]} ports {off}")
    return bad
if __name__ == "__main__": sys.exit(bool(lit([r for r in sys.argv[1].split(",")], sys.argv[2:])))

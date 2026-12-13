"""probe.py OUT: which lane a hand drops onto at a turn and beside it (no traffic), by arm.
Reads each fixture's belt lanes after the run; line 1 = left lane looking downstream, 2 = right."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import turnlib as L
out = sys.argv[1]
fx = [(arm, pos, "none", (), "R") for arm in ("burner-inserter", "inserter", "fast-inserter")
      for pos in L.POSITIONS]
cases = L.write_design(out, fx)
logf = open(os.path.join(out, "probe.log"), "w")
def log(s):
    print(s, flush=True); logf.write(s + "\n"); logf.flush()
wins, lanes = L.run(os.path.join(out, "design.fk"), warm=1800, nwin=2, log=log, lanes=True)
log("LANES " + lanes)
belts = {}
for tok in lanes.split():
    x, y, d, a, b = map(int, tok.split(","))
    belts[(x, y)] = (d, a, b)
for c in cases:
    by, x0 = c["by"], c["x0"]
    # the first tile past the test tile, downstream
    nxt = {"straight": (x0 + L.T + 1, by), "before": (x0 + L.T - 1 + 1, by),
           "turnR_N": (x0 + L.T, by + 1), "turnR_E": (x0 + L.T, by + 1),
           "after": (x0 + L.T, by + 2), "turnL_S": (x0 + L.T, by - 1),
           "turnL_E": (x0 + L.T, by - 1)}[c["pos"]]
    d, a, b = belts.get(nxt, (None, 0, 0))
    got = wins[-1].get(f".t{c['k']}")
    log(f"{c['arm']:<16} {c['pos']:<9} drop {got:.3f}/s  next tile {nxt}: left {a} right {b}")

"""hg.py FKP OUT [P0RATE]: hourglass-uneven's layout in the oracle's world (research none), every
driver metered at its written rate (p0 at P0RATE if given: 10 = as fast as its hand goes), every
consumer capped at its ask; warm 3600 ticks, 8 windows of 3600; prints each window's figures at
the design's top ports and, at the end, the items on each lane of every belt (line 1 left, 2 right
looking downstream)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import turnlib as L
from fk import api
fkp, out = sys.argv[1], sys.argv[2]
p0 = float(sys.argv[3]) if len(sys.argv) > 3 else None
logf = open(out, "w")
def log(s):
    print(s, flush=True); logf.write(s + "\n"); logf.flush()
design = r"C:\fk\corpus\hourglass-uneven\design.fk"
api.force(research="none")
d = api.elaborate(design)
t = api.asks(d)
rates = {r.port: p0 for r in t.rows if r.port.endswith("p0.take")} if p0 else None
log(f"layout {fkp}; p0 rate {p0 or 'written (2.4)'}")
wins, lanes = L.run(design, warm=3600, nwin=8, layout=api.read_layout(fkp), log=log, lanes=True,
                    rates=rates)
log("LANES (x,y,dir,left,right) " + lanes)
use = wins[2:]
ports = sorted(wins[0])
log("mean of windows 3-8: " + json.dumps({p: round(sum(w[p] for w in use) / len(use), 3) for p in ports}))

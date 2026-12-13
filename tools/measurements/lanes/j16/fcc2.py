import sys, os, re, math
sys.path.insert(0, r"C:\fk")
from fk import api
from fk.oracle.oracle import adopt
import fk.judge.flow as F
import fk.facts.rates as RR; RR.MOVING_LANE_C=0.6
api.force(research="none")
got = {}
orig = F._core
def core(lg, ok, ends, res, total):
    got.update(F._first_come(lg, ok, ends, res)); return orig(lg, ok, ends, res, total)
F._core = core
errs = []; ABS = []
for n in sys.argv[1:]:
    got.clear()
    d = api.elaborate(f"des/{n}/design.fk"); t = api.asks(d)
    api.judge(d, adopt(d, api.read_layout(f"des/{n}.fkp")), t)
    game = {}
    for l in open(f"des/{n}.meas.log"):
        w = l.split()
        if len(w) >= 4 and re.match(r"^c\d+\.", w[0]): game[w[0]] = float(w[3])
    out = []
    for p in sorted(game):
        g = game[p]; v = got.get(p)
        e = (v - g) / g if g > 0.05 else 0
        errs.append(e); ABS.append(abs(v-g)); out.append(f"{p} {v:.3f}/{g:.3f}{' X' if abs(e) > 0.05 else ''}")
    print(n, " ".join(out))
print("rms %.3f over5 %d of %d" % (math.sqrt(sum(e*e for e in errs)/len(errs)), sum(abs(e)>0.05 for e in errs), len(errs)))
print("mean abs %.3f max %.3f" % (sum(ABS)/len(ABS), max(ABS)))

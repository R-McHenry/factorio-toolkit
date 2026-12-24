"""m1011_bench.plan: M10 and M11 one after the other from the save m6s, goods lent: python3.12 keystone/lab/m11bench2.py (after m10bench.py and m11bench.py)"""
import os, re
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
a = [l for l in open(H + "/m10_bench.plan").read().split("\n") if not any(w in l for w in ("creep.lua", "guns12.fkp", "lua/arm.lua"))]
b = open(H + "/m11_bench.plan").read().split("\n")
b = [l for l in b if not l.startswith(("from ", "#", "end ")) and "jolt" not in l]
b = [re.sub(r'\b([pfwglmqrbyz]): paste', r'x\1: paste', re.sub(r'built ([pfwglmqrbyz])\b', r'built x\1', l)) for l in b]
i = next(k for k, l in enumerate(a) if l.startswith("end ")); first = [l for l in b if l.startswith("game ")]; rest = [l for l in b if not l.startswith("game ")]
heads = "".join("\n".join(["[ when time > %dm" % 0]) for _ in ())
out = a[:i] + ["[ when stands electromagnetic-plant >= 18 and stands foundry >= 5 and stands rocket-silo >= 4", "  at +10m", *("  " + l for l in first), "  (", *("    " + l for l in rest if l), "  )", "]", "end +300m", ""]
open(H + "/m1011_bench.plan", "w").write("\n".join(l.replace("  at +12m", "  at +1m") for l in out)); print(len(out), "lines")

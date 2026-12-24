"""Do the stages' drawings share cells? python3.12 keystone/lab/apart.py l1 r1 -- m2 m0 m3: every out/<stage>*.fkp of the left against those of the right; belts and splitters that take a tap are listed like anything else."""
import sys, os, glob, contextlib, io
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
with contextlib.redirect_stdout(io.StringIO()): from base import *
def of(st):
    d = {}
    for f in sorted(glob.glob(os.path.join(OUT, st + "*.fkp"))):
        n = os.path.basename(f)[:-4]
        if n == st or n.startswith(st + "_"):
            at = (110, -52) if n == "swarm_works" else (0, 0)
            for x, y in cells(read_layout(f)): d.setdefault((x + at[0], y + at[1]), n)
    return d
a = sys.argv[1:]; k = a.index("--"); L, R = a[:k], a[k + 1:]
for l in L:
    for r in R:
        x, y = of(l), of(r); hit = sorted(set(x) & set(y)); kinds = {}
        for c in hit: kinds.setdefault((x[c], y[c]), []).append(c)
        print(l, "x", r, ":", "apart" if not hit else ""); [print("   ", p, len(v), v[:8]) for p, v in kinds.items()]

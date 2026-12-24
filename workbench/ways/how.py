"""What the cheapest way to a quality item does, in words: the biggest steps of the plan."""
import sys, collections
from cost import *
s = Stage(sys.argv[1], *STAGES[sys.argv[1]]); s.settle(5)
for g, q in [x.split(':') for x in sys.argv[2:]]:
    c, raw, sec, use = s.one(g, q); print(f'== {q} {g}: cost {c:.0f}, raw {raw:.0f}, machine-seconds {sec:.0f}, {len(use)} steps'); w = s.costs(); byc = {id(c): w[j] for j, c in enumerate(s.cols)}
    A = collections.defaultdict(lambda: [0, 0, 0, collections.Counter()])
    for a, c in use:
        x = A[c[0]]; x[0] += a; x[1] += a * c[5]; x[2] += a * byc[id(c)]; x[3][c[2] and c[2][:12], collections.Counter(m.replace('-module', '')[:14] for m, _ in c[3]).most_common(2).__str__()] += a * c[5]
    for k, x in sorted(A.items(), key=lambda z: -z[1][2])[:14]: print(f'  {k:42} crafts {x[0]:9.1f} seconds {x[1]:8.0f} cost {x[2]:9.1f}', x[3].most_common(1)[0][0])

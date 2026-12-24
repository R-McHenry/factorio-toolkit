"""Crafts a minute of every recipe in the standing factory, against the plan scaled to the packs it really makes."""
import collections, sys
from t_game import *; from plan import *; from book import *
item, rate, mins = sys.argv[1], float(sys.argv[2]), sys.argv[3]; c, how, D = plan(item, rate, RAW, False)
def crafts(z): C = collections.Counter(); [C.update({r[1].split('/')[1]: int(r[2])}) for r in z[1] if r[1] != 'OUT']; return C
a = look(); play(f'{mins}m'); b = look(); dt = (b[0] - a[0]) / 3600; A, B = crafts(a), crafts(b); need = {}
for p, v in D.items():
    if p in RAW: continue
    r = BOOK[how[p]]; need[r.name] = max(need.get(r.name, 0), v * 60 / r.o[p])
top = BOOK[how[item]].name; k = (B[top] - A[top]) / dt / need[top]; print(f'{dt:.1f} min, {top} at {k:.2f} of the plan')
for r in sorted(need, key=lambda r: -(B[r] - A[r]) / dt / need[r]): print(f'  {r:42s} {(B[r] - A[r]) / dt:7.1f} a min, plan at this pace {need[r] * k:7.1f}  x{(B[r] - A[r]) / dt / need[r] / k:.2f}', dict(BOOK[r].i), '->', dict(BOOK[r].o))

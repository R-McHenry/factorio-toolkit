"""Goes on with what stands in the game: successive windows, and at the end what each machine did in the last one."""
import sys, collections
from t_game import *
n, mins, ws = sys.argv[1], sys.argv[2], int(sys.argv[3]); a = look()
for w in range(ws):
    run(mins); b = look(); dt = (b[0] - a[0]) / 3600; A = {r[2]: int(r[3]) for r in a[1] if r[1] == 'OUT'}
    print(f'{dt:.1f} min to {b[0] / 3600:.0f}:', {r[2]: round((int(r[3]) - A.get(r[2], 0)) / dt, 1) for r in b[1] if r[1] == 'OUT'}, flush=True); last, a = a, b
R = [r for r in a[1] if r[1] != 'OUT']; print('rows', R[:2]); L = collections.defaultdict(list)
for r in R: L[r[1], r[3]].append(int(r[2]))
print(*sorted(f'{k[0]} {k[1]} {v}' for k, v in L.items()), sep='\n')

"""Two tracks each way: how many pairs of routes can run at once, against size and signals. No game needed.
`python3.12 search4.py [first half] [last half] [sides]`"""
import sys, time, collections
from multiprocessing import Pool
from junctions import fourfour, yard
from signals import reach
SIDES = 'NESW'
def bound(a):
    try: Y = yard(fourfour(*a[:6], sides=a[6]))
    except (ValueError, KeyError): return None
    if len(Y.routes) != {4: 16, 3: 8}[len(a[6])]: return None            # tracks run into each other
    return a, len(Y.together(Y.places)), len(Y.most)
def solve(a):
    Y = yard(fourfour(*a[:6], sides=a[6])); c, want, whole = reach(Y, effort=60000); return a, len(want), len(c), len(Y.most), whole
if __name__ == '__main__':
    x = sys.argv[1:]; lo, hi = int(x[0]) if x else 19, int(x[1]) if len(x) > 1 else 37; sides = x[2] if len(x) > 2 else 'NESW'; t = time.time()
    C = [(h, a, b, r, l, o, sides) for h in range(lo, hi + 1, 2) for a in (0, 2, 4) for b in (0, 2, 4, 6) if b >= a for o in (True, False) for r in range(9) for l in range(9)]
    with Pool(1) as p:
        R = [r for r in p.imap_unordered(bound, C, 16) if r]; by = collections.defaultdict(list)
        for r in R: by[r[0][0]].append(r)
        print(f'{len(R)} layouts, {time.time()-t:.0f} s\nwide  pairs at once (track allows), signals, layout (half, a, b, right, left, outer)  layouts')
        for h in sorted(by):
            top = sorted(by[h], key=lambda r: (-r[1], r[0]))[:12]                     # the most promising, solved for their signals
            S = sorted(p.map(solve, [r[0] for r in top if r[1]], 1), key=lambda s: (-s[1], s[2])); s = S[0] if S else (top[0][0], 0, 0, top[0][2], True)
            print(f'{2*h:4}  {s[1]:3} ({s[3]}) {s[2]:4}  {s[0][:6]}  {len(by[h])}   best bound {top[0][1]}  {time.time()-t:.0f} s', flush=True)

"""Four-way track made from numbers: how many pairs of routes can run at once, against size and signals. No game needed."""
import sys, time, collections
from multiprocessing import Pool
from junctions import four, yard
from signals import reach
def job(a):
    try: Y = yard(four(*a))
    except ValueError: return None
    if len(Y.routes) != 12: return None
    best = len(Y.together(Y.places))                                  # more than this no set of signals can reach
    if not best: return a, 0, 0, len(Y.most), False
    c, want, whole = reach(Y, effort=400000 if best >= 22 else 2000)  # poor ones: not proved to be the fewest signals
    return a, len(want), len(c), len(Y.most), not whole
if __name__ == '__main__':
    t = time.time(); C = [(h, w, r, l, o) for h in range(15, int(sys.argv[1]) if len(sys.argv) > 1 else 28, 2) for w, o in ((2, False), (4, False), (4, True)) for r in range(8) for l in range(10)]
    with Pool(2) as p: R = [r for r in p.imap_unordered(job, C, 4) if r]
    by = collections.defaultdict(list)
    for r in R: by[r[0][0]].append(r)
    print(f'{len(R)} layouts, {time.time()-t:.0f} s')
    print('wide  best pairs (track allows)  signals  layout (half, w, right, left, outer)   layouts of this size, of which signals get in each other\'s way')
    for h in sorted(by):
        b = max(by[h], key=lambda r: (r[1], -r[2], r[3], [-int(x) for x in r[0]])); print(f'{2*h:4}  {b[1]:4} ({b[3]}) {b[2]:14}     {b[0]}   {len(by[h])}, {sum(r[4] for r in by[h])}')

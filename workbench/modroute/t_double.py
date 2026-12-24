"""The same walls, the same ports: the router made for double track, and the general one with a library of double-track parts."""
import random, sys, time
from railparts import *
def field(seed, n=45):
    r = random.Random(seed); B = set()
    for _ in range(n):
        x, y, w, h = r.randint(-30, 120), r.randint(-130, 20), r.randint(2, 13), r.randint(2, 13); B |= {(i, j) for i in range(x, x + w) for j in range(y, y + h)}
    h = r.choice((0, 4, 8, 12)); gx, gy = 2 * r.randint(25, 50), -2 * r.randint(20, 55); sx, sy = SPOT[h % 8]; b = Joint(gx + sx, gy + sy, h)
    return frozenset(c for c in B if not (-10 <= c[0] <= 8 and -14 <= c[1] <= 3) and not (abs(c[0] - b.x) <= 12 and abs(c[1] - b.y) <= 12)), b
if __name__ == '__main__':
    lo, hi, steps = map(int, sys.argv[1:4]); K = {0: ((-4, 0),), 2: ((-4, -2), (-2, -4), (-4, -4))}
    t = time.time(); PS = author(K, steps); lib = Library(PS, quarter); print(f'{len(PS)} parts found from tracks of up to {steps} pieces, {sum(map(len, lib.out.values()))} with turns, {time.time() - t:.1f} s'); a = Joint(1, 0, 0); tot = collections.Counter()
    for seed in range(lo, hi):
        B, b = field(seed); off = turn(-4, 0, b.h // 4); t = time.time()
        try: R = RR.route((a, Joint(-3, 0, 0)), (b, Joint(b.x + off[0], b.y + off[1], b.h)), B); one = R.cost
        except RR.NoRoute as e: R = None; one = None
        t1 = time.time() - t; t = time.time()
        try: ch, cost, looked = chain(lib, (1, 0, Kind(0, (-4, 0))), (b.x, b.y, Kind(b.h, off)), B)
        except NoWay as e: ch = cost = None
        t2 = time.time() - t; T = ch and tracks(ch, (1, 0, Kind(0, (-4, 0))))
        w = 'both none' if one is None and cost is None else 'only general' if one is None else 'only special' if cost is None else 'same track' if T == R.tracks else 'same cost' if abs(cost - one) < 1e-6 else 'general cheaper' if cost < one else 'general dearer'; tot[w] += 1
        print(seed, w, one and round(one, 1), cost and round(cost, 1), f'{t1:.2f} s, {t2:.2f} s', flush=True)
    print(dict(tot))

import pickle
from t_double import *
lo, hi = map(int, sys.argv[1:3]); K = {0: ((-4, 0),), 2: ((-4, -2), (-2, -4), (-4, -4))}; t = time.time()
A = author(K, 4); B_ = lean(A); H = special(); libs = {'its own parts': Library(H, quarter), 'found parts': Library(B_, quarter)}; print(len(H), 'parts by hand;', len(A), 'found,', len(B_), 'needed', f'{time.time() - t:.1f} s', flush=True); tot = collections.Counter(); keep = []
for seed in range(lo, hi):
    B, b = field(seed); off = turn(-4, 0, b.h // 4); t = time.time(); line = [seed]
    try: R = RR.route((Joint(1, 0, 0), Joint(-3, 0, 0)), (b, Joint(b.x + off[0], b.y + off[1], b.h)), B); one = R.cost
    except RR.NoRoute: R = one = None
    line.append(f'special {one and round(one, 1)} {time.time() - t:.2f} s')
    for n, lib in libs.items():
        t = time.time()
        try: ch, cost, looked = chain(lib, (1, 0, Kind(0, (-4, 0))), (b.x, b.y, Kind(b.h, off)), B); T = tracks(ch, (1, 0, Kind(0, (-4, 0)))); f = faults(T)[0] or [c for ps in faults(T)[1] for p in ps for c in cells(p) if c in B]
        except NoWay: ch = cost = None
        w = 'no route either' if one is None and cost is None else 'only general' if one is None else 'MISSED' if cost is None else 'same track' if T == R.tracks else 'same cost' if abs(cost - one) < 1e-6 else 'cheaper' if cost < one else 'DEARER'
        if cost is not None: w += '' if abs(worth(T) - cost) < 1e-6 else ' COST WRONG'; w += ' FAULT' if f else ''
        tot[n, w] += 1; line.append(f'{n}: {w} {cost and round(cost, 1)} {time.time() - t:.2f} s')
        if cost is not None and n == 'found parts': keep.append((seed, sorted(B), T, one, cost))
    print(*line, sep=' | ', flush=True); pickle.dump(keep, open(f'found_{lo}.pkl', 'wb'))
print({' / '.join(k): v for k, v in sorted(tot.items())}); pickle.dump(keep, open(f'found_{lo}.pkl', 'wb'))

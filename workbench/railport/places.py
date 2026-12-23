"""Every rail end the four ground pieces can reach from one rail, out to 60 tiles: where may each angle stand?"""
import collections
STEP = {}
for L in open('geom.txt'):
    w = L.split()
    if w and w[0] == 'EXT':
        g = list(map(int, w[5].split(','))); p = list(map(int, w[4].split(','))); STEP.setdefault(int(w[1]), []).append((w[3], *p, *g))
seen = {(1, 0, 0)}; todo = [(1, 0, 0)]; pos = collections.defaultdict(set)
while todo:
    x, y, h = todo.pop()
    for n, px, py, d, gx, gy, gh in STEP[h]:
        pos[n, d].add(((x + px) % 2, (y + py) % 2)); j = (x + gx, y + gy, gh)
        if abs(j[0]) <= 60 and abs(j[1]) <= 60 and j not in seen: seen.add(j); todo.append(j)
by = collections.defaultdict(set); n = collections.Counter()
for x, y, h in seen: by[h].add((x % 2, y % 2)); n[h, x, y] += 1
SPOT = {h: next(iter(s)) for h, s in by.items() if len(s) == 1}
if __name__ == '__main__':
    print(len(seen), 'rail ends; angles', len(by), '; every angle has one spot:', len(SPOT) == 16)
    print({h: SPOT[h] for h in range(16)}); print('opposite ways share it:', all(SPOT[h] == SPOT[(h + 8) % 16] for h in range(8)))
    full = {h: sum(1 for x, y, k in seen if k == h and abs(x) <= 40 and abs(y) <= 40) for h in range(16)}
    print('of the squares within 40 tiles, reached:', {h: round(full[h] / 1640, 2) for h in full})
    print('pieces, one spot each:', all(len(s) == 1 for s in pos.values()), len(pos))

"""In the game: belts join as the model says, every lane of every open edge carries what the interface says,
and the rate through each module. Feeds are packed belts, so an untouched belt runs at 15 items/s."""
import sys, collections
from library import *; import lab
RUN = 140
def nets():
    for F in (BUS4, SCIENCE):
        for f in (straight, right, left, split, merge): yield f'{F.name}_{f.__name__}', Net().add('m', f(F))
        N = Net().add('s', straight(F)).mate('s.o', 'r', right(F), 'i').mate('r.o', 'q', straight(F), 'i').mate('q.o', 'l', left(F), 'i').mate('l.o', 'p', split(F), 'i').mate('p.o', 'z', straight(F, 9), 'i')
        yield f'{F.name}_tour', N
if __name__ == '__main__':
    lab.clear(); boxes = {}; want = {}; bad = 0; info = {}
    for n, N in nets():
        s = n + '#'; m, feeds, drains = lab.ends(N, RUN)
        fill = [(c, l + 1, sorted(it[l])[0], 4) for _, _, line, it in feeds for c in line for l in (0, 1)]
        r = lab.lay(m, s, fill); g, w = lab.links(m, s), lab.model_links(m)
        same = g == w; bad += not (same and r.startswith('ok')); info[s] = (r, len(g), same)
        if not same: print(s, 'game only', sorted(g - w)[:4], 'model only', sorted(w - g)[:4])
        for r_, i, line, it in drains: boxes[s, f'{r_}/{i}'] = line; want[s, f'{r_}/{i}'] = it
    lab.play('45s'); a = lab.contents(None, boxes); lab.play('20s'); b = lab.contents(None, boxes)
    for s in info:
        got = collections.defaultdict(float); wrong = []
        for (q, k), it in want.items():
            if q != s: continue
            for l in (1, 2):
                seen = {i for (x, y, z, i), v in b.items() if (x, y, z) == (q, k, l)}
                if seen != set(it[l - 1]): wrong.append((k, l, seen))
                got[k.split('/')[0]] += sum(v - a.get(key, 0) for key, v in b.items() if key[:3] == (q, k, l)) / 20
        bad += bool(wrong); W = len(next(k for k in (BUS4, SCIENCE) if s.startswith(k.name)).lanes)
        print(f'{s:18} laid {info[s][0]}; {info[s][1]} joins same as model: {info[s][2]}; lanes right: {not wrong}; per belt/s out:', {k: round(v / W, 1) for k, v in got.items()}, wrong[:3] or '')
    print('FAILED' if bad else 'all as expected'); sys.exit(bool(bad))

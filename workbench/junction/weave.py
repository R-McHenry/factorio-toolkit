"""Four-way track on two levels in which no two routes cross: found by a search, not drawn by hand.

Twelve routes from the ports of `four`, each a chain of measured pieces (S, L, R on the ground or raised, U a ramp). Two
routes may lie over the same ground only if they share a way in, up to where they split, or a way out, from where they
merge. All are routed again and again; a place that two of them want costs more each time, until none is wanted twice
(negotiated congestion). `python3.12 weave.py half [sym=2] [seed=1] [seeds=1] [rounds=50] ...`
The answer is printed as steps, one line per route, and is checked afresh by `check`: nothing the search says is taken over."""
import os, subprocess, sys, collections
from kit import *
from kit import piece
import signals
from junctions import entry, leave, laid as module
HERE = os.path.dirname(os.path.abspath(__file__)); EXE = os.path.join(HERE, '.weave')
NAMES = ['straight-rail', 'curved-rail-a', 'curved-rail-b', 'half-diagonal-rail']; KINDS = []
def tables():
    """The pieces, what each step does and what lies in the way of what, as numbers for weave.cpp."""
    kinds = {}
    def kid(n, d): return kinds.setdefault((n, d % 8 if n in SYMMETRIC else d % 16), len(kinds))
    moves = []
    for up in (0, 1):
        for h in range(16):
            for s in 'SLRU':
                try: p = piece((0, 0, h, *([1] if up else [])), s)
                except KeyError: continue
                moves.append((up, h, 'SLRU'.index(s), kid(p.name, p.d), int(p.x), int(p.y), int(p.b[0]), int(p.b[1]), p.b[2], len(p.b) - 3, p.length))
    K0 = len(kinds); K = list(kinds) + [('rail-support', d) for d in range(8)]; over = []; kinds |= {k: K0 + k[1] for k in K[K0:]}
    for (n, d), i in kinds.items():
        for (m, e), j in kinds.items():
            f = 18 if 'rail-ramp' in (n, m) else 11
            for x in range(-f, f + 1):
                for y in range(-f, f + 1):
                    if (x, y) == (0, 0) and i == j: hit = True
                    elif 'rail-support' in (n, m):
                        if n == 'rail-support': a, b, u, w = d, (m, e), x, y
                        else: a, b, u, w = e, (n, d), -x, -y                # the table is about a support and what is near it
                        k = -(a // 4) % 4; per = 8 if b[0] in SYMMETRIC or b[0] == 'rail-support' else 16
                        hit = (*turn(k, u, w),) in signals.PILLAR.get((a % 4, b[0], (b[1] + 4 * k) % per), ())
                    else: hit = signals.overlap(Piece(n, 0, 0, d, (), ()), Piece(m, x, y, e, (), ()))
                    if hit: over.append((i, j, x, y))
    rot = [[kinds[n, (d + 4 * k) % (8 if n in SYMMETRIC or n == 'rail-support' else 16)] for n, d in K] for k in range(4)]
    o = [f'{len(K)} {K0} {len(moves)} {len(over)}'] + [' '.join(f'{v:g}' for v in m) for m in moves] + ['%d %d %d %d' % v for v in over] + [' '.join(map(str, r)) for r in rot]
    return '\n'.join(o)
def make():
    if not os.path.exists(EXE) or os.path.getmtime(EXE) < os.path.getmtime(HERE + '/weave.cpp'):
        new = f'{EXE}.{os.getpid()}'; subprocess.run(['g++', '-O2', '-march=native', '-std=c++17', '-w', '-o', new, HERE + '/weave.cpp'], check=True); os.replace(new, EXE)
    f = HERE + '/.weave.tab'
    if not os.path.exists(f) or os.path.getmtime(f) < max(os.path.getmtime(HERE + '/' + x) for x in ('kit.py', 'signals.py', 'weave.py', 'clash3.txt')): open(f + str(os.getpid()), 'w').write(tables()); os.replace(f + str(os.getpid()), f)
    return f
def crossings(H, R):
    """Pairs of routes that lie over the same ground without sharing a way in or out, and pairs that share one but meet
    again after they have split -> list; empty is what is wanted."""
    lay = {}; R = {r: st.replace('P', '') for r, st in R.items()}
    for r, st in R.items():
        j = entry(r[0], H); lay[r] = []
        for s in st: p = piece(j, s); lay[r].append(p); j = p.b
    bad = []; names = sorted(R)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            hit = [(x, y) for x, p in enumerate(lay[a]) for y, q in enumerate(lay[b]) if p.key == q.key or signals.overlap(p, q) and not {p.a, p.b} & {back(q.a), back(q.b)}]
            if a[0] == b[0]:                                          # one common start, then apart for good
                n = 0
                while n < min(len(lay[a]), len(lay[b])) and lay[a][n].key == lay[b][n].key: n += 1
                hit = [(x, y) for x, y in hit if not (x == y < n) and (x < n - 1 or y < n - 1 or x > n + 4 or y > n + 4)]
            elif a[1] == b[1]:
                n = 0
                while n < min(len(lay[a]), len(lay[b])) and lay[a][-1 - n].key == lay[b][-1 - n].key: n += 1
                hit = [(x, y) for x, y in ((len(lay[a]) - 1 - x, len(lay[b]) - 1 - y) for x, y in hit) if not (x == y < n) and (x < n - 1 or y < n - 1 or x > n + 4 or y > n + 4)]
            if hit: bad.append((a, b, len(hit)))
    return bad
def lengths(H, R):
    """Tiles each route is long."""
    out = {}
    for r, st in R.items():
        j = entry(r[0], H); out[r] = 0
        for s in st.replace('P', ''): p = piece(j, s); out[r] += p.length; j = p.b
    return out
def held(m):
    """Raised rails that nothing holds up, and supports and ramps that stand in the way of something (both should be none)."""
    ground = [p for p in m.pieces.values()]; bad = [(a, b) for a, b in signals.overlaps(m.pieces) if 'rail-ramp' in (a[0], b[0])] + [j for i, j in enumerate(m.supports) if not signals.stands(j, ground, (), m.supports[:i])]
    return signals.loose(m.pieces, m.supports), bad
def search(half, **kw):
    """-> [(cost, seed, {'SW': steps, ...})], cheapest first, and what the seeds that failed said. See weave.cpp for the numbers."""
    r = subprocess.run([EXE, make(), f'half={half}', *(f'{k}={v}' for k, v in kw.items())], capture_output=True, text=True, check=True).stdout.split('\n'); out = []; cur = {}
    for l in r:
        w = l.split()
        if w and w[0] == 'R': cur[w[1]] = w[2]
        elif w and w[0] == 'OK': out.append((float(w[2]), int(w[1]), cur)); cur = {}
    return sorted(out, key=lambda x: x[0]), [l for l in r if l.startswith('no')]
if __name__ == '__main__':
    half = int(sys.argv[1]); o, no = search(half, **dict(x.split('=') for x in sys.argv[2:])); print(len(o), 'found', len(no), 'not', no[-3:])
    for c, s, R in o[:3]: print(f'seed {s} cost {c:.0f} crossings {crossings(half, R)} held {held(module(half, R))}\n   ' + '\n   '.join(f'{k} {v}' for k, v in sorted(R.items())))

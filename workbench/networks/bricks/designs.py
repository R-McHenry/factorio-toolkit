"""Every design tried, by name. get(name) -> (scene, track, more to report)
Blocks: 'b24s1 c3 p1 t1 a2' = 24 blocks of seed 1 in 3 courses, 1 passing road a middle course, third tracks, plan of annealing seed 2"""
from t3 import D
from ways import ways
import evens, bench, re, os, pickle, yard, blocks, field
STEPS = 5000
def kept(name, make):
    """A plan takes a minute or so to find; it is kept in plans/ under its name."""
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'plans', re.sub(r'\W+', '_', name) + '.pickle'); os.makedirs(os.path.dirname(p), exist_ok=True)
    if not os.path.exists(p):
        r = make(); pickle.dump(r, open(p + '.new', 'wb')); os.replace(p + '.new', p)
    return pickle.load(open(p, 'rb'))
def planned(n, seed, c, a, **kw): return yard.anneal(blocks.blocks(n, seed), c, a, STEPS, **kw)
def get(n):
    if n in D: k, f = D[n]; S = bench.scene(k); T = f(S).finish(); bench.check(S, T); return S, T, None
    if n[0] == 'P':                                   # 'P24 p100 o4': the test of joint spacing, see evens.even_pitch
        k = int(re.match(r'P(\d+)', n).group(1)); o = {a: int(v) for a, v in re.findall(r' ([a-z]+)(-?\d+)', n)}; S, N = evens.even_pitch(k, o['p'], o['o'], seg=o.get('g', 12), lift='up' in n); return S, N.finish(), None
    if n[0] in 'EYGDS':                                # 'E48 r1 q40 o4 f1': even scene, turned, squeezed by 40, offset 4 from course to course, free tracks
        k = int(re.match(r'[EYGDS](\d+)', n).group(1)); o = {a: int(v) for a, v in re.findall(r' ([a-z]+)(-?\d+)', n)}; S = bench.scene(k)
        kw = dict(turn=bool(o.get('r', 0)), squeeze=o.get('q', 0), off=o.get('o', 4), seg=o.get('g', 12))
        if 't' in o: kw['passing'] = o['t']
        if 'z' in o: kw['fill'] = 1
        if n[0] == 'S': kw['bay'] = bool(o.get('b', 0))
        if o.get('n') == 2: kw['turns'] = evens.ALL
        for q, r in (('u', 'wait3'), ('w', 'four')):
            if q in o: kw['room'] = r
        if 'f' in o: kw['free'] = {0: set(), 1: None, 9: set(range(9))}[o['f']]
        if n[0] == 'D':                               # 'D48 o4 m3': one kind a side road; in the inner courses side road number m is open both ways
            T = evens.diag(S, jog=o.get('o', 0), open_=[o['m']] if 'm' in o else (), fill=o.get('z', 0), turns=evens.ALL if o.get('n') == 2 else evens.NO, outer=evens.NEAR + evens.ALONG if o.get('n') == 1 else None).finish(); bench.check(S, T); return S, T, None
        T = {'E': evens.brick, 'Y': evens.bays, 'G': evens.single, 'S': evens.series}[n[0]](S, **kw).finish(); bench.check(S, T); return S, T, None
    if n[0] == 'R':                                   # 'R24s1 c3 u9': rough scene; u, w: how many side roads of an inner course are open
        k, sd, c = map(int, re.match(r'R(\d+)s(\d+) c(\d+)', n).groups()); o = {a: int(v) for a, v in re.findall(r' ([a-z]+)(\d+)', n)}; S = bench.scene(k, True, sd); kw = dict(tracks=2 if 'w' in o else 3, passes=o.get('u', o.get('w', 1)), apart=200, near=o.get('d', 0))      # open side roads of a course stand 200 apart, so that a circle of trains takes many
        def find():                                   # the first plan in which no trip leads through a foreign station, of four; else the last
            best = None
            for a in (o['a'],) if 'a' in o else (1, 2, 3, 4):
                p = field.plan(S, c, seed=a, steps=30000 if k < 48 else 60000, tries=16 if k < 48 else 6, **kw); p[2].memo = {}
                try: f = ways(S, field.build(S, p[2], p[1]).finish())['far']
                except Exception as e: print(n, 'seed', a, 'cost %.0f, %d broken' % p[0], flush=True); continue
                print(n, 'seed', a, 'cost %.0f' % p[0][0], 'through a station', f, flush=True); best = p
                if not f: break
            return best
        cost, roads, F = kept(n + ' v3', find); F.memo = {}
        T = field.build(S, F, roads).finish(); bench.check(S, T); return S, T, dict(roads=len(roads), dead_ends=sum(bool(r.dead) for r in roads), H=F.H)
    m = re.match(r'b(\d+)s(\d+) c(\d+)', n); N, s, c = map(int, m.groups()); o = {k: int(v) for k, v in re.findall(r' ([a-z]+)(\d+)', n[m.end():])}
    B = blocks.blocks(N, s); kw = dict(passing=o.get('p', 0), three=o.get('t', 0) + o.get('w', 0) + o.get('u', 0), tracks=2 if o.get('w') else 3 if o.get('u') else 1)
    key = f"b{N}s{s} c{c} " + ' '.join(f'{k}{o[k]}' for k in 'ptuwa' if k in o)
    p, j = kept(key, lambda: planned(N, s, c, o['a'], **kw) if 'a' in o else min((planned(N, s, c, a, **kw) for a in range(1, 5)), key=lambda q: q[1]))
    net, where = yard.build(p, long=o.get('l', 26), seg=o.get('g', 12), lift='up' in n); T = net.finish()
    if 's' in o:                                      # 's1': one stop a station, for trains that come from the middle highway; they may still leave either way (two courses only)
        assert c == 2; used = lambda q: q.d == (0 if q.pos[1] < p.H[1] else 8); blind = [(m, q) for m, q in T.stops if not used(q)]; T.stops = [(m, q) for m, q in T.stops if used(q)]
    try: f = blocks.fits(B, where, T)
    except ValueError as e:
        if 'up' not in n: raise
        f = dict(does_not_fit=str(e))                 # a lifted joint needs 4 tiles more; good enough to see what it is worth
    if o.get('s') == 2:                               # 's2': the other stop stays, under a name no train is sent to, so that passing through a station still costs 2000
        import copy
        for m, q in blind: q = copy.copy(q); q.name = 'blind ' + q.name; T.stops.append((m, q))
    T.where = where; T.field = B
    return B.scene, T, dict(f, j=round(j))
def show(n, s=1.4):
    import pic; S, T, x = get(n); f = getattr(T, 'field', None); nm = 'pic_' + re.sub(r'\W+', '_', n); pic.save(nm, pic.picture(T, S, getattr(T, 'where', None), f, s=s, title=n)); return nm + '.html'

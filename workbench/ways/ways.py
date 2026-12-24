"""Every way to run a recipe: machine x its quality x module fill x beacons, and which of them no other beats.

    from ways import ways, stage
    W = ways('processing-unit', stage('late'))            # list of dicts, one a way, best first on nothing in particular

Each way is per ONE machine: `rate` (crafts a second), `made` (products a craft, the machine's own productivity in), `power` (W, the beacons' share in),
`floor` (tiles, with its share of beacons and of the belts), `stock` {(item, quality): how many}, the machine, the modules and the share of beacons and their modules,
so a planner can take it as a column that holds `stock` while it runs. The rules are in rules.py and were checked in the game.
A machine works no faster than its inserters can feed and empty it: `un['hand']` items a second for each of 2 x width of them (as many as fit when ringed); fluids are not limited;
nor by more than two belts of `un['belt']` items a second (four when ringed)."""
import ctypes, json, math, os
import numpy as np
from rules import R as S, QS, LV, EFF, PROFILE, B
HERE = os.path.dirname(os.path.abspath(__file__)); RC = json.load(open(HERE + '/recipes.json')); LAY = json.load(open(HERE + '/layouts.json')); _C = None
CATS = {'assembling-machine-2': 0, 'assembling-machine-3': 0, 'electromagnetic-plant': 0, 'foundry': 0, 'biochamber': 0, 'chemical-plant': 0, 'cryogenic-plant': 0, 'electric-furnace': 0, 'centrifuge': 0, 'oil-refinery': 0, 'rocket-silo': 0}
def cats():
    global _C
    if _C is None: from cost import data; _C = data()['cats']
    return _C
def stage(name, more=None):
    """What is unlocked and what it costs at a stage of cost.py: early, middle, unlock (legendary just learned), late."""
    from cost import STAGES
    ms, mq, Q, P, top = STAGES[name]; q = QS[:QS.index(top) + 1]; t = ('',) if name == 'early' else ('', '-2', '-3')
    return {'machines': {m: q for m in ms if m in CATS}, 'modules': [(f'{k}-module{x}', z) for k in ('speed', 'productivity', 'efficiency') for x in t for z in q], 'beacons': q if name != 'early' else (), 'belt': {'early': 30., 'middle': 120., 'unlock': 120.}.get(name, 240.), 'hand': {'early': 10., 'middle': 40., 'unlock': 40.}.get(name, 120.), 'price': json.load(open(f'{HERE}/prices-{name}.json')), **(more or {})}
_L = ctypes.CDLL(HERE + '/front.so'); _L.front.restype = ctypes.c_long
def front(A, eps=1e-9):
    """Rows of A that no other row beats: every column is less-is-better (front.c; gcc -O3 -shared -fPIC front.c -o front.so)."""
    o = np.lexsort((*A.T[::-1], (A / (np.abs(A).max(0) + 1e-30)).sum(1))); X = np.ascontiguousarray(A[o], float); ids = np.empty(len(o), np.int64)
    n = _L.front(X.ctypes.data_as(ctypes.c_void_p), ctypes.c_long(len(o)), ctypes.c_int(A.shape[1]), ctypes.c_double(eps), ids.ctypes.data_as(ctypes.c_void_p)); return o[ids[:n]]
def squash(v, tol, effects, *rel):
    """Columns scaled so that one step of 1e-9 .. means: tol/2 on a price or a power, a hundredth to a tenth of that in an effect. tol 0: as they are."""
    if not tol: return v
    x = np.empty_like(v); u = tol / 2
    for c in range(v.shape[1]): x[:, c] = np.floor(np.log(v[:, c] + 1) / u) if c not in effects else np.floor(v[:, c] / {0: u, 1: 2 * u, 2: u / 4}[c])
    return x
def fills(slots, mods, prod, price, tol=0.0):
    """Module fills nothing beats on (speed, energy, productivity, price): up to one sort each of speed, productivity and efficiency."""
    by = {k: [None] + [m for m in mods if S['modules'][m[0]]['cat'] == k] for k in ('speed', 'productivity', 'efficiency')}; out = []; 
    if not prod: by['productivity'] = [None]
    for a in by['speed']:
        for b in by['productivity']:
            for c in by['efficiency']:
                n = [x is not None for x in (a, b, c)]; r = lambda f: range(1, slots + 1) if f else (0,)
                for i in r(n[0]):
                    for j in r(n[1]):
                        for k in r(n[2]):
                            if i + j + k <= slots: out.append(((a, i), (b, j), (c, k)))
    v = np.zeros((len(out), 4))
    for z, f in enumerate(out):
        for m, k in f:
            if k: e = S['modules'][m[0]][m[1]]; v[z] += k * np.array([-e.get('speed', 0), e.get('consumption', 0), -e.get('productivity', 0), price.get('|'.join(m), 1e9)])
    ok = np.nonzero(v[:, 3] < 1e8)[0]; ids = ok[front(squash(v[ok], tol, (0, 1, 2), 3))]; return [tuple((m, k) for m, k in out[i] if k) for i in ids], v[ids]
def layouts(w, h):
    """(name, beacons that reach a machine, beacons it pays for, tiles of floor without the beacons). Two tiles of inserter and belt on two sides."""
    L = LAY.get(f'{w}x{h}') or LAY['3x3']; f = w * (h + 4); return [('none', 0, 0, f), ('one beacon, machines round it', 1, 1 / L['star'], f), ('row, beacons one side', L['row'] / 2, w / 6, f), ('row, beacons both sides', L['row'], w / 3, f), ('alone, ringed', L['alone'], L['alone'], f)]
def profile(n):
    a = int(n); lo = PROFILE[a - 1] if a else 1; return lo if a == n else lo + (n - a) * (PROFILE[a] - lo)
def ways(recipe, un, bonus=0.0, only=None, tol=0.02, pick=None):
    """The frontier for one recipe. un: {'machines': {name: qualities}, 'modules': [(module, quality)], 'beacons': qualities, 'price': {'name|quality': raw items}}.
    bonus: the research bonus of the recipe. Beaten means: another way needs no more inputs, energy, floor and price for the same product. `tol`: a way is also dropped when one
    kept is within that share of it on every count (0: only true dominance). W[0]['tried'] is how many were tried."""
    r = RC[recipe]; pr = un['price']; out = []; V = []; total = 0
    for m, qs in un['machines'].items():
        if not set(r['cats']) & set(cats().get(m, ())) or (only and m not in only): continue
        M = S['machines'][m]; base = (((M.get('rc') or {}).get('base_effect') or {}).get('productivity') or 0) + bonus; F, fv = fills(M['slots'], un['modules'], bool(r['prod']) and (M['allowed'] or {}).get('productivity', True), pr, tol)
        G = [('none', 0, 0, w0, None, None, 0., 0., 0., 0.) for w0 in [M['w'] * (M['h'] + 4)]]; g = [(0., 0., 0., 0., G[0][3])]
        for lay, seen, share, floor in layouts(M['w'], M['h'])[1:]:
            for bq in un['beacons']:
                if f'beacon|{bq}' not in pr: continue
                for x in un['modules']:
                    if S['modules'][x[0]]['cat'] not in ('speed', 'efficiency') or '|'.join(x) not in pr: continue
                    z = S['modules'][x[0]][x[1]]; f = 2 * seen * profile(seen) * EFF[bq]; c = share * (pr[f'beacon|{bq}'] + 2 * pr['|'.join(x)]); fl = floor + 9 * share; G.append((lay, seen, share, fl, bq, x, f * z.get('speed', 0), f * z.get('consumption', 0), share * B[bq]['usage'], c)); g.append((-G[-1][6], G[-1][7], G[-1][8], c, fl))
        count = len(F) * len(G) * sum(f'{m}|{q}' in pr for q in qs); total += count; G = [G[i] for i in front(squash(np.array(g), tol, (0, 1)))]
        solid = sum(i['amount'] for i in r['i'] if i['type'] == 'item'); goods = sum(o.get('amount', 0) * o.get('independent_probability', 1) * (o['shared_probability']['max'] - o['shared_probability']['min']) for o in r['o'] if o['type'] == 'item'); doors = (LAY.get(f"{M['w']}x{M['h']}") or LAY['3x3'])['doors']
        for q in qs:
            if f'{m}|{q}' not in pr: continue
            v0, o0 = len(V), len(out)
            made = 1 + np.minimum(3, base - fv[:, 2])
            for lay, seen, share, fl, bq, bx, es, ec, bp, c in G:
                rate = M[q]['speed'] * (1 + np.maximum(-.8, -fv[:, 0] + es)) / r['t']; co = M[q]['usage'] * (1 + np.maximum(-.8, fv[:, 1] + ec)) + M['drain'] + bp; cap = pr[f'{m}|{q}'] + fv[:, 3] + c; al = lay[:5] == 'alone'; most = min((doors if al else 2 * M['w']) * un.get('hand', 1e9), (4 if al else 2) * un.get('belt', 1e9)) / (solid + goods * made); part = np.minimum(1, most / rate); co = (co - M['drain'] - bp) * part + M['drain'] + bp; rate = rate * part; pp = rate * made
                V.append(np.column_stack([1 / made, co / pp, fl / pp, cap / pp])); out += [(m, q, i, lay, seen, share, bq, bx, rate[i], made[i], co[i], fl, cap[i], F[i]) for i in range(len(F))]
            X = np.vstack(V[v0:]); k = front(np.log(X), math.log1p(tol / 2)) if pick is None else [int((X @ pick).argmin())]; V[v0:] = [X[k]]; out[o0:] = [out[o0 + i] for i in k]
    if not V: return []
    V = np.vstack(V); ids = front(np.log(V), math.log1p(tol / 2)) if pick is None else [int((V @ pick).argmin())]; W = []
    for i in ids:
        m, q, _, lay, seen, share, bq, bx, rate, made, co, fl, cap, F = out[i]; st = {(m, q): 1.}
        for x, k in F: st[x] = st.get(x, 0) + k
        if seen: st['beacon', bq] = share; st[bx] = st.get(bx, 0) + 2 * share
        W.append({'recipe': recipe, 'machine': m, 'quality': q, 'modules': F, 'layout': lay, 'beacons': seen, 'beacon quality': bq, 'beacon modules': bx, 'rate': float(rate), 'made': float(made), 'power': float(co), 'floor': float(fl), 'price': float(cap), 'stock': st, 'per': tuple(map(float, V[i]))})
    if W: W[0]['tried'] = total
    return W
def column(w):
    """One machine running this way, for a planner: ({item: net amount a second}, watts, {(thing, quality): how many it holds while it runs}, tiles)."""
    r = RC[w['recipe']]; f = {}
    for i in r['i']: f[i['name']] = f.get(i['name'], 0) - i['amount'] * w['rate']
    for o in r['o']:
        s = o['shared_probability']; n = o['amount'] * o['independent_probability'] * (s['max'] - s['min']); f[o['name']] = f.get(o['name'], 0) + (n + max(0, n - o.get('ignored_by_productivity', 0)) * (w['made'] - 1)) * w['rate']
    return f, w['power'], w['stock'], w['floor']
def cheapest(recipe, un, inputs, energy, floor, money):
    """The one best way for given prices: inputs (value of what one craft takes), energy (a joule), floor (a tile for the time counted), money (one unit of un['price'], likewise).
    For a planner that asks for a new column: put its own dual prices of the things in stock into un['price']."""
    W = ways(recipe, un, pick=np.array([inputs, energy, floor, money])); return W[0] if W else None
def supported(W, draws=20000, seed=1):
    """The ways of W that are the cheapest for some price of inputs, energy, floor and money: all that a linear program with fixed prices could ever choose."""
    A = np.array([w['per'] for w in W]); r = np.random.default_rng(seed); P = np.exp(r.uniform(-7, 7, (draws, 4))) / A.min(0); return [W[i] for i in sorted({int(j) for a in range(0, draws, 500) for j in (P[a:a + 500] @ A.T).argmin(1)})]
def value(w, un, H=10., floor=0.0, energy=2.5e-7):
    """Raw items a craft's worth of product costs by this way: inputs, energy, and what stands there written off over H hours (floor: raw items a tile)."""
    r = RC[w['recipe']]; inp = sum(i['amount'] * un['price'].get(i['name'] + '|normal', {'water': 0, 'steam': 0}.get(i['name'], 0)) for i in r['i']); a, e, f, c = w['per']; return inp * a + e * energy + (c + f * floor) / (H * 3600)
def best(recipe, un, **k):
    W = ways(recipe, un); return min(W, key=lambda w: value(w, un, **k)) if W else None
def say(w): return f"{w['machine']} {w['quality']}, " + (' + '.join(f"{k} {m[0].replace('-module', '')} {m[1]}" for m, k in w['modules']) or 'no modules') + (f"; {w['layout']}: {w['beacons']:.3g} beacons {w['beacon quality']} with {w['beacon modules'][0].replace('-module', '')} {w['beacon modules'][1]}" if w['beacons'] else '; no beacons')

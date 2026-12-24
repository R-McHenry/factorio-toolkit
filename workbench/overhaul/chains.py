"""How deep do recipes go? Reads a data dump. For each science pack: how many different items and fluids are under it, how
many steps down it reaches, and what share of the recipes on the way need fluids, give by-products, or have rivals."""
import json, sys, functools, collections
def L(v): return v if isinstance(v, list) else list(v.values()) if isinstance(v, dict) else []
def load(p):
    d = json.load(open(p)); R = {}
    for n, r in d['recipe'].items():
        if r.get('hidden') or r.get('parameter') or 'recycling' in n: continue
        i = {x['name']: x.get('amount', 1) for x in L(r.get('ingredients'))}; o = {x['name']: (x.get('amount') or (x.get('amount_min', 1) + x.get('amount_max', 1)) / 2) * x.get('probability', 1) for x in L(r.get('results'))}
        fl = {x['name'] for x in L(r.get('ingredients')) + L(r.get('results')) if x.get('type') == 'fluid'}
        if o: R[n] = dict(i=i, o=o, fluid=fl, t=r.get('energy_required', 0.5), cat=r.get('categories') or [r.get('category', 'crafting')])
    raw = set()
    for x in d.get('resource', {}).values():
        m = x.get('minable') or {}; raw |= {y['name'] for y in L(m.get('results'))} | ({m['result']} if 'result' in m else set())
    raw |= {'water', 'steam', 'wood', 'coal', 'stone'}; return d, R, raw
if __name__ == '__main__':
    for p in sys.argv[1:]:
        d, R, raw = load(p); by = collections.defaultdict(list)
        for n, r in R.items():
            for o in r['o']: by[o].append(n)
        print(f'{p}: {len(R)} recipes, {len(by)} things made, {len(raw)} raw; with fluids {sum(1 for r in R.values() if r["fluid"])}, several results {sum(1 for r in R.values() if len(r["o"]) > 1)}, things made by two or more recipes {sum(1 for v in by.values() if len(v) > 1)}')
        # the least steps down from each thing: worked out from raw things upward
        dep = {x: 0 for x in raw}; how = {}
        for _ in range(200):
            ch = False
            for n, r in R.items():
                if all(q in dep for q in r['i']):
                    c = 1 + max([dep[q] for q in r['i']] or [0])
                    for o in r['o']:
                        if o not in raw and c < dep.get(o, 1e9): dep[o] = c; how[o] = n; ch = True
            if not ch: break
        packs = sorted({q for t in L(d.get('lab')) for q in t.get('inputs', [])}); rows = []
        for q in packs:
            if q not in how: continue
            S = set(); T = [q]
            while T:
                x = T.pop()
                if x in S or x in raw: continue
                S.add(x); T += R[how[x]]['i']
            RR = {how[x] for x in S}; rows.append((dep[q], len(S), sum(1 for n in RR if R[n]['fluid']), sum(1 for n in RR if len(R[n]['o']) > 1), sum(1 for x in S if len(by[x]) > 1), q))
        for r in sorted(rows)[:14]: print('  steps %2d, things %3d, fluid recipes %2d, by-products %2d, with rivals %2d  %s' % r)

"""The recipe book of a mod set, for the search: which recipes may be used, on which machine, and what each thing costs
to make from the raw things given, so that rivals can be compared. Tiles of machine per (item a second) is the measure."""
import collections, functools, heapq, json, math, os
from fk.facts.catalog import Catalog
HERE = os.path.dirname(os.path.abspath(__file__)); CAT = Catalog.load()
_d = json.load(open(HERE + '/run/write/script-output/data-raw-dump.json')); HIDDEN = {n for n, r in _d['recipe'].items() if r.get('hidden')} | {n for n, r in _d['recipe'].items() if r.get('subgroup') == 'fill-barrel' or 'barrel' in n}
_ents = json.load(open(HERE + '/fk/fk/facts/data/packs/bobang/catalog.json'))['entities']
FLUID = set(_d['fluid'])
class R:                                                                        # one recipe on its machine
    def __init__(self, r, m):
        self.name = r['name']; self.t = r['energy']; self.machine, self.w, self.h, self.speed, watts = m; self.fuel = 'coal' if watts else None
        am = lambda x: (x['amount'] if 'amount' in x else (x['amount_min'] + x['amount_max']) / 2) * x.get('probability', 1)
        self.i = {}; self.o = {}
        for x in r['ingredients']: self.i[x['name']] = self.i.get(x['name'], 0) + am(x)
        if watts: self.i['coal'] = self.i.get('coal', 0) + watts * self.t / self.speed / 4e6     # a burner eats coal, 4 MJ each
        for x in r['products']: self.o[x['name']] = self.o.get(x['name'], 0) + am(x)
    def rate(self, p, n=1): return n * self.speed / self.t * self.o[p]          # of product p, from n machines
    def count(self, p, rate): return max(1, math.ceil(rate / self.rate(p) - 1e-6))
def _machines():
    """The smallest-step electric machine for each kind of craft."""
    best = {}
    for e in _ents:
        if not e.get('crafting_categories') or (e.get('energy') or {}).get('source') not in ('electric', 'burner') or not e.get('placed_by'): continue
        if e['type'] not in ('assembling-machine', 'furnace'): continue
        for k in e['crafting_categories']:
            burn = e['energy']['usage_w'] if e['energy']['source'] == 'burner' else 0; m = bool(burn), e['crafting_speed'], e['tile_width'] * e['tile_height'], e['name']
            if k not in best or m < best[k][0]: best[k] = m, (e['name'], e['tile_width'], e['tile_height'], e['crafting_speed'], burn)
    return {k: v[1] for k, v in best.items()}
MACHINE = _machines(); MACHINE['smelting'] = next((e['name'], 3, 3, e['crafting_speed'], 0) for e in _ents if e['name'] == 'electric-furnace')
BOOK = {}
for r in CAT.recipes():
    if r['name'] in HIDDEN or 'recycling' in r['name']: continue
    ms = [MACHINE[k] for k in r.get('categories') or [r['category']] if k in MACHINE]
    if ms and r['ingredients'] and r['products']: BOOK[r['name']] = R(r, min(ms, key=lambda m: (m[1] * m[2] / m[3], m)))
BY = collections.defaultdict(list)
for r in BOOK.values():
    for p in r.o:
        if p not in r.i: BY[p].append(r)
def costs(raw):
    """{thing: tiles of machine for one a second}, the least there is, and the recipe that gives it."""
    c = {p: 0.0 for p in raw}; how = {}; best = {p: 0.0 for p in raw}; done = set(); heap = [(0.0, p) for p in raw]; wait = {r.name: len(r.i) for r in BOOK.values()}; use = collections.defaultdict(list)
    for r in BOOK.values():
        for q in r.i: use[q].append(r)
    while heap:                                                                 # cheapest first; a thing is settled before it is used, so no chain goes round
        v, p = heapq.heappop(heap)
        if p in done: continue
        done.add(p); c[p] = v
        for r in use[p]:
            wait[r.name] -= 1
            if wait[r.name]: continue
            for o in r.o:
                if o in done or o in r.i: continue
                w = worth(r, o, c)
                if w < best.get(o, 1e18): best[o] = w; how[o] = r.name; heapq.heappush(heap, (w, o))
    return c, {p: h for p, h in how.items() if p in done}
def worth(r, p, c): return (r.t / r.speed * (r.w * r.h + 14) + sum(c.get(q, 1e9) * a for q, a in r.i.items()) + 1.5 * (len(r.i) + 3 * len(r.o) - 4)) / r.o[p]
def rivals(p, c, keep=3, within=2.5):
    v = sorted((worth(r, p, c), r.name) for r in BY[p]); return [BOOK[n] for x, n in v[:keep] if x <= within * v[0][0] and x < 1e8]
def demand(targets, raw, how):
    """How much of each thing the cheapest plan wants in all: {thing: a second}, sharing what is made."""
    D = collections.Counter(); T = [(p, r) for p, r in targets]; steps = 0
    while T:
        p, r = T.pop(); D[p] += r; steps += 1
        if steps > 100000: raise RuntimeError(f'the chain goes round through {p}')
        if p not in raw:
            q = BOOK[how[p]]; T += [(x, a * r / q.o[p]) for x, a in q.i.items()]
    return D
if __name__ == '__main__':
    import sys
    raw = set(sys.argv[2].split(',')); c, how = costs(raw); D = demand([(sys.argv[1], float(sys.argv[3]))], raw, how)
    for p in sorted(D, key=lambda p: -c[p]):
        if p in raw: print(f'  raw {p}{"~" if p in FLUID else ""} {D[p]:.2f}/s'); continue
        r = BOOK[how[p]]; print(f'  {p}{"~" if p in FLUID else ""} {D[p]:.2f}/s: {r.count(p, D[p])} x {r.machine} {r.w}x{r.h} [{r.name}] from {", ".join(f"{a:g} {q}" + ("~" if q in FLUID else "") for q, a in r.i.items())}; also {[q for q in r.o if q != p]}; rivals {[x.name for x in rivals(p, c)][1:]}')

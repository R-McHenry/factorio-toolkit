"""A factory that builds itself, as one linear program over time (base game, to a rocket).

Time is cut into steps. In each step the program chooses, as real numbers, how many machines of each kind stand, which
recipes they run, what the player makes and mines by hand, what gets built, and how far each technology gets. Everything
goes through one stock. It is a *relaxation*: nothing has a place, belts take no time, a machine changes recipe for free.
So with the same figures no real run can be faster. What a machine costs beyond itself (belts, hands, poles, the player's
time to put them down) is a table, ``WITH``: the one place where space comes in."""
import collections, json, math, os, sys, time
import numpy as np, highspy
from scipy.sparse import csc_matrix
D = json.load(open('/home/user/work/overhaul/van/write/script-output/data-raw-dump.json'))
L = lambda v: v if isinstance(v, list) else list(v.values()) if isinstance(v, dict) else []
FUEL = {'coal': 4e6, 'wood': 2e6}
#: kind -> (speed, electric W, burner W, the recipe categories it runs)
KIND = {'burner-mining-drill': (0.25, 0, 150e3, ('mine',)), 'electric-mining-drill': (0.5, 90e3, 0, ('mine',)), 'pumpjack': (1, 90e3, 0, ('oil',)),
        'stone-furnace': (1, 0, 90e3, ('smelting',)), 'steel-furnace': (2, 0, 90e3, ('smelting',)), 'electric-furnace': (2, 186e3, 0, ('smelting',)),
        'assembling-machine-1': (0.5, 77.5e3, 0, ('crafting', 'basic-crafting', 'advanced-crafting')), 'assembling-machine-2': (0.75, 155e3, 0, ('crafting', 'basic-crafting', 'advanced-crafting', 'crafting-with-fluid')),
        'chemical-plant': (1, 217e3, 0, ('chemistry',)), 'oil-refinery': (1, 434e3, 0, ('oil-processing',)), 'lab': (1, 62e3, 0, ('lab',)), 'rocket-silo': (1, 258e3, 0, ('rocket-building',)), 'offshore-pump': (1, 0, 0, ('water',)), 'steam-engine': (1, 0, 0, ('power',))}
#: machines the player feeds and empties by hand: no belts, but they take the player's time
ITEM = {'hand-fed drill': 'burner-mining-drill', 'hand-fed furnace': 'stone-furnace'}
#: what kind of run it is: seconds for each thing placed (0.5 a person, 1/60 a scripted run, 0 the limit of production alone)
ACT = float(os.environ.get('ACT', 0.5))
TEND = ACT / 10                    # seconds of the player for each second one of them works
for _k, _i in ITEM.items(): KIND[_k] = KIND[_i]
#: what goes down with a machine, and how many things that is for the player to place
WITH = {'burner-mining-drill': {'transport-belt': 4, 'inserter': 1}, 'electric-mining-drill': {'transport-belt': 3, 'small-electric-pole': 0.5}, 'stone-furnace': {'inserter': 2, 'transport-belt': 4, 'small-electric-pole': 0.5}, 'steel-furnace': {'inserter': 2, 'transport-belt': 4, 'small-electric-pole': 0.5},
        'electric-furnace': {'inserter': 2, 'transport-belt': 6, 'small-electric-pole': 0.5}, 'assembling-machine-1': {'inserter': 3, 'transport-belt': 8, 'small-electric-pole': 1}, 'assembling-machine-2': {'inserter': 3, 'transport-belt': 8, 'small-electric-pole': 1},
        'chemical-plant': {'inserter': 2, 'transport-belt': 6, 'pipe': 8, 'small-electric-pole': 1}, 'oil-refinery': {'pipe': 30, 'small-electric-pole': 1}, 'pumpjack': {'pipe': 20, 'small-electric-pole': 2}, 'lab': {'inserter': 2, 'transport-belt': 4, 'small-electric-pole': 0.5},
        'steam-engine': {'boiler': 0.5, 'offshore-pump': 0.05, 'pipe': 2, 'inserter': 0.5, 'transport-belt': 1}}
#: the least a machine can do with: one inserter for each input or output it does not handle itself, belts shared by the rows on both sides.
#: Counted on paper from the sizes of the machines, not from layouts that were built.
LEAN = {'burner-mining-drill': {'transport-belt': 1, 'inserter': 1}, 'electric-mining-drill': {'transport-belt': 1.5, 'small-electric-pole': 0.5}, 'stone-furnace': {'inserter': 2, 'transport-belt': 2, 'small-electric-pole': 0.33},
        'steel-furnace': {'inserter': 2, 'transport-belt': 2, 'small-electric-pole': 0.33}, 'electric-furnace': {'inserter': 2, 'transport-belt': 3, 'small-electric-pole': 0.5}, 'assembling-machine-1': {'inserter': 2, 'transport-belt': 3, 'small-electric-pole': 0.5},
        'assembling-machine-2': {'inserter': 2, 'transport-belt': 3, 'small-electric-pole': 0.5}, 'chemical-plant': {'inserter': 2, 'transport-belt': 3, 'pipe': 2, 'small-electric-pole': 0.5}, 'oil-refinery': {'pipe': 10, 'small-electric-pole': 0.5},
        'pumpjack': {'pipe': 10, 'small-electric-pole': 1}, 'lab': {'inserter': 1, 'transport-belt': 1.5, 'small-electric-pole': 0.33}, 'steam-engine': {'boiler': 0.5, 'offshore-pump': 0.05, 'inserter': 0.5, 'transport-belt': 0.75}}
#: `none`: items are where they are wanted at once
WITH = {'full': WITH, 'lean': LEAN, 'none': {'steam-engine': {'boiler': 0.5, 'offshore-pump': 0.05}}}[os.environ.get('INFRA', 'lean')]
if os.environ.get('INFRA') == 'none': TEND = 0.0
START = {'iron-plate': 8, 'wood': 1, 'burner-mining-drill': 1, 'stone-furnace': 1}
OIL = 20.0                         # crude a second from one pumpjack (a 200% field)
class Tech: pass
def closure(goal):
    T = D['technology']; S = set(); st = [goal]
    while st:
        k = st.pop()
        if k not in S: S.add(k); st += L(T[k].get('prerequisites'))
    return S
def recipes(techs):
    """{name: (ingredients, products, seconds, categories, the tech that opens it or None)}"""
    R = {}; opens = {}
    for k in techs:
        for e in L(D['technology'][k].get('effects')):
            if e.get('type') == 'unlock-recipe': opens.setdefault(e['recipe'], k)
    for n, r in D['recipe'].items():
        if (r.get('enabled') is False and n not in opens) or r.get('hidden') or r.get('parameter') or 'barrel' in n: continue
        R[n] = ({x['name']: x['amount'] for x in L(r.get('ingredients'))}, {x['name']: x.get('amount', 1) * x.get('probability', 1) for x in L(r.get('results'))}, r.get('energy_required', 0.5), tuple(r.get('categories') or [r.get('category', 'crafting')]), None if r.get('enabled') is not False else opens.get(n))
    for o in ('iron-ore', 'copper-ore', 'coal', 'stone'): R['mine ' + o] = ({}, {o: 1}, 1, ('mine',), None)
    R['pump oil'] = ({}, {'crude-oil': OIL}, 1, ('oil',), 'oil-gathering'); R['pump water'] = ({}, {'water': 1200}, 1, ('water',), 'steam-power')
    return R
class Plan:
    def __init__(self, goal, techs, dts, act=ACT, rate_goal=None, extra=WITH, keep=None, hand=1.0, early=False, big=400):
        # `early`: what is put down or learned in a step counts for all of that step. No real run can do better, so the answer is a true bound.
        self.dt = dts; n = len(dts); self.n = n; self.techs = sorted(techs); R = recipes(techs)
        want = set(goal) | set(KIND) | {i for w in extra.values() for i in w} | {i['name'] if isinstance(i, dict) else i[0] for k in techs if D['technology'][k].get('unit') for i in D['technology'][k]['unit']['ingredients']} | {'lab', 'coal'} | {(D['technology'][k].get('research_trigger') or {}).get('item') for k in techs} - {None}
        want = {w for w in want if isinstance(w, str)}; use = {}; ch = True
        while ch:
            ch = False
            for r, v in R.items():
                if r not in use and any(o in want for o in v[1]) and not (r == 'wooden-chest'): use[r] = v; want |= set(v[0]); ch = True
        self.R = use; self.items = sorted(want | {o for v in use.values() for o in v[1]}); self.col = {}; self.cost = []; self.lo = []; self.hi = []; self.int = []
        A = self.A = []; self.rlo = []; self.rhi = []; self.rname = []
        def var(k, lo=0.0, hi=math.inf, integer=False): self.col[k] = len(self.lo); self.lo.append(lo); self.hi.append(hi); self.int.append(integer); return self.col[k]
        def row(terms, lo, hi, name=None): i = len(self.rlo); self.rlo.append(lo); self.rhi.append(hi); self.rname.append(name); [A.append((i, self.col[k] if not isinstance(k, int) else k, c)) for k, c in terms if c]; return i
        self.var, self.row = var, row; T = D['technology']; kinds = [k for k in KIND if k in self.items]
        run = [(r, k) for r, v in use.items() for k in kinds if set(v[3]) & set(KIND[k][3])]; hands = [r for r, v in use.items() if ({'crafting', 'basic-crafting'} & set(v[3])) and not any(D['fluid'].get(i) for i in v[0])]
        self.run, self.kinds, self.hands = run, kinds, hands; self.goal = goal
        opens = {v[4] for v in use.values() if v[4]}
        for t in range(n):
            for i in self.items: var(('S', i, t))
            for k in kinds: var(('N', k, t)); var(('put', k, t))
            for r, k in run: var(('x', r, k, t))
            for r in hands: var(('h', r, t))
            for o in ('iron-ore', 'copper-ore', 'coal', 'stone', 'wood'): var(('dig', o, t))
            for k in self.techs: var(('f', k, t), 0, 1); var(('z', k, t), 0, 1, k in opens)
            var(('burn', 'coal', t)); var(('burn', 'wood', t))
        for i in self.items: var(('S', i, n))
        self.bal = {}
        for t in range(n):
            dt = dts[t]; out = collections.defaultdict(list)
            for r, k in run:
                i, o, sec, _, _ = use[r]; c = KIND[k][0] * dt / sec
                for q, a in i.items(): out[q].append((('x', r, k, t), -a * c))
                for q, a in o.items(): out[q].append((('x', r, k, t), a * c))
            for r in hands:
                i, o, sec, _, _ = use[r]
                for q, a in i.items(): out[q].append((('h', r, t), -a / sec))
                for q, a in o.items(): out[q].append((('h', r, t), a / sec))
            for o in ('iron-ore', 'copper-ore', 'coal', 'stone', 'wood'): out[o].append((('dig', o, t), 0.5 if o != 'wood' else 4.0))   # a second of digging
            for f in FUEL: out[f].append((('burn', f, t), -1))
            for k in kinds:
                out[ITEM.get(k, k)].append((('put', k, t), -1))
                for q, a in extra.get(k, {}).items(): out[q].append((('put', k, t), -a))
            for k in self.techs:
                u = T[k].get('unit')
                if u:
                    for g in u['ingredients']: g = (g['name'], g['amount']) if isinstance(g, dict) else g; out[g[0]].append((('f', k, t), -g[1] * u['count']))
            for i in self.items: self.bal[i, t] = row([(('S', i, t), 1), (('S', i, t + 1), -1)] + out[i], 0, 0 if D['item'].get(i) or D['fluid'].get(i) or 1 else math.inf)
            for k in kinds:
                if t + 1 < n: row([(('N', k, t + 1), 1), (('N', k, t), -1), (('put', k, t), -1)], 0, 0)
                if k not in ('lab', 'steam-engine'): row([(('x', r, q, t), 1) for r, q in run if q == k] + [(('N', k, t), -1)] + ([(('put', k, t), -1)] if early else []), -math.inf, 0, ('machines', k, t))
            row([(('f', k, t), T[k]['unit']['count'] * T[k]['unit']['time']) for k in self.techs if T[k].get('unit')] + [(('N', 'lab', t), -dt)] + ([(('put', 'lab', t), -dt)] if early else []), -math.inf, 0, ('machines', 'lab', t))
            row([(('x', r, k, t), KIND[k][1] / 1e6) for r, k in run] + [(('N', 'steam-engine', t), -0.9)] + ([(('put', 'steam-engine', t), -0.9)] if early else []) + ([(('N', 'lab', t), 0.062)]), -math.inf, 0, ('power', t))
            row([(('x', r, k, t), (KIND[k][2] + KIND[k][1]) * dt / 1e6) for r, k in run] + [(('N', 'lab', t), 0.062 * dt)] + [(('burn', f, t), -v / 1e6) for f, v in FUEL.items()], -math.inf, 0, ('fuel', t))
            row([(('h', r, t), 1) for r in hands], -math.inf, dt * hand, ('hand craft', t))
            row([(('dig', o, t), 1) for o in ('iron-ore', 'copper-ore', 'coal', 'stone', 'wood')] + [(('put', k, t), act * (1 + sum(extra.get(k, {}).values()))) for k in kinds] + [(('x', r, k, t), TEND * dt) for r, k in run if k in ITEM], -math.inf, dt, ('player', t))
            for k in self.techs:
                row([(('z', k, t), 1)] + [(('f', k, s), -1) for s in range(t + bool(early))], -math.inf, 0)
                if t: row([(('z', k, t), 1), (('z', k, t - 1), -1)], 0, math.inf)
                for p in L(T[k].get('prerequisites')): row([(('f', k, t), 1), (('z', p, t), -1)], -math.inf, 0)
                g = T[k].get('research_trigger')
                if g and g.get('item'):                                          # opened by making something
                    mk = [((('x', r, q, s)), use[r][1][g['item']] * KIND[q][0] * dts[s] / use[r][2]) for r, q in run if g['item'] in use[r][1] for s in range(t + 1)] + [(('h', r, s), use[r][1][g['item']] / use[r][2]) for r in hands if g['item'] in use[r][1] for s in range(t + 1)]
                    row([(('f', k, s), g.get('count', 1)) for s in range(t + 1)] + [(a, -b) for a, b in mk], -math.inf, 0)
        for k in self.techs: row([(('f', k, t), 1) for t in range(n)], -math.inf, 1)
        self.big = {}
        for t in range(n):                                                       # a closed recipe does not run
            for r, v in use.items():
                if v[4]:
                    for q, k in run:
                        if q == r: self.big[r, k, t] = row([(('x', r, k, t), 1), (('z', v[4], t), -big)], -math.inf, 0)
                    if r in hands: row([(('h', r, t), 1), (('z', v[4], t), -dts[t] * hand)], -math.inf, 0)
        for i in self.items: self.fix(('S', i, 0), START.get(i, 0) if i not in ('burner-mining-drill', 'stone-furnace') else 0)
        for k in kinds: self.fix(('N', k, 0), START.get(ITEM[k], 0) if k in ITEM else 0)
        self.done = var(('done',), 0, 1)
        for i, a in goal.items():
            if i in self.techs: row([(('f', i, t), 1) for t in range(n)] + [(('done',), -1)], 0, math.inf)
            else: row([(('S', i, n), 1), (('done',), -a)], 0, math.inf)
    def fix(self, k, v): c = self.col[k]; self.lo[c] = self.hi[c] = v
    def solve(self, integer=False, limit=60, log=False, hint=None):
        h = highspy.Highs(); h.setOptionValue('output_flag', log); h.setOptionValue('threads', 1); h.setOptionValue('time_limit', float(limit)); n = len(self.lo); m = len(self.rlo)
        a = np.array(self.A); M = csc_matrix((a[:, 2], (a[:, 0].astype(int), a[:, 1].astype(int))), shape=(m, n)); lp = highspy.HighsLp(); inf = highspy.kHighsInf; f = lambda v: np.array([inf if x == math.inf else -inf if x == -math.inf else x for x in v], float)
        lp.num_col_, lp.num_row_ = n, m; c = np.zeros(n); c[self.done] = -1.0; lp.col_cost_ = c; lp.col_lower_, lp.col_upper_, lp.row_lower_, lp.row_upper_ = f(self.lo), f(self.hi), f(self.rlo), f(self.rhi)
        lp.a_matrix_.format_ = highspy.MatrixFormat.kColwise; lp.a_matrix_.start_, lp.a_matrix_.index_, lp.a_matrix_.value_ = M.indptr, M.indices, M.data
        if integer: lp.integrality_ = [highspy.HighsVarType.kInteger if i else highspy.HighsVarType.kContinuous for i in self.int]
        h.passModel(lp); t = time.time(); h.run(); s = h.getSolution(); self.v = np.array(s.col_value); self.dual = np.array(s.row_dual) if not integer else None; self.status = h.modelStatusToString(h.getModelStatus()); self.secs = time.time() - t; return self.v[self.done] if len(self.v) else 0
    def g(self, *k): return self.v[self.col[k]]
def grid(total, n, r=1.0):
    """n steps that together last ``total`` seconds, each ``r`` times the one before."""
    a = np.array([r ** i for i in range(n)]); return list(a / a.sum() * total)
if __name__ == '__main__':
    goal = {'automation-science-pack': 100}; T = closure('automation-science-pack') | closure('automation')
    for total in (600, 900, 1200):
        P = Plan({'automation': 1}, closure('automation'), grid(total, 24)); d = P.solve(); print(total, f'{len(P.lo)} columns {len(P.rlo)} rows', P.status, f'done {d:.3f}', f'{P.secs:.1f} s')

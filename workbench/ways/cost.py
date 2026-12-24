"""What an item of each quality costs, by linear program: every recipe x quality of the inputs x machine x module fill is a column, recycling too.
Cost = raw items (ore, scrap, coal, stone, fruit 1 each; crude oil, brine, fluorine 0.1 a unit; water, lava, ammonia free) + machine time, where a second of a
machine costs its own price and its modules' price written off over H hours, plus its power. The prices of machines and modules come from the same LP, repeated."""
import json, os, sys, time, highspy, numpy as np
from rules import R as S, QS, LV, effects, speed, power
HERE = os.path.dirname(os.path.abspath(__file__)); RC = json.load(open(HERE + '/recipes.json')); D = None
CHAIN = .1; COAL = 4e6; ENERGY = 1 / COAL                       # raw items a joule: coal burned for its full heat
FREE = {'water': 0, 'lava': 0, 'ammoniacal-solution': 0, 'steam': 0, 'crude-oil': .1, 'lithium-brine': .1, 'fluorine': .1, 'yumako': 1, 'jellynut': 1, 'wood': 1, 'biter-egg': 1, 'pentapod-egg': 1, 'spoilage': .1}
ORE = {'iron-ore': 1, 'copper-ore': 1, 'coal': 1, 'stone': 1, 'calcite': 1, 'scrap': .5, 'tungsten-ore': 5, 'uranium-ore': 2}   # item: mining time (read from the data below)
def data():
    global D
    if D is None:
        d = json.load(open('/home/user/work/timeplan/sa/write/script-output/data-raw-dump.json')); L = lambda v: v if isinstance(v, list) else list(v.values()) if isinstance(v, dict) else []
        D = {'cats': {n: L(p.get('crafting_categories')) for t in ('assembling-machine', 'furnace', 'rocket-silo') for n, p in d[t].items()}, 'ore': {n: d['resource'][n]['minable']['mining_time'] for n in ORE}}
    return D
def amount(o):
    a = o['amount'] if 'amount' in o else (o['amount_min'] + o['amount_max']) / 2; s = o.get('shared_probability') or {'min': 0, 'max': 1}
    return (a + (o.get('extra_count_fraction') or 0)) * o.get('independent_probability', 1) * (s['max'] - s['min']), o.get('ignored_by_productivity', 0)
def climb(q, chance, top):
    """Where a product of quality q goes: chance to step up, a tenth of that for each further step, up to the best unlocked."""
    i = QS.index(q); t = QS.index(top); chance = min(1, chance); out = [0.] * 5
    if i >= t or chance <= 0: out[i] = 1.; return out
    out[i] = 1 - chance; p = chance
    for j in range(i + 1, t + 1): out[j] = p * (1 - CHAIN if j < t else 1); p *= CHAIN
    return out
class Stage:
    def __init__(s, name, machines, mq, quality, prod, top, H=10, seed=None):
        """machines: names; mq: their quality; quality, prod: (module, quality); top: best quality unlocked; H: hours to write machines off over."""
        s.name, s.machines, s.mq, s.Q, s.P, s.top, s.H = name, machines, mq, quality, prod, top, H; s.cols = []; s.price = dict(seed or {}); s.build()
    def fills(s, m, prod, qual):
        n = S['machines'][m]['slots'] if m in S['machines'] else {'electric-mining-drill': 3, 'big-mining-drill': 4}[m]; out = [()]
        if n and prod and s.P: out += [(s.P,) * n]
        if n and qual and s.Q: out += [(s.Q,) * n]
        if n and prod and qual and s.P and s.Q: out += [(s.Q,) * k + (s.P,) * (n - k) for k in range(1, n)]
        return out
    def build(s):
        d = data(); T = QS.index(s.top) + 1; cat = {}
        for m in s.machines:
            for c in d['cats'].get(m, []): cat.setdefault(c, []).append(m)
        for n, r in RC.items():
            if r['hidden'] and 'recycling' not in r['cats'] or n in FREE or not r['o']: continue
            solid = [i for i in (r['i'] or []) if i['type'] == 'item']; ms = sorted({m for c in r['cats'] for m in cat.get(c, [])})
            for q in QS[:T] if solid else QS[:1]:
                for m in ms:
                    for f in s.fills(m, r['prod'], r['qual']):
                        e = effects(m, f, []); v = speed(m, s.mq, e); c = {}
                        for i in r['i'] or []: k = (i['name'], q if i['type'] == 'item' else 'normal'); c[k] = c.get(k, 0) - i['amount']
                        for o in r['o']:
                            a, ig = amount(o); a = a + max(0, a - ig) * min(3, e['productivity'])
                            for qq, p in zip(QS, climb(q, e['quality'], s.top) if o['type'] == 'item' and o.get('affected_by_quality', True) else [1 if x == (q if o['type'] == 'item' else 'normal') else 0 for x in QS]):
                                if p * a: c[o['name'], qq] = c.get((o['name'], qq), 0) + p * a
                        s.cols.append((n, q, m, f, c, r['t'] / v, power(m, s.mq, e), 0.))
        for o, t in d['ore'].items():
            for m, v, w in (('electric-mining-drill', .5, 9e4), ('big-mining-drill', 2.5, 3e5)):
                if m not in s.machines or (o == 'tungsten-ore' and m[0] == 'e'): continue
                for f in s.fills(m, True, True):
                    e = {'speed': 0, 'productivity': 0, 'quality': 0, 'consumption': 0}
                    for a, b in f:
                        for k, x in S['modules'][a][b].items(): e[k] = e.get(k, 0) + x
                    s.cols.append(('mine ' + o, 'normal', m, f, {(o, qq): p * (1 + e['productivity']) for qq, p in zip(QS, climb('normal', e['quality'], s.top)) if p}, t / (v * (1 + e['speed'])), w * (1 + e['consumption']), 1.))
        for i, p in FREE.items(): s.cols.append(('take ' + i, 'normal', None, (), {(i, 'normal'): 1.}, 0., 0., p))
        # keep only what can be made from what is there
        have = set(); live = [False] * len(s.cols); go = True
        while go:
            go = False
            for j, c in enumerate(s.cols):
                if not live[j] and all(a > 0 or k in have for k, a in c[4].items()): live[j] = True; go = True; have |= {k for k, a in c[4].items() if a > 0}
        s.cols = [c for c, l in zip(s.cols, live) if l]; s.row = {k: i for i, k in enumerate(sorted(have))}; h = s.h = highspy.Highs(); h.setOptionValue('output_flag', False); h.setOptionValue('threads', 1)
        m = highspy.HighsLp(); m.num_col_ = len(s.cols); m.num_row_ = len(s.row); m.col_lower_ = np.zeros(m.num_col_); m.col_upper_ = np.full(m.num_col_, highspy.kHighsInf); m.row_lower_ = np.zeros(m.num_row_); m.row_upper_ = np.full(m.num_row_, highspy.kHighsInf)
        st, ix, va = [0], [], []
        for c in s.cols:
            for k, a in c[4].items(): ix.append(s.row[k]); va.append(a)
            st.append(len(ix))
        m.a_matrix_.format_ = highspy.MatrixFormat.kColwise; m.a_matrix_.start_ = np.array(st); m.a_matrix_.index_ = np.array(ix); m.a_matrix_.value_ = np.array(va, float); m.col_cost_ = s.costs(); h.passModel(m); s.goal = None
    def stand(s, m, f): return s.price.get((m, s.mq), 500.) + sum(s.price.get(x, 200.) for x in f)
    def costs(s): return np.array([c[7] + (c[5] * (s.stand(c[2], c[3]) / (s.H * 3600) + c[6] * ENERGY) if c[2] else 0) for c in s.cols])
    def reprice(s):
        c = s.costs(); s.h.changeColsCost(len(c), np.arange(len(c), dtype=np.int32), c)
    def one(s, item, q):
        """(cost, raw items, machine seconds, the columns used) of one item, or None if this stage cannot make it."""
        if (item, q) not in s.row: return None
        if s.goal is not None: s.h.changeRowBounds(s.goal, 0., highspy.kHighsInf)
        s.goal = s.row[item, q]; s.h.changeRowBounds(s.goal, 1., highspy.kHighsInf); s.h.run(); assert s.h.modelStatusToString(s.h.getModelStatus()) == 'Optimal', (item, q)
        x = np.array(s.h.getSolution().col_value); use = [(x[j], s.cols[j]) for j in np.nonzero(x > 1e-9)[0]]
        return float(s.h.getInfo().objective_function_value), float(sum(a * c[7] for a, c in use)), float(sum(a * c[5] for a, c in use)), use
    def settle(s, rounds=4):
        """The price of every machine and module used, from the LP itself, until it stops moving."""
        want = {(m, s.mq) for m in s.machines} | {x for x in (s.Q, s.P) if x}
        for r in range(rounds):
            new = {k: o[0] for k in sorted(want) if (o := s.one(*k))}; move = max(abs(new[k] / s.price.get(k, 1e-9) - 1) for k in new); s.price.update(new); s.reprice()
            if move < .02: break
        s.move = move; return s
A = ('assembling-machine-2', 'electric-furnace', 'chemical-plant', 'oil-refinery', 'electromagnetic-plant', 'recycler', 'electric-mining-drill', 'centrifuge')
BB = ('assembling-machine-3', 'foundry', 'biochamber', 'big-mining-drill', 'electric-furnace', 'chemical-plant', 'oil-refinery', 'electromagnetic-plant', 'recycler', 'electric-mining-drill', 'centrifuge')
STAGES = {'early': (A, 'normal', ('quality-module', 'normal'), ('productivity-module', 'normal'), 'rare'), 'middle': (BB, 'normal', ('quality-module-3', 'normal'), ('productivity-module-3', 'normal'), 'epic'),
          'unlock': (BB + ('cryogenic-plant',), 'normal', ('quality-module-3', 'normal'), ('productivity-module-3', 'normal'), 'legendary'),
          'late': (BB + ('cryogenic-plant',), 'legendary', ('quality-module-3', 'legendary'), ('productivity-module-3', 'legendary'), 'legendary')}
GOALS = ('electromagnetic-plant', 'assembling-machine-3', 'speed-module-3', 'productivity-module-3', 'beacon')
if __name__ == '__main__':
    name = sys.argv[1]; H = float(sys.argv[2]) if len(sys.argv) > 2 else 10; t = time.time(); s = Stage(name, *STAGES[name], H=H); print(name, len(s.cols), 'columns', len(s.row), 'rows'); s.settle(6); print('prices settled to', round(s.move, 4), round(time.time() - t, 1), 's'); out = {}
    for g in GOALS + (() if name == 'late' else ('speed-module', 'speed-module-2', 'productivity-module', 'productivity-module-2')) + ('foundry', 'cryogenic-plant', 'biochamber', 'chemical-plant', 'electric-furnace'):
        for q in QS:
            o = s.one(g, q)
            if o: out[f'{g}|{q}'] = [round(o[0], 2), round(o[1], 2), round(o[2], 1)]
    json.dump({'cost': out, 'price': {'|'.join(k): v for k, v in s.price.items()}, 'H': H}, open(f'cost-{name}-{H:g}.json', 'w'))
    for g in GOALS: print(g, {q: out.get(f'{g}|{q}') for q in QS if f'{g}|{q}' in out})
    print(round(time.time() - t, 1), 's')

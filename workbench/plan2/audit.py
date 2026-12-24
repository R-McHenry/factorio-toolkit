"""Check a saved plan without the matrix of lp.py: replay it from the game's data, item by item, and list every rule it breaks.
Also says what the plan builds and when."""
import collections, json, sys
from lp import *
def load(f, solve=True, **kw):
    g = json.load(open(f)); m = g['mode']
    if 'level' in g: from qworld import QWorld; w = QWorld(g['goal'], level=g['level'], fulgora=bool(g['fulgora']), wait=g['wait'], plate=g.get('plate', .05), modules='m' in m, beacons='b' in m, am3='3' in m, ban=('centrifuge', 'nuclear-reactor'))
    else: w = World(g.get('goal') or {'rocket-part': 100}, game=g.get('game', 'base'), modules='m' in m, beacons='b' in m, am3='3' in m, **kw)
    P = Plan(w, g['n'], g['act'], carry=g.get('carry', False)); P.dist = np.array(g.get('dist', np.zeros(g['n'])))
    P.keep = [set(map(tuple, k)) for k in g['keep']]
    if solve: P.solve(g['T'], g['dt'], exact=True)
    return w, P, g
def audit(w, P, T, eps=1e-6):
    """Everything recomputed from D (the dump), the names of the ways and the amounts: stocks, machines, modules, beacons, power, fuel, the player's time, technologies."""
    D = w.D; Tq = D['technology']; n = P.n; bad = collections.Counter(); S = collections.Counter(P.start); N = collections.Counter({'hand-fed drill': 1, 'hand-fed furnace': 1}); made = collections.Counter(); prog = collections.Counter(); known = set(); out = []; fl = D['fluid']; M = {m: D['module'][m]['effect'] for m in D['module']}; prof = D['beacon']['beacon']['profile']; worst = collections.Counter()
    opened = {}
    for k in Tq:
        for e in L(Tq[k].get('effects')):
            if e.get('type') == 'unlock-recipe': opened.setdefault(e['recipe'], set()).add(k)
    def fail(what, by, size=1.): 
        r = by / max(size, 1e-9)
        if r > 2e-4: bad[what] = max(bad[what], r)
    for t in range(n):
        for k in w.techs:
            if T.get(k, n) == t:
                if not all(p in known or T.get(p, n) == t for p in L(Tq[k].get('prerequisites'))): bad['order ' + k] = 1
                g = Tq[k].get('research_trigger')
                if g: i = g.get('item') or g['entities'][0]; fail('trigger ' + k, g.get('count', 1) - made[i], g.get('count', 1))
                else: fail('unfinished ' + k, w.need[k] - prog[k], w.need[k])
                if any(p not in known for p in L(Tq[k].get('prerequisites'))): bad['same step ' + k] = 1
        known |= {k for k in w.techs if T.get(k, n) == t}; dt = P.dt[t]; d = collections.Counter(); use = collections.Counter(); el = heat = hands = 0.; player = 0.; craft = 0.; gross = collections.Counter(); lb = sum(e['modifier'] for k in known for e in L(Tq[k].get('effects')) if e['type'] == 'laboratory-speed'); mb = sum(e['modifier'] for k in known for e in L(Tq[k].get('effects')) if e['type'] == 'mining-drill-productivity-bonus')
        for a, x in zip(P.ids[t], P.v[P.xo[t]:P.xo[t + 1]]):
            if x < 1e-9: continue
            r, k, f, _ = w.names[a]; v = w.R[r]; q = w.kinds[k]
            br, _, lev = r.partition('|')
            if br in D['recipe'] and D['recipe'][br].get('enabled') is False and not (opened.get(br, set()) | (set(v.get('also') or v['tech'] or ()) if br not in opened else set())) & known: bad['locked recipe ' + r] = 1
            if lev and 'quality-module' not in known: bad['quality before its technology'] = 1
            if r[:8] == 'recycle ' and 'fulgora back' not in known: bad['recycling too early'] = 1
            if r[:2] == 'T:' and (r[2:] in known or not all(p in known for p in L(Tq[r[2:]].get('prerequisites')))): bad['locked research ' + r] = 1
            tb = w.fills(r, k); own = dict(zip(w.modules, tb['first'][f])); allm = dict(zip(w.modules, tb['cnt'][f])); share, seen = tb['share'][f], tb['seen'][f]
            sp = sum(M[m].get('speed', 0) * c for m, c in own.items()); en = sum(M[m].get('consumption', 0) * c for m, c in own.items()); pr = sum(M[m].get('productivity', 0) * c for m, c in own.items()); qc = sum(M[m].get('quality', 0) * c for m, c in own.items())
            if sum(own.values()) > q['slots']: bad['slots'] = 1
            if seen:
                j = int(seen); pf = prof[j - 1] if j == seen else prof[j - 1] + (seen - j) * (prof[j] - prof[j - 1])
                for m in w.modules:
                    c = (allm[m] - own[m]) / share if share else 0; sp += c * seen * pf * 1.5 * M[m].get('speed', 0); en += c * seen * pf * 1.5 * M[m].get('consumption', 0); qc += c * seen * pf * 1.5 * M[m].get('quality', 0)
                    if c and M[m].get('productivity'): bad['productivity in a beacon'] = 1
            if pr and br in D['recipe'] and not D['recipe'][br].get('allow_productivity'): bad['productivity not allowed ' + r] = 1
            rate = q['speed'] * max(.2, 1 + sp + (lb if r[:2] == 'T:' else 0)) / v['sec'] * x; p = 1 + min(3, pr + q['base'] + (mb if r[:4] in ('mine', 'pump') and r != 'pump water' else 0)); full = rate * (sum(z for i, z in v['i'].items() if i not in fl and i not in FLOWS) + sum(z for i, z in v['o0'].items() if i not in fl) + p * sum(z for i, z in v['o'].items() if i not in fl and i not in FLOWS and i[:2] != 'T:'))
            tb_, rr, *_r = w.rates(r, k, P.bon(k, P.times(T)[2], t)); slow = float(rr[f]) * x / rate if rate else 1
            if slow > 1 + 1e-6: bad['faster than allowed ' + r] = 1
            rate *= slow; full *= slow
            for i, z in v['i'].items():
                if i not in FLOWS: d[i] -= z * rate
                else: heat -= z * rate if i == 'heat' else 0
            for i, z in v['o'].items():
                if i[:2] == 'T:': prog[i[2:]] += z * rate * p
                elif i in FLOWS: el += z * rate if i == 'elec' else 0; hands += z * rate if i == 'hand' else 0
                else:
                    a = z * rate * p; qc = min(1, max(0, qc)); b_, _, l_ = i.partition('|')
                    if v.get('roll') is None or qc == 0 or l_ == 'rare': got = {i: a}
                    elif l_ == 'uncommon': got = {i: a * (1 - qc), b_ + '|rare': a * qc}
                    else: got = {i: a * (1 - qc), b_ + '|uncommon': a * qc * .9, b_ + '|rare': a * qc * .1}
                    for i2, a2 in got.items(): d[i2] += a2; gross[i2] += a2
            for i, z in v['o0'].items(): d[i] += z * rate
            el -= (q['W'] * max(.2, 1 + en) * slow + share * 480e3) / 1e6 * x; heat -= q['burn'] * max(.2, 1 + en) / 1e6 * x; use[k] += x; use['beacon'] += share * x; player += q.get('tend', 0) * P.act * x
            if r[:4] not in ('mine', 'pump') and k not in ITEM and k not in ('steam-engine', 'nuclear-reactor', 'solar-panel', 'boiler', 'transport-belt', 'inserter', 'fast-inserter'): hands -= max(0, full - q['put'].get('inserter', 0) * 60 / 72 * x)
            for m, c in allm.items(): use[m] += c * x
        for name, x in zip(P.pn, P.Pv[t]):
            if x < 1e-9: continue
            if name[0] == 'h':
                craft += x
                if name[1] == 'trade':                                      # the stand-in's counter: costs nothing, only after the trip
                    d['trade'] += x; gross['trade'] += x
                    if 'fulgora back' not in known: bad['trade too early'] = 1
                    continue
                r = D['recipe'][name[1]]
                if r.get('enabled') is False and not opened[name[1]] & known: bad['locked hand recipe ' + name[1]] = 1
                for i in r['ingredients']: d[i['name']] -= i['amount'] * x / r.get('energy_required', .5)
                for i in r['results']: d[i['name']] += i['amount'] * x / r.get('energy_required', .5); gross[i['name']] += i['amount'] * x / r.get('energy_required', .5)
            elif name[0] == 'dig': d[name[1]] += x * (4 if name[1] == 'wood' else .5) * (2 if 'steel-axe' in known else 1); player += x
            elif name[0] == 'burn': d[name[1]] -= x; heat += x * FUEL[name[1]]
        for k in use: fail('more running than stand: ' + k, use[k] - N[k] * dt, N[k] * dt + 1)
        for name, x in zip(P.pn, P.Pv[t]):
            if name[0] == 'put' and x > 1e-9:
                k = name[1]; d[ITEM.get(k, k)] -= x; N[k] += x; b = w.kinds[k]['put']; player += P.act * x * (1 + sum(b.values()))
                for i, z in b.items(): d[i] -= z * x
        for i, z in d.items(): S[i] += z; fail('short of ' + i, -S[i], gross[i] + 1)
        for i, z in gross.items(): made[i] += z
        fail('power', -el, 1 + sum(P.N[t]) * .01); fail('fuel', -heat, 1); fail('inserters', -hands, 10); fail('player', player - dt, dt); fail('hand crafting', craft - dt, dt)
        out.append(dict(t=t, N=dict(N), S=dict(S), dt=dt, player=player / dt))
    for a, b, m in getattr(w, 'delay', ()):
        if T.get(b, n) < n and P.dt[T[a]:T[b]].sum() / 60 < m - .51: bad['too short a wait'] = 1
    for i, a in w.goal.items(): fail('goal ' + i, a - S[i], a)
    return dict(bad), out, made
def tell(w, P, T, out, made):
    at = np.concatenate([[0], np.cumsum(P.dt)]) / 60; n = P.n; first = {}
    for t in range(n):
        for a, x in zip(P.ids[t], P.v[P.xo[t]:P.xo[t + 1]]):
            r, k, f, _ = w.names[a]; s = w.rates(r, k, 0.)[0]
            if f and x / P.dt[t] > .5:
                for m, c in zip(w.modules, s['cnt'][f]):
                    if c: first.setdefault(m, at[t])
                if s['share'][f]: first.setdefault('beacon', at[t])
            if k == 'assembling-machine-3' and x / P.dt[t] > .5: first.setdefault(k, at[t])
    end = out[-2]['N'] if n > 1 else out[-1]['N']; print('total', round(at[-1], 2), 'min; first used at (min):', {k: round(float(v), 1) for k, v in sorted(first.items(), key=lambda q: q[1])}); print('standing at the end:', {k: round(v) for k, v in end.items() if v > .5}); print('optional technologies (min):', {k: round(float(at[t]), 1) for k, t in sorted(T.items(), key=lambda q: q[1]) if t < n and k not in need_all(w)}, 'silo', round(at[T['rocket-silo']], 1) if 'rocket-silo' in T else 'none')
    use = collections.Counter()
    for t in range(n):
        for a, x in zip(P.ids[t], P.v[P.xo[t]:P.xo[t + 1]]):
            if w.names[a][2]: use[w.say(a)] += x / 60
    print('ways with modules, most machine-minutes first:'); [print(f'   {v:7.0f}  {k}') for k, v in use.most_common(14)]
def need_all(w):
    S = set(); st = [k for i in w.goal for k in (w.R[i]['tech'] or []) if i in w.R]
    while st:
        k = st.pop()
        if k not in S: S.add(k); st += w.pre[k]
    return S
if __name__ == '__main__':
    for f in sys.argv[1:]:
        w, P, g = load(f); bad, out, made = audit(w, P, g['T']); print('==', f, 'solved again: goal', round(P.done, 5), 'late', round(sum(P.late.values()), 5), '| broken rules:', bad or 'none'); tell(w, P, g['T'], out, made)

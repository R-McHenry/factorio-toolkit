"""Does it work as columns? A given stock and a power limit: the most processing units a second, by asking ways.py for new columns at the program's own prices until none helps."""
import sys, time; import highspy; from ways import *
u = stage('late'); u['machines'] = {'electromagnetic-plant': u['machines']['electromagnetic-plant'], 'assembling-machine-3': u['machines']['assembling-machine-3']}; r = 'processing-unit'
HAVE = {('electromagnetic-plant', 'normal'): 20, ('electromagnetic-plant', 'rare'): 6, ('electromagnetic-plant', 'legendary'): 1, ('assembling-machine-3', 'normal'): 40, ('beacon', 'normal'): 20, ('beacon', 'rare'): 6, ('speed-module-3', 'normal'): 40, ('speed-module-3', 'rare'): 10, ('productivity-module-3', 'normal'): 60, ('productivity-module-3', 'rare'): 15, ('productivity-module-3', 'legendary'): 5}; WATTS = 150e6; CIRCUITS = 400.
u['machines'] = {m: [q for q in QS if (m, q) in HAVE] for m in u['machines']}; u['modules'] = [k for k in HAVE if 'module' in k[0]]; u['beacons'] = [q for q in QS if ('beacon', q) in HAVE]; keys = sorted(HAVE); cols = []
def solve():
    H = highspy.Highs(); H.setOptionValue('output_flag', False); H.setOptionValue('threads', 1); x = [H.addVariable(0, highspy.kHighsInf) for _ in cols]; made = [column(w)[0]['processing-unit'] for w in cols]
    S = lambda f: sum((f(w) * v for w, v in zip(cols[1:], x[1:])), f(cols[0]) * x[0]); rows = [H.addConstr(S(lambda w: w['stock'].get(k, 0.)) + 0. <= HAVE[k]) for k in keys if any(k in w['stock'] for w in cols)]; ks = [k for k in keys if any(k in w['stock'] for w in cols)]; H.addConstr(S(lambda w: w['power'] / 1e6) <= WATTS / 1e6); H.addConstr(S(lambda w: -column(w)[0]['electronic-circuit']) <= CIRCUITS)
    H.maximize(S(lambda w: column(w)[0]['processing-unit'])); s = H.getSolution(); d = list(s.row_dual); return H.getInfo().objective_function_value, s.col_value, dict(zip(ks, map(abs, d))), abs(d[len(ks)]), abs(d[len(ks) + 1])
p0 = {f'{a}|{b}': 1e-6 for a, b in HAVE}
cols = [ways(r, dict(u, price=p0, machines={m: (q,)}, modules=[], beacons=[]), tol=0)[0] for m in u['machines'] for q in u['machines'][m]]; t = time.time()
for n in range(40):
    v, x, d, pw, ec = solve(); pr = {f'{a}|{b}': d.get((a, b), 0.) + 1e-7 for a, b in HAVE}; new = []
    # one column for each machine and quality: worth 1 a product, less circuits, power and the stock it holds
    for m in u['machines']:
        for q in u['machines'][m]:
            w = cheapest(r, dict(u, price=pr, machines={m: (q,)}), 20 * ec, pw / 1e6, 0., 1.); f, W, st, _ = column(w); gain = f[r] * 1. + f['electronic-circuit'] * ec - W / 1e6 * pw - sum(k * d.get(s, 0.) for s, k in st.items())
            if gain > 1e-6 and w['stock'] not in [c['stock'] for c in cols]: new.append(w)
    print(n, 'units a second', round(v, 3), 'columns', len(cols), 'new', len(new), flush=True)
    if not new: break
    cols += new
print(round(time.time() - t, 1), 's'); [print(f'  {a:6.2f} x', say(w)) for a, w in sorted(zip(x, cols), key=lambda z: -z[0]) if a > 1e-6]

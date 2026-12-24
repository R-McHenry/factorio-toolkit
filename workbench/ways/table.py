"""Goal 2: the frontier of every asked recipe at one stage; frontier-STAGE.json."""
import sys, time, copy; from ways import *
n = sys.argv[1]; u = stage(n); memo = {}; out = {}; J = lambda q: q == 'normal'
PLAIN = dict(u, machines={m: ('normal',) for m in u['machines']}, modules=[m for m in u['modules'] if J(m[1])], beacons=[b for b in u['beacons'] if J(b)]); NOB = dict(u, beacons=())
def cached(r): return ways(r, u, tol=.04)
packs = [r for r in RC if r.endswith('science-pack') and 'recycling' not in r and not RC[r]['hidden']]
for r in ['electronic-circuit', 'processing-unit', 'low-density-structure', 'casting-low-density-structure', 'rocket-fuel', 'rocket-fuel-from-jelly', 'ammonia-rocket-fuel'] + packs:
    if r not in RC: continue
    t = time.time(); W = cached(r)
    if not W: print(r, 'no machine at this stage'); continue
    C = supported(W); row = {'tried': W[0].get('tried'), 'kept': len(W), 'could be chosen': len(C)}; print(f"{r}: tried {row['tried']}, kept {row['kept']}, could be chosen {row['could be chosen']} ({time.time() - t:.0f} s)")
    miss = [i['name'] for i in RC[r]['i'] if i['name'] + '|normal' not in u['price'] and i['name'] not in ('water', 'steam')]; miss and print('   no price for', miss)
    for H in (1, 10, 100): w = min(W, key=lambda w: value(w, u, H=H)); row[f'{H} h'] = {'way': say(w), 'value': value(w, u, H=H), **{k: w[k] for k in ('rate', 'made', 'power', 'floor', 'price')}}; print(f"   {H:3} h: {say(w)} | {w['rate'] * w['made']:.3g}/s, inputs x{w['per'][0]:.3f}, {w['power'] / 1e6:.2f} MW, {w['floor']:.0f} tiles, {w['price']:.0f} raw | {value(w, u, H=H):.4g} raw each")
    for nm, uu in (('no beacon', NOB), ('no quality', PLAIN)):
        X = ways(r, uu, tol=.04); w = min(X, key=lambda w: value(w, u)); row[nm] = {'way': say(w), 'value': value(w, u)}; print(f"   10 h, {nm}: {say(w)} | {value(w, u):.4g} raw each")
    out[r] = row; json.dump(out, open(f'frontier-{n}.json', 'w'), indent=1); sys.stdout.flush()

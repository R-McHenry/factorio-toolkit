"""The same goal with single-recipe modules, and with the search's own bigger ones: tries, places looked at, time."""
import json, sys, time
from plan import *; from emit import *
leaf = json.load(open('greenb.json')); own = json.load(open('mixb.json')); top = {k: m for k, m in leaf.items() if m['recipe'] == 'logistic-science-pack'}
W, H, rate, tries = int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5]); lib = {'leaf': leaf, 'own': {**own, **top}, 'both': {**leaf, **own}, 'mid': {**{k: m for k, m in leaf.items() if m['recipe'] not in ('inserter', 'transport-belt')}, **{k: m for k, m in own.items() if 'circuit' not in k}}}[sys.argv[1]]
G = [((W - 1, H // 3, 3), 'logistic-science-pack', rate, 'pack')]; t = time.time()
for S in runs(lib, RAW, G, W, H, tries=tries, show="-v" in sys.argv):
    s = f'{sys.argv[1]:5s} {rate}/s {W}x{H}: solved at try {S.tried}, {S.stats()}, looked at {S.all} in all, {time.time() - t:.1f} s, {sum(len(n["cells"]) for n in S.nets)} road tiles'
    if '-go' in sys.argv:
        f = f'out/fr_{sys.argv[1]}_{rate}_{W}'; S.lib = {**json.load(open('green.json')), **leaf, **own}; design(S, G, f + '.fk'); t1 = time.time(); ok, bad = judge_file(f + '.fk', f + '.fkp', W, H); s += f'; {"complete" if ok else "NOT " + str(bad[:2])[:300]} in {time.time() - t1:.1f} s'
        print(s, flush=True)
        if ok: break
    else: print(s); break
else: print(f'{sys.argv[1]:5s} {rate}/s {W}x{H}: none in {tries} tries, {time.time() - t:.1f} s')

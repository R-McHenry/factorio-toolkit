import json, sys, time
from emit import *
RAW = {'angels-ore1', 'angels-ore3', 'wood'}; lib = json.load(open('red.json')); W, H = 60, 34; G = [((W - 1, 12, 3), 'automation-science-pack', 0.2, 'red')]; t = time.time()
for S in runs(lib, RAW, G, W, H, tries=8):
    print(f'try {S.tried}: {S.stats()}, {time.time() - t:.2f} s', [(M['k'][2:], M['x'], M['y'], M['r'], round(M['f'], 2)) for M in S.mods.values()]); design(S, G, 'out/red.fk'); t1 = time.time(); ok, bad = judge_file('out/red.fk', 'out/red.fkp', W, H); print('complete' if ok else 'NOT complete', f'{time.time() - t1:.1f} s', *bad[:5], sep='\n   ')
    if ok: break

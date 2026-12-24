import json, sys, time
from plan import RAW; from emit import *
libs, W, H, tries, tag = sys.argv[1].split(','), int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]; item = sys.argv[6] if len(sys.argv) > 6 else 'logistic-science-pack'; rate = float(sys.argv[7]) if len(sys.argv) > 7 else 0.2; share = '-alone' not in sys.argv; quick = [a for a in sys.argv if a.startswith('-')]; dry = '-dry' in sys.argv
lib = {}; no = {a[4:] for a in sys.argv if a.startswith('-no=')}; RAW = {r for r in RAW if r not in no}
for f in libs: lib |= json.load(open(f))
lib = {k: m for k, m in lib.items() if m}; print(len(lib), 'modules,', sum(m['size'][0] * m['size'][1] for m in lib.values()), 'tiles in one of each; field', W * H); G = [((W - 1, H // 3, 3), item, rate, 'pack')]; t = time.time()
for S in runs(lib, RAW, G, W, H, tries=tries, share=share):
    print(f'try {S.tried}: {S.stats()}, all tries looked at {S.all}, {time.time() - t:.1f} s', flush=True)
    if dry: print(sorted((M['k'][2:], round(M['f'], 2)) for M in S.mods.values())); break
    design(S, G, f'out/{tag}.fk'); t1 = time.time(); ok, bad = judge_file(f'out/{tag}.fk', f'out/{tag}.fkp', W, H); print('complete' if ok else f'NOT complete, {len(bad)} problems', f'{time.time() - t1:.1f} s', *[b[:260] for b in bad[:8]], sep='\n   ', flush=True)
    if ok: json.dump([W, H], open(f'out/{tag}.size', 'w')); break

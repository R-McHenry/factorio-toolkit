import cProfile, pstats, json, sys
from plan import RAW; from emit import *
lib = json.load(open('green.json')); W, H = 110, 80; G = [((W - 1, H // 3, 3), 'logistic-science-pack', 0.2, 'pack')]; S = Search(lib, RAW, W, H, gap=1); print({p: d for p, d in sorted(S.deep.items(), key=lambda q: -q[1])[:8]})
p = cProfile.Profile(); p.enable()
try: S.solve(G); print(S.stats())
except Closed as e: print(e, S.stats(), S.looked)
p.disable(); pstats.Stats(p).sort_stats('tottime').print_stats(9)

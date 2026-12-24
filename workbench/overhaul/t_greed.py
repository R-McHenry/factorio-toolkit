import json, sys, time
from plan import *; from emit import *
lib = json.load(open('green.json')); g = float(sys.argv[1]); W, H, item, rate = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], float(sys.argv[5]); G = [((W - 1, H // 2, 3), item, rate, 'out')]; t = time.time()
for S in runs(lib, RAW, G, W, H, tries=3, greed=g, limit=40000, room=float(sys.argv[6])): print(g, S.stats(), S.all, f'{time.time() - t:.1f} s', sum(len(n['cells']) for n in S.nets), 'road tiles'); break
else: print(g, 'none', f'{time.time() - t:.1f} s')

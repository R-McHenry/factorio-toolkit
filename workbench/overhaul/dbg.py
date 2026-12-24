import json, sys
from plan import RAW; from emit import *
lib = json.load(open('green.json')); W, H = 110, 80; G = [((W - 1, H // 3, 3), 'logistic-science-pack', 0.2, 'pack')]; S = Search(lib, RAW, W, H, gap=1)
try: S.solve(G); print(S.stats())
except Closed as e:
    print(e, S.stats()); X, Y = e.at[:2]; nm = {}
    for mid, M in S.mods.items():
        b, P = S.shape[M['k'], M['r']]
        for x in range(b[0], b[2] + 1):
            for y in range(b[1], b[3] + 1): nm[x + M['x'], y + M['y']] = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdef'[int(mid[1:])]
        if abs(M['x'] - X) < 25 and abs(M['y'] - Y) < 25: print(mid, 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdef'[int(mid[1:])], M['k'][2:])
    pend = {n['at'][:2]: n['item'] for n in S.todo + S.waste}; print({k: v for k, v in pend.items() if abs(k[0] - X) < 25})
    for y in range(max(0, Y - 16), min(H, Y + 17)): print(''.join('@' if (x, y) == (X, Y) else '!' if (x, y) in pend else nm.get((x, y)) or ('+' if (x, y) in S.own else 'k' if (x, y) in S.kept else '.') for x in range(max(0, X - 30), min(W, X + 30))))

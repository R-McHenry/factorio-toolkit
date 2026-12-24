"""The search writes modules for itself: a product and a rate -> the smallest box in which it finds a factory the toolkit
compiles whole. The result goes into the library as one piece."""
import json, sys, time
from concurrent.futures import ThreadPoolExecutor
from emit import *
def shrink(lib, item, rate, nm, secs=50, start=None):
    t0 = time.time(); need = 0; seen = set()
    def area(p, r):
        k = min((m['size'][0] * m['size'][1] for q, m in lib.items() if m['product'] == p and 'rate' not in m and m['n'] >= count(p, r)), default=0); return 0 if p in RAW else k + sum(area(q, v) for q, v in inputs(p, r).items())
    A = area(item, rate); B = sorted(((w * h, w, h) for w in range(10, 60) for h in range(8, 44) if 1.15 * A <= w * h <= 4 * A and 0.45 <= w / h <= 2.6)); print(nm, 'its machines alone take', A, 'tiles;', len(B), 'boxes'); looks = comp = 0; best = None
    lo, hi = 0, len(B) - 1                                                      # box size by halving: bigger boxes are easier
    while lo <= hi and time.time() - t0 < secs:
        mid = (lo + hi) // 2; ok = None
        for a, w, h in B[max(lo, mid - 3):mid + 4]:
            for y in sorted(range(h), key=lambda y: abs(y - h // 2))[::max(1, h // 6)]:
                if ok or time.time() - t0 > secs: break
                g = ((w - 1, y, 3), item, rate, ('edge', 'out')); looks += 1
                try: S, _ = run(lib, [g], w, h, tries=6, show=False, limit=30000)
                except Closed: continue
                comp += 1; emit(S, [g], w, h, f'tries/{nm}'); c = compile_(f'tries/{nm}', w, h)
                if 'complete=True' in c and 'problems 0 power 0' in c: ok = pack(S, g, w, h, nm)
            if ok: break
        if ok: best = ok; hi = mid - 4
        else: lo = mid + 4
    print(f'{nm}: {best and best["size"]}, {best and best["inputs"]}, {looks} boxes searched, {comp} compiled, {time.time() - t0:.0f} s', flush=True); return best
if __name__ == '__main__':
    lib = json.load(open('lib.json')); W = (('automation-science-pack', 0.2, 'RedFactory'), ('logistic-science-pack', 0.25, 'GreenFactory'))
    i = int(sys.argv[1]); m = shrink(lib, *W[i]); json.dump({W[i][2]: m}, open(f'macro{i}.json', 'w'), indent=1)

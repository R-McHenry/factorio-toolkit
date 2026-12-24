"""The search writes bigger modules for itself: a thing and a rate -> a small field in which it finds a factory for it from
raw that the toolkit compiles whole. That factory goes into a library as one piece."""
import json, os, sys, time
from plan import *; from emit import *
def chain_area(lib, p, rate, how):
    D = demand([(p, rate)], RAW, how); return sum(next((m['size'][0] * m['size'][1] for m in lib.values() if m['recipe'] == how[q]), 80) for q in D if q not in RAW), len([q for q in D if q not in RAW])
def own(lib, p, rate, nm, how, secs=100, grow=(2.4, 3.0, 3.8, 4.8)):
    A, n = chain_area(lib, p, rate, how); t0 = time.time(); looks = comp = 0; print(f'{nm}: {n} things, their modules alone take {A} tiles', flush=True)
    for g in grow:
        for ratio in (1.5, 2.2, 1.0):
            W = max(14, round((A * g * ratio) ** .5) + 2); H = max(10, round(A * g / W)); G = [((W - 1, H // 2, 3), p, rate, 'out')]
            for S in runs(lib, RAW, G, W, H, tries=2, show=False, limit=25000, room=W / (n + 1.0) if n > 2 else 6):
                looks += S.all; comp += 1; f = f'tries/{nm}_{comp}'; design(S, G, f + '.fk'); t1 = time.time(); ok, bad = judge_file(f + '.fk', f + '.fkp', W, H)
                print(f'   {W}x{H} {S.stats()} {"complete" if ok else "NOT: " + str(bad[:1])[:160]} {time.time() - t1:.1f} s', flush=True)
                if ok: m = pack(S, G, nm); m['from'] = f + '.fkp'; m['secs'] = round(time.time() - t0, 1); print(f'{nm}: {W}x{H} = {W * H} tiles, in {m["inputs"]}, out {m["outputs"]}, {time.time() - t0:.0f} s', flush=True); return m
                break
            if time.time() - t0 > secs: print(f'{nm}: gave up after {comp} compiles'); return None
    print(f'{nm}: none, {comp} compiled'); return None
if __name__ == '__main__':
    lib = json.load(open('greenb.json')); c, how, D = plan('logistic-science-pack', 0.2, RAW, False); path = sys.argv[1]
    for a in sys.argv[2:]:
        p, *r = a.split(':'); rate = float(r[0]) if r else D[p]; L = json.load(open(path)) if os.path.exists(path) else {}; nm = 'Own_' + mid(p)
        if nm in L: continue
        m = own(lib, p, rate, nm, how)
        if m: L = json.load(open(path)) if os.path.exists(path) else {}; L[nm] = m; json.dump(L, open(path, 'w'), indent=1)

"""Every good order found for any choice of modules, beacons and assembler 3, judged under one choice; the best then goes on.
    cross.py MODE ACT SECONDS OUT FILES...      A richer choice can use every plan of a poorer one, so after this it should not come out worse."""
from search import *
if __name__ == '__main__':
    mode, act, secs, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]; w = World({'rocket-part': 100}, modules='m' in mode, beacons='b' in mode, am3='3' in mode); S = Search(w, act, 11, log=lambda s: print(s, flush=True)); best = None; L = []
    for f in sys.argv[5:]:
        g = json.load(open(f))
        try: b = begin(w, g, S); e = S.judge(*b, more=4, trust=.25)
        except (SystemExit, RuntimeError) as x: print(f, 'no', x, flush=True); continue
        if e is None: print(f, 'does not hold', flush=True); continue
        L.append((e['total'], f, e)); print(f'{f}: {e["total"]:.2f}', flush=True)
    L.sort(key=lambda x: x[0]); e = L[0][2]; c = S.judge(e['T'], e['dt'], e['N'], e['keep'], more=6, trust=.2) or e; e = min(e, c, key=lambda q: q['total']); print('from', L[0][1], round(e['total'], 2), flush=True)
    if secs: best, arch, curve = S.go((e['T'], e['dt'], e['N'], e['keep']), 'plain', secs); e = min(e, best, key=lambda q: q['total'])
    print('BEST', round(e['total'], 2)); json.dump(pack(e, mode, act, came=L[0][1], all=[(a, b) for a, b, _ in L]), open(out, 'w'))

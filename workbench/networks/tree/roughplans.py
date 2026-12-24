"""Plans for the rough scenes, several annealings each; the best for each number of lines (and width of the upright) is kept in results/roughplans.json.
python3.12 roughplans.py n seed lines[f] ...   (f: four tracks upright)"""
import sys, json, os, siteplan as sp, bench
F = 'results/roughplans.json'
def load(key, S):
    d = json.load(open(F))[key]; P = sp.Plan(S, d['lines'], d['k'], d['fat']); P.at, P.ys, P.X0, P.best = [list(a) for a in d['at']], d['ys'], d['X0'], d['best']; assert P.score()[0] == 0; return P
if __name__ == '__main__':
    n, sd = int(sys.argv[1]), int(sys.argv[2]); S = bench.scene(n, sd > 0, max(1, sd))
    for o in sys.argv[3:]:
        fat = o.endswith('f'); lines = int(o.rstrip('f')); best = None
        for k in (0, 1):
            for s in (1, 2, 3):
                try: P = sp.plan(S, lines, k, s, 4000000, fat)
                except ValueError as e: print(S.name, o, k, s, e, flush=True); continue
                print(S.name, o, k, s, round(P.best, 3), round(P.track), round(P.way), flush=True)
                if best is None or P.best < best.best: best = P
        if best:
            D = json.load(open(F)) if os.path.exists(F) else {}; D[f'{S.name} {o}'] = dict(lines=lines, k=best.k, fat=fat, at=best.at, ys=best.ys, X0=best.X0, best=best.best); json.dump(D, open(F, 'w'))

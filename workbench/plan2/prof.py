import cProfile, pstats, time
from search import *
w = World({'rocket-part': 100}); S = Search(w, .5, 1, log=print); g = json.load(open('r_mb3.json')); t = time.time(); b = begin(w, g, S); print('begin', time.time() - t); t = time.time(); e = S.judge(*b, more=1); print('judge', time.time() - t, e['total']); t = time.time()
pr = cProfile.Profile(); pr.enable(); c = 0
for i in range(5):
    m = S.move(e)
    if m: c += 1; r = S.judge(*m); print(r and round(r['total'], 2), round(time.time() - t, 1), len(m[0]))
pr.disable(); pstats.Stats(pr).sort_stats('tottime').print_stats(12)

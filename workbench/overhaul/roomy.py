import sys, json, time, concurrent.futures as cf
from author import *
rn, n, lo, path = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), sys.argv[4]; r = BOOK[rn]; S = [m for m in shapes(r, n)]; a0 = S[0]['size'][0] * S[0]['size'][1]; S = [m for m in S if m['size'][0] * m['size'][1] >= lo * a0][::9][:16]
if __name__ == '__main__':
    with cf.ProcessPoolExecutor(2) as ex:
        fs = {ex.submit(attempt, (m, f'tries/roomy_{i}.fk')): m for i, m in enumerate(S)}
        for f in cf.as_completed(fs):
            ok, w = f.result(); m = fs[f]; print(m['size'], ok, w[:1], flush=True)
            if ok: L = json.load(open(path)); m['tried'] = 0; L[m['name']] = m; json.dump(L, open(path, 'w'), indent=1); [g.cancel() for g in fs]; break

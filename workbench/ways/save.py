"""The exact frontier for each quality of machine, kept in pays-STAGE.pkl for study.py."""
import sys, copy, pickle, time; from ways import *
PAIRS = (('electromagnetic-plant', 'electronic-circuit'), ('electromagnetic-plant', 'processing-unit'), ('electromagnetic-plant', 'supercapacitor'), ('assembling-machine-3', 'chemical-science-pack'), ('foundry', 'casting-low-density-structure'))
for st in sys.argv[1:]:
    u = stage(st); out = {}; t = time.time()
    for m, r in PAIRS:
        for q in u['machines'].get(m, ()):
            if f'{m}|{q}' not in u['price']: continue
            W = ways(r, dict(u, machines={m: (q,)}), tol=0.); out[m, r, q] = np.array([w['per'] for w in W]), np.array([1 / (w['rate'] * w['made']) for w in W]), [say(w) for w in W]
    pickle.dump(out, open(f'pays-{st}.pkl', 'wb')); print(st, round(time.time() - t), 's', {k: len(v[1]) for k, v in out.items()}, flush=True)

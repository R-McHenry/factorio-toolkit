"""How much is lost by the coarse frontier: thousands of random price vectors, the best way in it against the best of the exact one."""
import sys, time; from ways import *
u = stage(sys.argv[1]); u['modules'] = [m for m in u['modules'] if m[1] in ('normal', 'rare', 'epic')]; u['beacons'] = [b for b in u['beacons'] if b != 'uncommon']
for r in sys.argv[2:]:
    t = time.time(); a = ways(r, u); t1 = time.time(); b = ways(r, u, tol=0); t2 = time.time(); A, Bb = (np.array([w['per'] for w in x]) for x in (a, b)); g = np.random.default_rng(5); P = np.exp(g.uniform(-7, 7, (4000, 4))) / Bb.min(0); R = np.array([(p @ A.T).min() / (p @ Bb.T).min() - 1 for p in P])
    print(r, 'coarse', len(a), round(t1 - t, 1), 's; exact', len(b), round(t2 - t1, 1), 's; extra paid: mean', round(R.mean() * 100, 2), '% worst', round(R.max() * 100, 2), '%; fits nobody else:', len(supported(b)), 'of exact could be chosen')

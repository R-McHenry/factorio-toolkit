"""How much the belts that carry things across the factory cost: the same plan, shortened again, with a belt tile for every 15 items a second and tile of way.
Every item is carried once, over the mean distance from the middle of a factory of that size: 2/3 sqrt(A / 2)."""
from audit import *
def area(w, P): f = np.array([0. if ('module' in k or k in ('inserter', 'fast-inserter', 'transport-belt', 'offshore-pump', 'trade')) else w.kinds[k]['w'] * (w.kinds[k]['w'] + 4) if k not in ('beacon', 'steam-engine', 'solar-panel') else 9 if k != 'steam-engine' else 22 for k in P.K]); return P.N @ f
if __name__ == '__main__':
    f, secs, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]; w, P, g = load(f); T = g['T']; dt = np.array(g['dt']); print('as it was', round(sum(dt) / 60, 1), 'tiles at the end', round(area(w, P)[-1])); P.carry = True
    for i in range(3):
        P.dist = .5 * 2 / 3 * np.sqrt(np.maximum(1, area(w, P)) / 2); b = P.shorten(T, dt * (1.3 if not i else 1.02), secs / 3, log=lambda s: None)
        assert b is not None, 'does not hold'
        dt = b; P.solve(T, dt); i_ = P.K.index('transport-belt'); own = sum(P.N[-1][j] * w.kinds[k]['put'].get('transport-belt', 0) for j, k in enumerate(P.K)); print(f'round {i}: {sum(dt) / 60:.2f} min, half the way {P.dist[-1]:.0f} tiles, belts at machines {own:.0f}, more to carry {P.N[-1][i_]:.0f}, tiles {area(w, P)[-1]:.0f}', flush=True)
    json.dump(dict(g, dt=list(map(float, dt)), total=float(sum(dt) / 60), carry=True, dist=list(map(float, P.dist)), keep=[sorted(k) for k in P.keep]), open(out, 'w'))

"""How near may a side road from above and one from below stand on one highway? Pairs of routes that run at once, by offset."""
from wall import *
import junctions, sys
if __name__ == '__main__':
    for T, d in [(T, d) for T in (NEAR + FAR + ALONG, ALL, NEAR + ALONG, NEAR + ALONG + OVER) for d in range(-26, 28, 2)]:
        m = joint_raw(((0, 'S'), (d, 'N')), 'WE', T); Y = junctions.yard(m); m = junctions.signalled(m); P = Y.together(m.inner); print({12: 'all', 10: 'no over', 6: 'near', 8: 'near+over'}[len(T)], f'offset {d:3}: {26 + abs(d)} wide, track allows {len(Y.most)}, signalled {len(P)} with {len(m.inner)}', 'both lanes' if ('EW', 'WE') in P else '-', flush=True)

"""How long should a waiting zone be? The same track, its zones cut into one block, two, or as many as fit."""
import arms, evens, autosignal
rows = []
for n, zs, tr in (('h12', (200, 50, 34, 26), (8,)), ('h24', (300, 100, 60, 40, 26), (16,))):
    for z in zs:
        S, T = evens.make(n, zone=z); assert not autosignal.verify(T); print(n, z, sorted(q[2] for q in T.net.zones), flush=True); rows += arms.grid(S, {f'{n}, blocks of {z} or more': T}, tr, (1, 2, 3))
arms.go('q1b', rows)

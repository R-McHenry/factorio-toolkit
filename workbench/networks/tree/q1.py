import arms, bench, even12b as e, sys
S = bench.scene(12); arms.go('q1', arms.grid(S, {n: e.make(S, **k) for n, k in e.ARMS.items()}, (4, 6, 8), (1, 2, 3)), batch=18)

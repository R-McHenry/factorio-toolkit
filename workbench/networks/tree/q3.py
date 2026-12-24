"""Even scenes: the shapes of evens.py by name. python3.12 q3.py FILE SEEDS NAME:TRAINS,TRAINS ..."""
import arms, evens, sys, autosignal
rows = []; seeds = tuple(map(int, sys.argv[2].split(',')))
for a in sys.argv[3:]:
    n, t = a.rsplit(':', 1); S, T = evens.make(n); assert not autosignal.verify(T); evens.bench.check(S, T); rows += arms.grid(S, {n: T}, tuple(map(int, t.split(','))), seeds)
arms.go(sys.argv[1], rows)

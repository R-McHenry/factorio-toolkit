"""One run of 30 minutes each: does any train of a toolkit network stand still for good? longrun.py FILE:TRAINS ..."""
import sys, json, bench, bridge
rows = []
for a in sys.argv[1:]:
    f, n = a.split(':'); S, T = bridge.load(f + '.fk', f); rows += [(S, T, int(k), 21) for k in n.split(',')]
for r in bench.run(rows, minutes=30, every=2, quiet=True): print({k: r[k] for k in ('scene', 'trains', 'trips', 'longest', 'held', 'stuck', 'nopath')}, flush=True)

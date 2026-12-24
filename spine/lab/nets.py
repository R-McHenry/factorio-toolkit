"""How much of each district's belt and pipe is routed by nets, and how much is placed by hand in Literals.

    python lab/nets.py      -> per layout: belts net/literal, pipes net/literal, the literals that hold the most
"""
import sys, os, glob, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import *
BELT, PIPE = ("transport-belt", "underground-belt", "splitter"), ("pipe", "pipe-to-ground", "heat-pipe")
tot = collections.Counter()
for p in sorted(glob.glob(os.path.join(OUT, "*.fkp"))):
    c, who = collections.Counter(), collections.Counter()
    for k, e in read_layout(p).entities.items():
        kind = "belt" if e.name.endswith(BELT) else "pipe" if e.name in PIPE else None
        if kind:
            net = k.startswith("~")
            c[kind, net] += 1
            if not net:
                who[k.rsplit("/", 1)[0]] += 1
    if who and sum(who.values()) > 12:
        print(f"{os.path.basename(p)[:-4]:18} belts {c['belt', True]:5} net {c['belt', False]:5} placed | pipes {c['pipe', True]:4} net {c['pipe', False]:4} placed | " + ", ".join(f"{k} {n}" for k, n in who.most_common(4)))
    tot += c
print({f"{k[0]} {'net' if k[1] else 'placed'}": v for k, v in tot.items()})

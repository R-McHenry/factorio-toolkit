"""The cells of foundation the Aquilo ship needs: every cell a piece of the layout stands on, and the fewest
cells that join them to the hub. python3.12 keystone/bench/aqship_deck.py  -> .game/aqship/cells.json"""
import json, os, sys
from collections import deque
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, ROOT)
from fk.api import *

cat = Catalog.load()
lay = read_layout(os.path.join(ROOT, ".game", "aqship", "aqship.fkp"))
D = json.load(open(os.path.join(ROOT, "keystone", "bench", "aqship_deck.json")))
allowed = {tuple(c) for c in D["deck"]}
own = set()
for e in lay.entities.values():
    own |= {c for c in lay.cells(cat, e) if c in allowed}       # a collector's mouth hangs over space
extra = 0
# a tunnel needs deck over it too: an underground belt or pipe with space between its ends does not join
ends = {(lay.xy(e), e.name): e for e in lay.entities.values() if e.name.endswith(("underground-belt", "pipe-to-ground"))}
step = {0: (0, -1), 4: (1, 0), 8: (0, 1), 12: (-1, 0)}
for (at, name), e in ends.items():
    pipe = name == "pipe-to-ground"
    if not pipe and dict(e.attrs).get("ug") != "in":
        continue
    dx, dy = step[(lay.dir(e) or 0) + (8 if pipe else 0) & 15]      # a pipe's tunnel runs behind its open side
    for k in range(1, 11):
        c = (at[0] + dx * k, at[1] + dy * k)
        if (c, name) in ends:
            own |= {(at[0] + dx * i, at[1] + dy * i) for i in range(1, k)}
            break
def joined(start):
    q, seen = deque([start]), {start}
    while q:
        x, y = q.popleft()
        for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if n in own and n not in seen:
                seen.add(n); q.append(n)
    return seen
while True:
    main = joined(tuple(D["hub"]))
    if main >= own: break
    # the shortest way through free cells from the hub's part to another
    q, prev = deque(main), {c: None for c in main}
    while q:
        c = q.popleft()
        if c in own and c not in main: break
        for n in ((c[0] + 1, c[1]), (c[0] - 1, c[1]), (c[0], c[1] + 1), (c[0], c[1] - 1)):
            if n in allowed and n not in prev:
                prev[n] = c; q.append(n)
    while c is not None:
        if c not in own: own.add(c); extra += 1
        c = prev[c]
# all of the hull is laid, but for the holes: the hub lays a lost tile only where the foundation round it is one piece,
# so a way of tiles between two empty stretches, once broken, is never laid again (keystone/bench/aqship_tiles_rule.lua)
own = allowed
json.dump(sorted(own), open(os.path.join(ROOT, ".game", "aqship", "cells.json"), "w"))
print("cells", len(own), "of them only to join", extra, "; of a hull of", len(allowed))

"""python lab/touch.py: pipes of two files that stand side by side and so are one, planet by planet, where neither design has a port. The game joins any two
pipes that touch; no compile sees a pipe of another file, and once the crude of the new wells ran in the acid of the blue circuits."""
import re, sys
sys.path.insert(0, "C:/fk/spine")
from base import *
STEP = {0: (0, -1), 4: (1, 0), 8: (0, 1), 12: (-1, 0)}


def design(file):
    """The cells of the outer fluid ports of the design a file came from."""
    n = file[:-4]
    while n and not os.path.exists(os.path.join(HERE, n + ".fk")):
        n = n.rpartition("_")[0]
    if n not in seen:
        seen[n] = {p.edge.at(p.edge.node)[0] for k, p in elaborate(os.path.join(HERE, n + ".fk")).ports.items() if p.fluid and p.edge and k.startswith(".")} if n else set()
    return seen[n]


def mouths(e, at, d):
    """The cells a pipe opens to."""
    return {(at[0] + dx, at[1] + dy) for dx, dy in ([STEP[d]] if e.name == "pipe-to-ground" else STEP.values())}


seen, bad = {}, 0
plan = open(os.path.join(HERE, "spine.plan"), encoding="utf8").read()
sites = {}
for f, on in re.findall(r"^[^#\n]*paste out/([\w.]+\.fkp) @0,0(?: ghosts)?(?: on ([\w-]+))?", plan, re.M):
    sites.setdefault(on or "nauvis", {})[f] = None
for site, fs in sites.items():
    if site.startswith("platform"):
        continue
    world, own = {}, {}
    for f in fs:
        lay = read_layout(os.path.join(OUT, f))
        for k, e in lay.entities.items():
            if e.name in ("pipe", "pipe-to-ground", "storage-tank") or e.name.endswith("heat-pipe"):
                if e.name in ("pipe", "pipe-to-ground"):
                    at = tuple(lay.xy(e))
                    world.setdefault(at, []).append((f, mouths(e, at, lay.dir(e) or 0)))
    said = set()
    for a, here in world.items():
        for f, ms in here:
            for b in ms:
                for g, back in world.get(b, ()):
                    if g != f and a in back and not any(h == g for h, _ in here) and not any(h == f for h, _ in world[b]) and frozenset((a, b)) not in said:
                        said.add(frozenset((a, b)))
                        if a not in design(f) and b not in design(g):
                            bad += 1
                            print(f"{site}: {f} {a} touches {g} {b}")
print(f"{bad} touching")

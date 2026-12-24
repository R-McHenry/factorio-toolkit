"""python lab/runon.py: a belt of one file whose end faces a belt of another, planet by planet, where neither design has a port. The game runs the one onto
the other; no compile sees a belt of another file. The red circuits' plastic ended against the steel for the ships' floor, and filled it."""
import re, sys
sys.path.insert(0, "C:/fk/spine")
from base import *
STEP = {0: (0, -1), 4: (1, 0), 8: (0, 1), 12: (-1, 0)}
KINDS = ("transport-belt", "underground-belt", "splitter")


def stem(file):
    """The name of the design a file came from."""
    n = file[:-4]
    while n and not os.path.exists(os.path.join(HERE, n + ".fk")):
        n = n.rpartition("_")[0]
    return n


def design(file):
    """The cells on both sides of that design's outer belt ports."""
    n = stem(file)
    if n not in seen:
        seen[n] = set()
        for k, p in (elaborate(os.path.join(HERE, n + ".fk")).ports.items() if n else ()):
            if not p.fluid and p.edge and k.startswith("."):
                x, y = p.edge.at(p.edge.node)[0]
                seen[n] |= {(x, y), *((x + dx, y + dy) for dx, dy in STEP.values())}
    return seen[n]


seen, bad = {}, 0
plan = open(os.path.join(HERE, "spine.plan"), encoding="utf8").read()
sites = {}
for f, on in re.findall(r"^[^#\n]*paste out/([\w.]+\.fkp) @0,0(?: ghosts)?(?: on ([\w-]+))?", plan, re.M):
    sites.setdefault(on or "nauvis", {})[f] = None
for site, fs in sites.items():
    if site.startswith("platform"):
        continue
    at = {}
    for f in fs:
        lay = read_layout(os.path.join(OUT, f))
        for k, e in lay.entities.items():
            if e.name.endswith(KINDS):
                cs = [tuple(c) for c in lay.cells(CAT, e)]
                for c in cs:
                    at[c] = (f, e.name, lay.dir(e) or 0, e.attr("ug"), k, cs)
    for c, (f, name, d, ug, k, cs) in at.items():
        if ug in ("in", "input"):
            continue
        q = (c[0] + STEP[d][0], c[1] + STEP[d][1])
        if q in at and q not in cs and at[q][0] != f and not any(re.match(r"j\d*/s/", at[p][4]) for p in (c, q)):      # a join names its own
            g, other, d2, ug2, k2, _ = at[q]
            if (d + 8) % 16 == d2 or stem(f) == stem(g) or c in design(f) or q in design(g):
                continue
            bad += 1
            print(f"{site}: {f} {k} {c} runs onto {g} {k2} {q}")
print(f"{bad} run on")

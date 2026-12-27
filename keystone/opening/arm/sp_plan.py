"""The spider's part of the arm: it clears the nests with gun turrets and then builds the first piece.
    python3.12 sp_plan.py test   -> sp_test.plan, from the save b80 (turret blocks to arm/out, stations from st_gen)
plan_arm.py takes tracks() from here."""
import os, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "out")
sys.path.insert(0, HERE)
from turrets import items
S = "game --file spider.lua"

def block(name, x0, y0, nx, ny, mags=10):
    cells = [(x0 + 2 * i, y0 + 2 * j) for i in range(nx) for j in range(ny)]
    open(os.path.join(OUT, name + ".fkp"), "w").write("\n".join([f"fkp 3 {name}"] +
        [f"e {name}/e{i} gun-turret {x},{y} items={items(mags)}" for i, (x, y) in enumerate(cells)]) + "\n")
    return f"paste arm/out/{name}.fkp @0,0 ghosts"

def go(x, y):
    return [f"{S} go {x},{y}", "at +2s", "when arrived kit-spider"]

# a group: the walk to it, then (stand, block x0, y0, nx, ny) one after another, and the box whose turrets are taken back
# the spider never stands within 27 of a living worm (they reach 25); its robots reach 21 from it, a turret 18
# the spider never stands within 27 of a living worm (they reach 25); its robots reach 21 from it, a turret 18.
# (stand, x0, y0, nx, ny) one after another; then where it stands to take the turrets back, one box each (a box
# ordered out with the spider in it takes the spider along)
GROUPS = [
    ("n5", [(445, -44, 462, -45, 2, 5), (452, -44, 470, -47, 2, 6), (460, -44, 478, -40, 2, 4)], (473, -38)),
    ("n4", [(466, -190, 481, -196, 4, 6), (474, -190, 490, -194, 2, 4)], (484, -196)),
    ("n3", [(444, -256, 459, -262, 2, 5), (452, -258, 468, -264, 2, 6)], (460, -262)),
    ("n2", [(225, -222, 220, -240, 5, 2), (225, -230, 220, -249, 5, 2)], (225, -240)),
]
VIA = {"n2": [(440, -212), (300, -212)]}

def clear(name, steps, back):
    out = []
    for p in VIA.get(name, ()):
        out += go(*p)
    at, cells = None, []
    for i, (sx, sy, x0, y0, nx, ny) in enumerate(steps):
        if (sx, sy) != at:
            out += go(sx, sy); at = (sx, sy)
        out += [block(f"t_{name}_{i}", x0, y0, nx, ny), "at +20s"]
        cells += [(x0 + 2 * a, y0 + 2 * b) for a in range(nx) for b in range(ny)]
    bx, by = back
    out += go(bx, by)
    out += [f"decon {x - 1},{y - 1},{x},{y}" for x, y in cells if not (x - 2 <= bx <= x + 1 and y - 2 <= by <= y + 1)]
    out += ["at +25s"]
    return out

DO = ("n5",)
def clearing():
    out = ["carry construction-robot 12 out @8,8", "carry construction-robot 8 out @14,38", "at +20s",
           f"{S} requests clear trash=no construction-robot=20 gun-turret=40 firearm-magazine=480", "at +150s"]
    for name, steps, back in GROUPS:
        if name not in DO: continue
        out += clear(name, steps, back)
    return out

def stations():
    """(part, x, y, {item: count}) for every out/stN.fkp, from st_gen's tour."""
    import st_gen
    res = []
    for i, (p, sx, sy, got) in enumerate(st_gen.stations):
        c = collections.Counter(line.split()[2] for line in open(os.path.join(OUT, f"st{i}.fkp")) if line.startswith("e ") and line.split()[1] in got)
        res.append((i, p, sx, sy, c))
    return res

def wanted(parts, extra):
    c = collections.Counter(extra)
    for i, p, x, y, n in stations():
        if p in parts:
            c.update(n)
    return c

def requests(c):
    return f"{S} requests clear trash=no " + " ".join(f"{k}={v}" for k, v in sorted(c.items()))

def tour(parts, until, short=False):
    """Station by station: paste its ghosts, wait until they stand (or the latest time), and let the robots come in."""
    out = []
    order = {p: k for k, p in enumerate(parts)}
    for i, p, x, y, n in sorted((s for s in stations() if s[1] in parts), key=lambda s: order[s[1]]):
        label = f"s{i}{'b' if short else ''}"
        total = sum(n.values())
        out += go(x, y)
        out += [f"paste arm/out/st{i}.fkp @0,0 ghosts", f"at +{(6 if short else 10) + total // (30 if short else 3 if p in ("row", "minea") else 5)}s"]
    return out

A = ("plantA", "chain", "coal", "row", "minea", "guard")
def load_a():
    return requests(wanted(A, {"construction-robot": 36, "firearm-magazine": 300, "coal": 30}))

PORTS = ("8,8", "14,38", "33,-9", "43,32", "-36,20", "-44,66")
def robots(n):
    return [f"carry construction-robot {n} out @{p}" for p in PORTS]

def track():
    """The spider's line in the whole plan: clear the nest on the district's door, load, build."""
    out = ["when time >= 61m", *robots(5), "at +20s",
           f"{S} requests clear trash=no construction-robot=20 gun-turret=32 firearm-magazine=350",
           "when time >= 64m"]
    for name, steps, back in GROUPS:
        if name == "n5":
            out += clear(name, steps, back)
    out += go(14, 4)
    c = wanted(A, {"construction-robot": 20, "coal": 30})
    c["firearm-magazine"] = 400
    out += [*robots(4), "at +20s", requests(c), "when time >= 73m30s"] + tour(("plantA", "chain", "coal"), "80m") + ["at +30s"]
    out += go(14, 4)
    out += [*robots(4), "when time >= 80m", "at +125s"] + tour(("row", "minea"), "87m") + tour(("row", "minea"), "88m", short=True) + ["at +30s"]
    out += go(14, 4)
    b = wanted(("plantB", "row", "minea", "guard"), {"construction-robot": 20})
    out += [*robots(4), "at +20s", requests(b), "at +100s"] + tour(("row", "minea", "coal", "chain", "plantA", "guard", "plantB"), "96m", short=True) + [f"{S} go 14,4"]
    return out

if __name__ == "__main__":
    if sys.argv[1] == "build":
        lines = ["from b82", "on mon repeat 4s when time >= 1m do game --file arm/spmon.lua", "[",
                 *["  carry construction-robot 8 out @%s" % p for p in ("8,8", "14,38", "33,-9", "43,32", "-36,20", "-44,66")], "  at +30s", "  " + load_a(), "  at +200s"] + ["  " + l for l in tour(A)] + ["  stop", "]", "end +25m"]
        open(os.path.join(HERE, "..", "sp_build.plan"), "w").write("\n".join(lines) + "\n")
    if sys.argv[1] == "test":
        lines = ["from b82", "["] + ["  " + l for l in clearing()] + ["  stop", "]", "end +12m"]
        open(os.path.join(HERE, "..", "sp_test.plan"), "w").write("\n".join(lines) + "\n")

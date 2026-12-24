"""What every make script of keystone shares.

A district is one NAME.fk compiled whole, then written as a FRAME (its poles and roboports, wired to what stands) and
any number of PARTS (everything else, by the instance names in the source). Only a frame ever carries poles, so a part
can be pasted, taken out and pasted again without touching a wire. Files land in out/."""
import dataclasses, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path[:0] = [p for p in (HERE, ROOT) if p not in sys.path]
from fk.api import *
from scripts.bill import bill_of
OUT = os.path.join(HERE, "out"); os.makedirs(OUT, exist_ok=True)
CAT = Catalog.load()
GROUND = [read_terrain(os.path.join(HERE, f"ground-{n}.txt")) for n in ("home", "east")]
HARD = frozenset().union(*(frozenset(g.blocking()) | {(x + a, y + b) for x, y in g.cliffs for a in (0, 1) for b in (0, 1)} for g in GROUND))   # a cliff reaches a cell past what the survey says (Spine's friction.md)
POLE = "medium-electric-pole"

def rect(x0, y0, x1, y1): return {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}
def is_pole(e): return e.name.endswith("electric-pole") or e.name == "substation"
def cells(lay): return {tuple(c) for e in lay.entities.values() for c in lay.cells(CAT, e)}
def bill(lay): return ", ".join(f"{l.item} {l.count:g}" for l in bill_of(lay).lines)

def plain_names(lay):
    """A hand that serves two nets names a net from outside its module by one of its parts (`d:p2`), which write_layout refuses (friction.md). The label alone is changed, to `d`."""
    import re
    fix = {}
    for k, e in lay.entities.items():
        a = dict(e.attrs); n = a.get("net")
        if isinstance(n, str) and "+" in n and ":p" in n:
            a["net"] = re.sub(r":p\d+", "", n); fix[k] = dataclasses.replace(e, attrs=type(e.attrs)(a) if isinstance(e.attrs, dict) else tuple(a.items()))
    return dataclasses.replace(lay, entities={**lay.entities, **fix}) if fix else lay

def built_from(ports, c): return any(px - 55 <= c[0] < px + 55 and py - 55 <= c[1] < py + 55 for px, py in ports)

class Stands:
    """What is there before a district: the kit's reading, or a reading of a play."""
    def __init__(self, *readings):
        self.readings = [read_reading(os.path.join(HERE, r)) for r in readings]
        self.cells = set().union(*(cells(r.layout) for r in self.readings))

def district(name, box, stands, parts, src=None, params=None, research="none", tier=None, pole=POLE, keep=(), hands=("inserter", "long-handed-inserter"), ground=True):
    force(research=research)
    d = elaborate(os.path.join(HERE, src or name + ".fk"), params)
    say = [f for f in d.findings if not f.warning]
    base = standing_layout(d); mine = cells(base)
    hit = mine & (stands.cells | HARD)
    if hit: print("  OVERLAP", sorted(hit)[:12])
    x0, y0, x1, y1 = box
    if mine - rect(*box): print("  OUTSIDE", sorted(mine - rect(*box))[:8])
    off = frozenset(((rect(x0 - 12, y0 - 12, x1 + 12, y1 + 12) - rect(*box)) | stands.cells | HARD | set(keep)) - mine)
    # nothing goes where no roboport builds: 55 cells from one that stands, or that this district brings
    ports = {tuple(l.xy(e)) for l in [base] + [r.layout for r in stands.readings] for e in l.entities.values() if e.name == "roboport"}
    far = {c for c in rect(*box) if not built_from(ports, c)}
    if mine & far: print("  OUTSIDE every port's reach:", sorted(mine & far)[:8])
    off = off | (far - mine)
    lay, routed = base, None
    if d.nets:
        t = asks(d)
        routed = route(d, base, t, options=Options(keep_off=off, effort=Scoped(Effort(lanes=True, ground=ground, inserters=hands, tier=tier or "transport-belt"))))
        lay = routed.layout
        j = judge(d, lay, t, routed=routed)
        say += [f for f in j.findings if not f.warning]
    w = place_wires(d, lay, keep_off=off, pole=pole); say += [f for f in w.findings if not f.warning]; lay = w.layout
    own = [k for k, e in lay.entities.items() if is_pole(e)]
    keys = []
    for r in stands.readings:
        lay, ps, _ = join_standing(lay, r); keys += ps
    c = place_poles(lay, pole=pole, standing=keys + own, keep_off=off); say += [f for f in c.findings if not f.warning]
    lay = plain_names(merge(lay, c.layout))
    old = {k for k in lay.entities if k in set(keys)}
    other = {k for r in stands.readings for k in lay.entities if k.startswith("stands") or k.startswith("+stands")}
    poles = {k for k, e in lay.entities.items() if is_pole(e) and not k.startswith("=")}      # a pole that only carries a signal wire (=NET/p1) goes with the machines, not into the frame
    ports = {k for k, e in lay.entities.items() if e.name == "roboport" and k not in other}
    def save(file, ks):
        s = lay.with_entities(remove=[k for k in lay.entities if k not in ks])
        s = dataclasses.replace(s, wires=tuple(w for w in lay.wires if w.a in ks and w.b in ks))
        n = write_layout(s, os.path.join(OUT, file + ".fkp")).entities
        print(f"  {file}: {n} pieces | {bill(s)}")
    tied = {k for w in lay.wires if w.colour == "copper" for a, b in ((w.a, w.b), (w.b, w.a)) if b in poles - old for k in (a,) if k in old}
    # a standing pole that is carried keeps every wire it has, so its neighbours come along
    tied |= {k for w in lay.wires if w.colour == "copper" for a, b in ((w.a, w.b), (w.b, w.a)) if b in tied and a in old for k in (a,)}
    named = {n for ns in parts.values() for n in ns}      # ports a part names go with it: each draws power while it charges
    ports = {k for k in ports if not any(k == n or k.startswith(n + "/") for n in named)}
    save(name + "_frame", (poles - old) | tied | ports)
    left = set(lay.entities) - poles - ports - other
    for file, names in parts.items():
        ks = {k for k in left if any(k == n or k.startswith(n + "/") for n in names)}
        if not names: ks = set(left)
        left -= ks; save(file, ks)
    if left: print("  IN NO PART:", sorted(left)[:8], len(left))
    print(f"{name}: {len(lay.entities)} pieces;", "clean" if not say else f"{len(say)} findings")
    for f in say[:15]: print("   ", f.code, f.where, f.msg[:220])
    return d, lay

SIDE = {(1, 0): "E", (-1, 0): "W", (0, 1): "S", (0, -1): "N"}
def line(*pts, belt="transport-belt"):
    """.ent lines of a belt through the corners `pts`, the last cell included."""
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        s = ((x1 > x0) - (x1 < x0), (y1 > y0) - (y1 < y0)); assert 0 in s, (x0, y0, x1, y1)
        while (x0, y0) != (x1, y1): out.append(f"{belt} {x0},{y0} {SIDE[s]}"); x0 += s[0]; y0 += s[1]
    return out + [f"{belt} {x0},{y0} {SIDE[s]}"]

def ent(name, lines):
    with open(os.path.join(HERE, "ents", name + ".ent"), "w") as f: f.write("# written by a make script\n" + "\n".join(lines) + "\n")

def takeout(part):
    """The decon lines that order out what out/PART.fkp holds and nothing beside it, as few rectangles as a greedy sweep finds."""
    c, out = cells(read_layout(os.path.join(OUT, part + ".fkp"))), []
    while c:
        x0, y0 = min(c, key=lambda p: (p[1], p[0])); x1, y1 = x0, y0
        while (x1 + 1, y0) in c: x1 += 1
        while all((x, y1 + 1) in c for x in range(x0, x1 + 1)): y1 += 1
        out.append((x0, y0, x1, y1)); c -= rect(x0, y0, x1, y1)
    return [f"decon {a},{b},{x},{y}" for a, b, x, y in out]

def reserved(*files):
    """The cells later layers stand on, for an earlier one's poles and routes to keep off (`keep=`)."""
    return set().union(*(cells(read_layout(p)) for p in (os.path.join(OUT, f + ".fkp") for f in files) if os.path.exists(p)))

LOGIC = ("connect_to_logistic_network",)
def uncovered(files, ports):
    """Hands with a stock limit and logistic chests outside every port's 25 cells: the limit reads nothing there and the hand never moves."""
    bad = []
    for f in files:
        l = read_layout(os.path.join(OUT, f + ".fkp"))
        for e in l.entities.values():
            x, y = l.xy(e); a = dict(e.attrs)
            if (a.get("connect_to_logistic_network") in (True, "true") or e.name in ("requester-chest", "passive-provider-chest", "storage-chest")) \
                    and not any(px - 25 <= x < px + 25 and py - 25 <= y < py + 25 for px, py in ports):
                bad.append((f, e.name, x, y))
    return bad

STEP = {0: (0, -1), 4: (1, 0), 8: (0, 1), 12: (-1, 0)}
def belt_ends(*files):
    """Where the belts of these layouts, laid together, give to nothing, to a belt that faces them, or into the side of a splitter: for lines drawn by hand."""
    at, out = {}, []
    lays = [read_layout(os.path.join(OUT, f + ".fkp")) for f in files]
    for l in lays:
        for e in l.entities.values():
            for q in l.cells(CAT, e): at[tuple(q)] = (e, l.dir(e) or 0)
    for (x, y), (e, d) in at.items():
        if not ("belt" in e.name or "splitter" in e.name) or dict(e.attrs).get("ug") == "in": continue
        n = at.get((x + STEP[d][0], y + STEP[d][1]))
        if not n or not ("belt" in n[0].name or "splitter" in n[0].name): out.append((x, y, "ends"))
        elif n[1] == (d + 8) % 16: out.append((x, y, "HEAD ON"))
        elif "splitter" in n[0].name and n[1] != d: out.append((x, y, "SIDE OF A SPLITTER"))
    return sorted(out)

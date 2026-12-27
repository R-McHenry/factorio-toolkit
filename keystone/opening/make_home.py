"""Compiles keystone/opening/*.fk on the kit's ground and writes the parts the plan pastes into out/.

    python3.12 keystone/opening/make_home.py
"""
import dataclasses, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from fk.api import *

CAT = Catalog.load()
OUT = os.path.join(HERE, "out"); os.makedirs(OUT, exist_ok=True)
GROUND = read_terrain(os.path.join(HERE, "ground.txt"))
KIT = read_reading(os.path.join(HERE, "kit.json"))
POLE = "medium-electric-pole"


def cells(lay):
    return {tuple(c) for e in lay.entities.values() for c in lay.cells(CAT, e)}


def is_pole(e):
    return e.name.endswith("electric-pole")


def ground_off():
    """Cells nothing of ours stands on: water, cliffs, trees, rocks, oil."""
    off = set(GROUND.blocking()) | set(GROUND.cliffs) | set(GROUND.trees)
    for cs in GROUND.rocks.values():
        off |= set(cs)
    off |= set(GROUND.resources.get("crude-oil", {}))
    return off


def compile_design(src, parts, research="none", keep=(), stands=None, box=(-100, -80, 100, 100)):
    """Route, wire and pole the design `src`, then write out/NAME.fkp for each NAME: instance names.
    Poles go into the first part they are listed for, or `poles`."""
    force(research=research)
    stands = stands or [KIT]
    d = elaborate(os.path.join(HERE, src))
    for f in d.findings:
        if not f.warning:
            print(" design:", f.code, f.where, f.msg[:300])
    base = standing_layout(d)
    mine = cells(base)
    taken = set().union(*(cells(r.layout) for r in stands))
    bad = mine & (ground_off() | taken)
    if bad:
        print(" ON WHAT STANDS OR BLOCKS:", sorted(bad)[:20])
    x0, y0, x1, y1 = box
    outside = {(x, y) for x in range(x0 - 8, x1 + 9) for y in range(y0 - 8, y1 + 9) if not (x0 <= x <= x1 and y0 <= y <= y1)}
    ore = set().union(*(set(GROUND.resources.get(k, {})) for k in ("iron-ore", "copper-ore", "coal", "stone")))
    off = frozenset((ground_off() | taken | outside | set(keep) | ore) - mine)
    pole_off = frozenset((ground_off() | taken | outside | set(keep)) - mine)
    lay, findings = base, []
    if d.nets:
        t = asks(d)
        r = route(d, base, t, options=Options(keep_off=off, effort=Scoped(Effort(lanes=True, ground=False, tier="transport-belt", inserters=("inserter", "long-handed-inserter")))))
        lay = r.layout
        j = judge(d, lay, t, routed=r)
        findings += [f for f in j.findings if not f.warning]
    w = place_wires(d, lay, keep_off=pole_off, pole=POLE)
    lay = w.layout
    findings += [f for f in w.findings if not f.warning]
    own = [k for k, e in lay.entities.items() if is_pole(e)]
    keys = []
    for r in stands:
        lay, ps, _ = join_standing(lay, r)
        keys += ps
    c = place_poles(lay, pole=POLE, standing=keys + own, keep_off=pole_off)
    findings += [f for f in c.findings if not f.warning]
    lay = merge(lay, c.layout)
    g = check_ground(lay, GROUND)
    for f in g[:10]:
        print(" ground:", f.where, f.msg[:200])
    for f in findings[:30]:
        print(" finding:", f.code, f.where, f.msg[:300])
    stood = set(keys)
    poles = {k for k, e in lay.entities.items() if is_pole(e) and k not in stood}
    left = {k for k in lay.entities if not (k in stood or k.startswith("stands") or k.startswith("+stands"))}
    standing_cells = taken
    left = {k for k in left if not (set(map(tuple, lay.cells(CAT, lay.entities[k]))) & standing_cells)}
    for name, names in parts.items():
        ks = {k for k in left if any(k == n or k.startswith(n + "/") for n in names)}
        if name.startswith("frame"):
            ks = left & poles
        if names == ["*"]:
            ks = set(left)
        left -= ks
        if name.startswith("frame"):      # the frame keeps the standing poles it is wired to
            ks |= {a for w_ in lay.wires for a, b in ((w_.a, w_.b), (w_.b, w_.a)) if a in stood and b in ks}
        s = lay.with_entities(remove=[k for k in lay.entities if k not in ks])
        s = dataclasses.replace(s, wires=tuple(w_ for w_ in lay.wires if w_.a in ks and w_.b in ks))
        write_layout(s, os.path.join(OUT, name + ".fkp"))
        from scripts.bill import bill_of
        print(f" {name}: {len(s.entities)} | " + ", ".join(f"{l.item} {l.count:g}" for l in bill_of(s).lines))
    if left:
        print(" IN NO PART:", len(left), sorted(left)[:10])
    return d, lay


if __name__ == "__main__":
    import starter
    names = starter.write()
    src = open(os.path.join(HERE, "opening.fk")).read().split("# starter")[0]
    open(os.path.join(HERE, "opening.fk"), "w").write(src + "# starter\n" + "".join(f'{n} = Literal<file="ents/{n}.ent"> @(0, 0)\n' for n in names))
    compile_design("opening.fk", {"frame": [], "power": ["plant", "pump"], "ports": ["ports"], "yard": ["b1", "b2", "b3"], "labs": ["labs"],
                                  "coalpit": ["coal"], "pits": ["fe1", "fe2", "fe3", "cu1"],
                                  **{n: [n] for n in names}, "pipes": ["*"]})

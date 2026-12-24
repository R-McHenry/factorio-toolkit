"""What every make script of this run shares: the ground, what earlier districts stand on, and the
compile steps in one call.

    from base import json
import district
    district("mall", box=(45, 114, 97, 134))        # mall.fk -> out/mall.fkp

A district routes and puts its poles inside its own box and keeps off the ground's obstacles and
every layout compiled before it (ORDER in make_all.py). Its poles join the poles of those layouts: the
file carries the near ones with their wires, since a pasted pole gets only the wires its file lists.
"""
import dataclasses, glob, json, math, os, re, sys
from fk.api import *
from fk.layout.record import WireRec
from scripts.bill import bill_of

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)
CAT = Catalog.load()
GROUND = read_terrain(os.path.join(HERE, "ground.txt"))
EAST = read_terrain(os.path.join(HERE, "ground-east.txt"))         # x 150..560, for the uranium site
HARD = frozenset().union(*(frozenset(g.blocking()) | frozenset(g.cliffs) for g in (GROUND, EAST)))
SOFT = frozenset().union(*(frozenset(g.trees) | frozenset(c for v in g.rocks.values() for c in v) for g in (GROUND, EAST)))
WOOD, IRON = "small-electric-pole", "medium-electric-pole"
REACH = 9
REACHES = {"small-electric-pole": 7.5, "medium-electric-pole": 9, "big-electric-pole": 32, "substation": 18}
SITES = {}
WEST = {"gleba": -200}          # where the rows of a ground-PLANET-wet.txt begin, if not at -130


def hard(planet):
    """The cells of a planet's ground nothing stands on."""
    if planet not in SITES:
        g = read_terrain(os.path.join(HERE, f"ground-{planet}.txt"))
        SITES[planet] = frozenset(g.blocking()) | {(x + a, y + b) for x, y in g.cliffs for a in (0, 1) for b in (0, 1)}      # a cliff's box reaches a cell further than the survey says
        SITES[planet, "wet"] = frozenset(g.blocking())
        f = os.path.join(HERE, f"ground-{planet}-wet.txt")      # wetland and ice, which the survey does not count as blocked
        if os.path.exists(f):
            rows = [l.split() for l in open(f) if len(l.split()) == 2 and l.split()[0].lstrip("-").isdigit()]
            wet = {(x, int(y)): c for y, r in rows for x, c in enumerate(r, WEST.get(planet, -130))}
            if planet == "aquilo":                              # there ice bears machines on concrete, and only the sea is hard
                SITES[planet], SITES[planet, "ice"] = frozenset(c for c in wet if wet[c] == "~"), frozenset(c for c in wet if wet[c] in "i%clf")
            else:
                SITES[planet] |= {c for c in wet if wet[c] in "wyj~#"}
    return SITES[planet]


def rect(x0, y0, x1, y1):
    return {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}


def cells(layout, but=()):
    out = set()
    for k, e in layout.entities.items():
        if not k.startswith(tuple(but) or ("\0",)):
            out |= {tuple(c) for c in layout.cells(CAT, e)}
    return out


def fit(entity, *modules):
    """The attribute of an .ent line that has robots put these modules into the machine."""
    return " items='" + json.dumps(CAT.module_requests(entity, modules), separators=(",", ":")) + "'"


def is_pole(e):
    return e.name.endswith("electric-pole") or e.name == "substation"


def apart(n, p, m, q):
    """How far a wire between two poles is: from middle to middle, and the middle of a pole of one or three cells is half a cell off its cell."""
    half = lambda name: 0 if name in ("big-electric-pole", "substation") else .5
    return math.hypot(p[0] + half(n) - q[0] - half(m), p[1] + half(n) - q[1] - half(m))


def joins_to(n, p, m, q):
    return apart(n, p, m, q) <= min(REACHES[n], REACHES[m])


SCAFFOLD = {"starter", "ovens", "bank", "beltry", "armoury"}       # comes out again


def files(name):
    """the layouts of a district: out/NAME.fkp with what is pasted later or in parts, out/NAME_*.fkp"""
    return [f for p in (name, name + "_*") for f in sorted(glob.glob(os.path.join(OUT, p + ".fkp")))]


def after(name):
    """the cells of what was compiled after `name` and stands in out/: a rib that is touched up later keeps off them, or every rib after it is to be made again"""
    names = order()[order().index(name) + 1:] + ["beacons"]
    return frozenset(c for n in names if n not in ("lantern", "swallow") for f in files(n) + (sorted(glob.glob(os.path.join(OUT, "pickets[0-9].fkp"))) if n == "pickets" else [])
                     for lay in [read_layout(f)] for k, e in lay.entities.items() if not k.startswith("+stands") for c in lay.cells(CAT, e))


class Stands:
    """The layouts compiled before `name`: the cells they take, their poles and the copper between them.
    With `lasting`, the poles of the scaffolding are not among them (its cells still are); nor are those of `loose`, which another branch of the plan pastes."""
    def __init__(self, before, lasting=False, loose=()):
        self.cells, self.poles, self.wires, self.ports, self.under = set(), {}, set(), {}, set()
        brief = set()
        for n, f in ((n, f) for n in before for f in files(n)):
            l = read_layout(f)
            self.cells |= cells(l)
            at = {}
            for k, e in l.entities.items():
                p = tuple(l.xy(e))
                if is_pole(e):
                    self.poles[p] = e.name
                    at[k] = p
                    if not k.startswith("+stands"):
                        (brief.add if n in SCAFFOLD else brief.discard)(p)
                if e.name == "roboport":
                    self.ports[p] = n
                if "underground-belt" in e.name:
                    self.under.add(p)
            for w in l.wires:
                if w.colour == "copper" and w.a in at and w.b in at:
                    self.wires.add(frozenset((at[w.a], at[w.b])))
        if lasting:
            self.poles = {p: n for p, n in self.poles.items() if p not in brief}
        for n, f in ((n, f) for n in loose for f in files(n)):
            l = read_layout(f)
            for k, e in l.entities.items():
                if is_pole(e) and not k.startswith("+stands"):
                    self.poles.pop(tuple(l.xy(e)), None)

    def near(self, lay, box, reach=REACH + 1):
        x0, y0, x1, y1 = box
        ps = sorted(p for p in self.poles if x0 - reach <= p[0] <= x1 + reach and y0 - reach <= p[1] <= y1 + reach)
        key = {p: f"+stands/p{p[0]}_{p[1]}" for p in ps}
        lay = lay.with_entities(add=[lay.entity(key[p], self.poles[p], *p) for p in ps])
        ws = [tuple(sorted(key[p] for p in w)) for w in self.wires if all(p in key for p in w)]
        return dataclasses.replace(lay, covers=tuple(lay.covers) + ("stands",),
                                   wires=tuple(lay.wires) + tuple(WireRec("0", "copper", *w) for w in sorted(ws))), list(key.values())


# The research a compile is for: what the plan has done when the ribs stand, which gives a hand two items a swing and a bulk hand four. It costs 450 red and
# green packs. Stated as "all", a hand is taken for four and a row whose cable came by one long hand passed as complete at 40 % of its speed.
HANDS = ["inserter-capacity-bonus-2"]


def order():
    from make_all import ORDER
    return ORDER


YELLOW = Effort(inserters=("inserter", "long-handed-inserter", "fast-inserter"), lanes=True, ground=True, tier="transport-belt")


def beyond(box, ports):
    """The cells of a box that none of these ports' builders reach, or only just: a tree on such a cell may stand outside, and nobody fells it."""
    return frozenset(c for c in rect(*box) if not any(x - 53 <= c[0] < x + 53 and y - 53 <= c[1] < y + 53 for x, y in ports))


def ports_of(fk):
    """Where a design's ports stand, read off its `pN = Port @(x, y)` lines."""
    return [tuple(map(int, l.split("@(")[1].split(")")[0].split(","))) for l in open(os.path.join(HERE, fk + ".fk"), encoding="utf8") if "= Port" in l]


def district(name, box, src=None, params=None, effort=YELLOW, pole=IRON, keep=(), research=None, edit=None,
             quiet=False, options=None, targets=None, gone=(), before=None, planet=None, joins=None, hold=(), later=None, over=(), but=(), loose=(), gate=False):
    """Compile NAME.fk (or `src`) into out/NAME.fkp and say what came of it. `joins`: the box whose standing poles it
    carries and joins, when that is less than its own. `edit(design, layout)` may return a
    changed (design, layout) between the route and the wires. `loose`: districts whose poles may not stand yet when this one is pasted, so it does not hang on them (`lab/hang.py`
    tells). `hold`: pieces (by the start of their key) left out of the
    file because the base has no more of them yet; `make_stores.py` gathers them into out/stores.fkp.
    `gate`: the first tile of every belt that comes in goes into out/NAME_in.fkp, to be pasted when the rest stands. Two items that share a belt, a lane each, join at
    a crossing robots may lay last, and until it lies the first to come fills both lanes; what no maker takes from the wrong one stays, and the rib stands still.
    `over`: cells the plan clears before it pastes this. `but`: findings (by code) that the make script answers for, saying why. `later`: {file: pieces} that go into out/FILE.fkp instead, by the start of their keys or by the box they lie in. `gone`: earlier districts (scaffolding) that no
    longer stand when this one is pasted. `planet`: its ground is ground-PLANET.txt and only `before` stands there."""
    force(research=research or HANDS)
    HARD = hard(planet) if planet else globals()["HARD"]
    before = list(before or ()) if planet else ["kit"] + list(before) if before is not None else ["kit"] + (order()[:order().index(name)] if name in order() else order())
    stands = Stands([b for b in before if b not in gone], lasting=name not in SCAFFOLD, loose=loose)
    d = elaborate(os.path.join(HERE, src or name + ".fk"), params)
    for m in re.split(r"^module |^\}", open(os.path.join(HERE, src or name + ".fk"), encoding="utf8").read(), flags=re.M):
        nets = re.findall(r"^\s*net (\w+)", m, re.M)
        if len(nets) > len(set(nets)):         # the language takes the last one, and says nothing
            print("  NET WRITTEN TWICE:", sorted({n for n in nets if nets.count(n) > 1}))
    say = [f for f in d.findings if not f.warning and not (f.code == "sushi-end" and "no end of" in f.msg)]       # a ring that is counted has no end
    t = asks(d)
    base = standing_layout(d)
    mine = cells(base)
    hit = mine & (stands.cells | HARD) - set(over)
    out = mine - rect(*box)
    if hit:
        print(f"  OVERLAP {len(hit)} cells: {sorted(hit)[:10]}")
    if out:
        print(f"  OUTSIDE its box: {len(out)} cells {sorted(out)[:10]}")
    x0, y0, x1, y1 = box
    ring = rect(x0 - 12, y0 - 12, x1 + 12, y1 + 12) - rect(*box)
    off = frozenset((stands.cells | HARD | ring | set(keep)) - mine)
    lay, routed = base, None
    if d.nets:
        opt = dict(keep_off=off, effort=Scoped(effort)); opt.update(options or {})
        routed = route(d, base, t, options=Options(**opt))
        lay = routed.layout
    j = judge(d, lay, t, routed=routed)
    say += [f for f in j.findings if not f.warning]
    if edit:
        try:
            d, lay = edit(d, lay)
        except Exception:                       # what the router could not do says more than what the edit missed
            for f in say[:20]:
                print("  ", f.code, f.where, f.msg[:400])
            raise
    wired = place_wires(d, lay, keep_off=off, pole=pole or IRON)
    say += [f for f in wired.findings if not f.warning]
    lay = wired.layout
    if pole:
        lay, keys = stands.near(lay, joins or box)
        own = [k for k, e in lay.entities.items() if is_pole(e) and k not in keys]
        c = place_poles(lay, targets, pole=pole, standing=keys + own, keep_off=off)
        say += [f for f in c.findings if not f.warning]
        lay = tie(merge(lay, c.layout))
    # a port's own belt on the cell where a standing line comes up would take the underground's place
    lay = lay.with_entities(remove=[k for k, e in lay.entities.items() if e.name.endswith("transport-belt") and tuple(lay.xy(e)) in stands.under])
    if gate:
        doors = {tuple(p.edge.at(p.edge.node)[0]) for k, p in d.ports.items() if k.startswith(".") and p.edge and not p.fluid and p.way == "in"}
        belts = {k for k, e in lay.entities.items() if e.name.endswith(("belt", "splitter")) and doors & {tuple(c) for c in lay.cells(CAT, e)}}
        lay = split(lay, lambda k, at: k in belts, os.path.join(OUT, name + "_in.fkp"))
    for file, which in (later or {}).items():
        lay = split(lay, which, os.path.join(OUT, file + ".fkp"))
    if hold:
        held(name, [(e.name, *lay.xy(e)) for k, e in lay.entities.items() if k.startswith(tuple(hold))])
        lay = lay.with_entities(remove=[k for k in lay.entities if k.startswith(tuple(hold))])
    w = write_layout(lay, os.path.join(OUT, name + ".fkp"))
    if not planet:
        heed(name, *(later or {}), *([name + "_in"] if gate else []))
    lone = islands(read_layout(os.path.join(OUT, name + ".fkp")))
    if lone:
        print(f"  ISLAND: poles joined to nothing that stands: {lone[:6]}")
    if loose and not any(k.startswith("+stands") for k in lay.entities):
        print("  ISLAND: no pole that is sure to stand is in reach: give `joins` a wider box")
    v = j.verdict
    say = [f for f in say if f.code not in but]
    print(f"{name}: {'complete' if v.complete and not say else 'SHORT ' + str(v)} {w.entities} entities in {box}")
    for f in say[:20]:
        print("  ", f.code, f.where, f.msg[:260])
    if not quiet:
        print("  bill", bill(lay))
    return d, lay


def joined(lay, rest, mine):
    """The circuit wires that hold a net together where the pieces `mine`, which come later, sat in the middle of it."""
    out = []
    for colour in ("red", "green"):
        def groups(wires):
            up = {}
            def top(k):
                while up.setdefault(k, k) != k:
                    k = up[k]
                return k
            for w in wires:
                if w.colour == colour:
                    up[top(w.a)] = top(w.b)
            return top, up
        whole, _ = groups(lay.wires)
        now, ends = groups(rest.wires)
        ends = sorted({k for w in lay.wires if w.colour == colour for k in (w.a, w.b)} - set(mine))
        far = lambda a, b: math.dist(lay.xy(lay.entities[a]), lay.xy(lay.entities[b]))
        parts = {}
        for k in ends:
            parts.setdefault(whole(k), {}).setdefault(now(k), []).append(k)
        for g in parts.values():
            g = list(g.values())
            while len(g) > 1:
                d, a, b, i = min((far(a, b), a, b, i) for i in range(1, len(g)) for a in g[0] for b in g[i])
                assert d <= 9, (colour, a, b, d)
                out.append(WireRec("0", colour, *sorted((a, b))))
                g[0] += g.pop(i)
    return out


def _pasted():
    """{file: its first line in spine.plan}, and {cell: the first file that brings a pole there}."""
    text = open(os.path.join(HERE, "spine.plan"), encoding="utf8").read()
    line = {}
    for n, l in enumerate(text.splitlines()):
        for f in re.findall(r"paste out/([\w.]+)\.fkp @0,0 ghosts\s*$", l.split("#")[0]):
            line.setdefault(f, n)
    owner = {}
    for f in sorted(line, key=line.get):
        p = os.path.join(OUT, f + ".fkp")
        if not os.path.exists(p):
            continue
        lay = read_layout(p)
        for k, e in lay.entities.items():
            if is_pole(e) and not k.startswith("+stands"):
                owner.setdefault(tuple(lay.xy(e)), f)
    return line, owner


def heed(*names):
    """Of the standing poles these files list, only those they need: what their own are wired to, and what a new pole would else join by itself, being in reach and there
    by then. The rest would go down with the paste as ghosts, a later district's poles years before it (the road brought a hundred of the steelworks')."""
    line, owner = _pasted()
    for name in names:
        path = os.path.join(OUT, name + ".fkp")
        lay = read_layout(path)
        there = {k for k, e in lay.entities.items() if k.startswith("+stands")}
        own = [(e.name, tuple(lay.xy(e))) for k, e in lay.entities.items() if is_pole(e) and k not in there]
        tied = {a for w in lay.wires for a, b in ((w.a, w.b), (w.b, w.a)) if a in there and b not in there}
        by_then = lambda p: p not in owner or line[owner[p]] < line.get(name, 10 ** 9)
        drop = [k for k in there - tied for e, p in ((lay.entities[k], tuple(lay.xy(lay.entities[k]))),) if not (by_then(p) and any(joins_to(e.name, p, *o) for o in own))]
        if drop:
            lay = dataclasses.replace(lay.with_entities(remove=drop), wires=tuple(w for w in lay.wires if w.a not in drop and w.b not in drop))
            write_layout(lay, path)
            print(f"  {name}: {len(drop)} poles of others left to them")


def steel_poles(*names):
    """The wooden poles of files that go up when nobody makes them any more (their maker left with the starter base), in steel: the same cells and wires, and all reach further.
    One that another file names in wood stays so: it stands by then, and no pole is built over a pole."""
    for name in names:
        path = os.path.join(OUT, name + ".fkp")
        lay = read_layout(path)
        others = [read_layout(p) for p in glob.glob(os.path.join(OUT, "*.fkp")) if os.path.basename(p) != name + ".fkp" and (WOOD in open(p, encoding="utf8").read())]
        taken = {tuple(o.xy(e)) for o in others for e in o.entities.values() if e.name == WOOD}
        old = {k: e for k, e in lay.entities.items() if e.name == WOOD and not k.startswith("+stands") and tuple(lay.xy(e)) not in taken}
        lay = dataclasses.replace(lay.with_entities(remove=list(old), add=[dataclasses.replace(e, name=IRON) for e in old.values()]), wires=lay.wires)
        write_layout(lay, path)
        print(f"  {name}: {len(old)} poles of steel")


def split(lay, which, path, settled=False):
    """`lay` without the pieces `which` (a list of how their keys start, a test of key and cell, or a box) picks: those are written to `path`.
    A box is what is pasted first, a list or a test what is pasted later; the later of the two carries what its wires lead to in the other: a pole, or a hand
    as it is set."""
    if isinstance(which, tuple):
        x0, y0, x1, y1 = which
        mine = {k for k, e in lay.entities.items() if x0 <= lay.xy(e)[0] <= x1 and y0 <= lay.xy(e)[1] <= y1}
    else:
        mine = {k for k, e in lay.entities.items() if (which(k, lay.xy(e)) if callable(which) else k.startswith(tuple(which)))}
    piece, rest = (dataclasses.replace(lay.with_entities(remove=[k for k in lay.entities if (k in mine) != has]),
                                       wires=tuple(w for w in lay.wires if (w.a in mine) == has == (w.b in mine))) for has in (True, False))
    cross = [w for w in lay.wires if (w.a in mine) != (w.b in mine)]
    first = mine if isinstance(which, tuple) else set(lay.entities) - mine
    name = {k: k if k.startswith("+stands") else "+stands/p%d_%d" % tuple(lay.xy(lay.entities[k])) for w in cross for k in (w.a, w.b) if k in first}
    late = rest if isinstance(which, tuple) else piece
    late = late.with_entities(add=[dataclasses.replace(lay.entities[k], key=n) for k, n in name.items()])
    late = dataclasses.replace(late, covers=tuple(dict.fromkeys(tuple(late.covers) + ("stands",))),
                               wires=tuple(late.wires) + tuple(WireRec("0", w.colour, *sorted((name.get(w.a, w.a), name.get(w.b, w.b)))) for w in cross))
    piece, rest = (piece, late) if isinstance(which, tuple) else (late, rest)
    if not isinstance(which, tuple):
        rest = dataclasses.replace(rest, wires=tuple(rest.wires) + tuple(joined(lay, rest, mine)))
    write_layout(piece, path)
    lone = islands(read_layout(path))
    if lone and not settled:               # writing a layout joins the poles its wires left out: write it whole, then split what came of it
        write_layout(lay, path)
        return split(read_layout(path), which, path, settled=True)
    print(f"  {os.path.basename(path)}: {len(piece.entities)} entities" + (f", poles joined to nothing: {lone[:4]}" if lone else ""))
    return rest


def bridge(name, *others, planet=None):
    """Joins out/NAME.fkp to the poles of files compiled after it but pasted before it: a wire if one reaches, else the fewest
    medium poles on free ground between."""
    p = os.path.join(OUT, name + ".fkp")
    lay, rest = read_layout(p), [read_layout(os.path.join(OUT, o + ".fkp")) for o in others]
    mine = {tuple(lay.xy(e)): (e.name, k) for k, e in lay.entities.items() if is_pole(e) and not k.startswith("+stands")}
    there = {tuple(l.xy(e)): e.name for l in rest for k, e in l.entities.items() if is_pole(e) and not k.startswith("+stands")}
    a, b = min(((a, b) for a in mine for b in there), key=lambda ab: math.dist(*ab))
    bad = set(hard(planet)).union(cells(lay), *(cells(l) for l in rest))
    free = rect(min(a[0], b[0]) - 6, min(a[1], b[1]) - 6, max(a[0], b[0]) + 6, max(a[1], b[1]) + 6) - bad
    N = "medium-electric-pole"
    came, ring, end = {a: None}, [a], None
    while ring and not end:
        end = min(((math.dist(c, q), c, q) for c in ring for q in there if joins_to(mine[c][0] if c in mine else N, c, there[q], q)), default=None)
        nxt = [c for c in sorted(free, key=lambda c: math.dist(c, b)) if c not in came and any(joins_to(N, c, mine[r][0] if r in mine else N, r) for r in ring)]
        came |= {c: next(r for r in ring if joins_to(N, c, mine[r][0] if r in mine else N, r)) for c in nxt} if not end else {}
        ring = nxt
    if not end:
        return print(f"  ISLAND: no way from {name} to the poles of {others}")
    way = [end[1]]
    while came[way[0]]:
        way.insert(0, came[way[0]])
    keys = [mine[a][1]] + [f"+power/b{x}_{y}" for x, y in way[1:]] + ["+stands/p%d_%d" % end[2]]
    lay = lay.with_entities(add=[lay.entity(k, "medium-electric-pole", *c) for k, c in zip(keys[1:-1], way[1:])]
                            + ([lay.entity(keys[-1], there[end[2]], *end[2])] if keys[-1] not in lay.entities else []))
    write_layout(dataclasses.replace(lay, covers=tuple(dict.fromkeys(tuple(lay.covers) + ("power", "stands"))),
                                     wires=tuple(lay.wires) + tuple(WireRec("0", "copper", *sorted(ab)) for ab in zip(keys, keys[1:]))), p)
    print(f"  {name}: joined to the pole at {end[2]}" + (f" by way of {way[1:]}" if way[1:] else ""))


def held(name, pieces):
    """Notes what a district leaves for later, in ents/held.json."""
    p = os.path.join(HERE, "ents", "held.json")
    was = json.load(open(p)) if os.path.exists(p) else {}
    was[name] = pieces
    json.dump(was, open(p, "w"), indent=1, sort_keys=True)


def tie(lay):
    """The design's own poles that no copper reaches (a signal's poles) joined to the nearest pole that has it."""
    ps = {k: (tuple(lay.xy(e)), e.name) for k, e in lay.entities.items() if is_pole(e)}
    lone, more = set(islands(lay)), []
    for k in sorted(k for k, (p, _) in ps.items() if p in lone):
        near = sorted((math.dist(ps[k][0], p), q) for q, (p, n) in ps.items() if p not in lone and joins_to(ps[k][1], ps[k][0], n, p))
        if near:
            more.append(WireRec("0", "copper", *sorted((k, near[0][1]))))
            lone.discard(ps[k][0])
    return dataclasses.replace(lay, wires=tuple(lay.wires) + tuple(more)) if more else lay


def islands(lay):
    """The poles of a layout no copper path joins to a pole that stood before it."""
    at = {k: k for k, e in lay.entities.items() if is_pole(e)}

    def root(k):
        while at[k] != k:
            k = at[k]
        return k
    for w in lay.wires:
        if w.colour == "copper" and w.a in at and w.b in at:
            at[root(w.a)] = root(w.b)
    good = {root(k) for k in at if k.startswith("+stands")} or {root(k) for k in list(at)[:1]}      # the first site of a planet
    return sorted(tuple(lay.xy(lay.entities[k])) for k in at if root(k) not in good)


def part(name, d, lay, paths, near=None, nets=None):
    """out/NAME.fkp: only the instances named, for a district pasted in stages. It carries every pole of the
    district, or with `near`=N the poles within N cells of what it holds."""
    poles = {k for k, e in lay.entities.items() if is_pole(e)}
    s = select(lay, d, paths, anchors=tuple(poles), nets=nets)
    if near is not None:
        own = [lay.xy(e) for k, e in s.entities.items() if any(k.startswith(p) for p in paths)]
        far = [k for k in s.entities if k in poles and not any(k.startswith(p) for p in paths)
               and min(max(abs(lay.xy(s.entities[k])[0] - x), abs(lay.xy(s.entities[k])[1] - y)) for x, y in own) > near]
        kept = {k for k in s.entities if k in poles} - set(far)
        tied = {a for w in s.wires if w.colour == "copper" for a, b in ((w.a, w.b), (w.b, w.a)) if b in kept and not b.startswith("+stands")}
        far = [k for k in far if not (k.startswith("+stands") and k in tied)]      # what the kept poles hang on stays
        s = s.with_entities(remove=far)
        s = dataclasses.replace(s, wires=tuple(w for w in s.wires if w.a in s.entities and w.b in s.entities))
    w = write_layout(s, os.path.join(OUT, name + ".fkp"))
    lone = islands(read_layout(os.path.join(OUT, name + ".fkp")))
    if lone:
        print(f"  ISLAND in {name}: {lone[:6]}")
    print(f"  {name}: {w.entities} entities, bill {bill(s)}")


def worked_out(least=1500, reach=2, ground=GROUND):
    """An `edit` that leaves out the drills with less than `least` ore under them (5x5 cells)."""
    def edit(d, lay):
        gone = []
        for k, e in lay.entities.items():
            if e.name == "electric-mining-drill":
                x, y = lay.xy(e)
                ore = ground.resources[dict(e.attrs)["resource"]]
                if sum(ore.get(c, 0) for c in rect(x - reach, y - reach, x + reach, y + reach)) < least:
                    gone.append(k)
        print(f"  {len(gone)} drills left out: too little ore")
        return d, lay.with_entities(remove=gone)
    return edit


def bill(lay):
    keep = lay.with_entities(remove=[k for k in lay.entities if k.startswith("+stands")])
    return {l.item: l.count for l in bill_of(dataclasses.replace(keep, wires=())).lines}

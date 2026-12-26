"""What every make script of keystone shares.

A district is one NAME.fk compiled whole, then written as a FRAME (its poles and roboports, wired to what stands) and
any number of PARTS (everything else, by the instance names in the source). Only a frame ever carries poles, so a part
can be pasted, taken out and pasted again without touching a wire. Files land in out/."""
import dataclasses
import os, sys
import re
from collections import Counter, defaultdict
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

OPEN = {"N": (0, -1), "E": (1, 0), "S": (0, 1), "W": (-1, 0)}
def beside_pipes(layouts):
    """The cells a pipe would join what stands from: the four beside each pipe, and the one a pipe-to-ground opens on. The router knows standing pipes only as cells that are taken."""
    out = set()
    for l in layouts:
        for e in l.entities.values():
            if e.name not in ("pipe", "pipe-to-ground"): continue
            x, y = l.xy(e)
            for a, b in openings(l, e): out.add((x + a, y + b))
    return out

def openings(l, e): return list(OPEN.values()) if e.name == "pipe" else [OPEN["NESW"[(l.dir(e) or 0) // 4]]]
def strangers(lay, standing, joins=(), at=(0, 0)):
    """Pipes of `lay` that meet a pipe of `standing` outside `joins`: the game joins any two that face each other, whatever they carry."""
    P = ("pipe", "pipe-to-ground"); there = {tuple(l.xy(e)): (l, e) for l in standing for e in l.entities.values() if e.name in P}; out = set()
    for e in lay.entities.values():
        if e.name not in P: continue
        x, y = lay.xy(e); x += at[0]; y += at[1]
        if (x, y) in there or (x, y) in joins: continue
        for a, b in openings(lay, e):
            o = there.get((x + a, y + b))
            if o is not None and (-a, -b) in openings(*o): out.add(((x, y), (x + a, y + b)))
    return sorted(out)

REACH = {"pipe-to-ground": 10, "underground-belt": 5, "fast-underground-belt": 7, "express-underground-belt": 9}
def crossed(lay, others, at=(0, 0)):
    """Undergrounds of `lay` that would pair otherwise once `others` stand there too, or that break a pair of theirs: the game joins the nearest of a kind in line. `others`: (layout, shift). Gives cells of `lay`."""
    def ends(l, d, who): return [((l.xy(e)[0] + d[0], l.xy(e)[1] + d[1]), e.name, (l.dir(e) or 0) // 4 % 2, who) for e in l.entities.values() if e.name in REACH]
    mine = ends(lay, at, 0); taken = {c for c, *_ in mine}; theirs = [e for k, (l, d) in enumerate(others) for e in ends(l, d, k + 1) if e[0] not in taken]; out = set()
    lines = defaultdict(list)
    for c, n, ax, who in mine + theirs: lines[n, ax, c[0] if ax == 0 else c[1]].append((c[1] if ax == 0 else c[0], who, c))
    for (n, ax, _), row in lines.items():
        row.sort()
        for (a, w1, c1), (b, w2, c2) in zip(row, row[1:]):      # neighbours in a line, of two drawings, near enough to join and facing each other underground
            if w1 != w2 and 0 in (w1, w2) and b - a <= REACH[n] and (n, c1, c2) and FACING(n, c1, c2, w1, w2, lay, at, others): out.add(c1 if w1 == 0 else c2)
    return sorted(out)
def FACING(n, c1, c2, w1, w2, lay, at, others):
    """Does the end at c1 run underground towards c2, and c2 towards c1?"""
    def way(c, w):
        l, d = (lay, at) if w == 0 else others[w - 1]
        e = next(e for e in l.entities.values() if e.name == n and (l.xy(e)[0] + d[0], l.xy(e)[1] + d[1]) == c); o = OPEN["NESW"[(l.dir(e) or 0) // 4]]
        if n == "pipe-to-ground": return (-o[0], -o[1])                    # it opens one way and runs the other
        return o if dict(e.attrs).get("ug") == "in" else (-o[0], -o[1])      # a belt going in runs on ahead, one coming out came from behind
    s = lambda v: (v > 0) - (v < 0); t = (s(c2[0] - c1[0]), s(c2[1] - c1[1]))
    return way(c1, w1) == t and way(c2, w2) == (-t[0], -t[1])

def join_islands(lay, off, standing=()):
    """Poles the compile leaves in a net of their own (it wires for coverage and says nothing of it): each such island is joined to the rest by its shortest gap, over poles set on free ground between."""
    pole = {k: tuple(lay.xy(e)) for k, e in lay.entities.items() if is_pole(e) and not k.startswith("=")}; reach = lambda k: {"small-electric-pole": 7.5, "medium-electric-pole": 9, "big-electric-pole": 30, "substation": 18}[lay.entities[k].name]
    top = {k: k for k in pole}
    def root(k):
        while top[k] != k: k = top[k]
        return k
    for w in lay.wires:
        if w.colour == "copper" and w.a in pole and w.b in pole: top[root(w.a)] = root(w.b)
    # what stands keeps its own wires in the game, whatever the layout says: one net
    old = [k for k in pole if k in standing]; made = []
    for a, b in zip(old, old[1:]): top[root(a)] = root(b)
    taken = cells(lay) | off
    while len({root(k) for k in pole}) > 1:
        main = Counter(root(k) for k in pole).most_common(1)[0][0] if not old else root(old[0]); best = None
        for a in pole:
            if root(a) == main: continue
            for b in pole:
                if root(b) != main: continue
                d = ((pole[a][0] - pole[b][0]) ** 2 + (pole[a][1] - pole[b][1]) ** 2) ** .5
                if best is None or d - min(reach(a), reach(b)) < best[0]: best = (d - min(reach(a), reach(b)), a, b, d)
        _, a, b, d = best; chain, n = [a], 0 if d <= min(reach(a), reach(b)) else int(d // 7.5)
        for i in range(1, n + 1):
            x, y = (round(pole[a][q] + (pole[b][q] - pole[a][q]) * i / (n + 1)) for q in (0, 1))
            c = min(((x + u, y + v) for u in range(-2, 3) for v in range(-2, 3) if (x + u, y + v) not in taken), key=lambda c: (c[0] - x) ** 2 + (c[1] - y) ** 2, default=None)
            if c is None: print("  NO ROOM for a pole near", (x, y)); return lay
            k = f"+power/join{len(made)}"; made.append(k); taken.add(c); chain.append(k); m = next(e for q, e in lay.entities.items() if e.name == "medium-electric-pole" and q.startswith("+")); lay = lay.with_entities([dataclasses.replace(m, key=k, attrs=(), piece=type(m.piece)(c[0], c[1], None, m.piece.node))]); pole[k] = c; top[k] = k
        for u, v in zip(chain, chain[1:] + [b]): lay = dataclasses.replace(lay, wires=tuple(lay.wires) + (dataclasses.replace(next(w for w in lay.wires if w.colour == "copper"), a=u, b=v),)); top[root(u)] = root(v)
        print("  an island of poles joined:", pole[a], "to", pole[b], "over", n, "poles")
    return lay
def district(name, box, stands, parts, src=None, params=None, research="none", tier=None, pole=POLE, keep=(), hands=("inserter", "long-handed-inserter"), ground=True, joins=(), others=()):
    """`joins`: the cells where this district's own pipes are meant to meet standing ones. `others`: (layout, shift) of drawings pasted beside this one; a route whose undergrounds would pair with theirs is laid again without those cells."""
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
    ports |= {(l.xy(e)[0] + dx, l.xy(e)[1] + dy) for l, (dx, dy) in others for e in l.entities.values() if e.name == "roboport"}
    far = {c for c in rect(*box) if not built_from(ports, c)}
    if mine & far: print("  OUTSIDE every port's reach:", sorted(mine & far)[:8])
    off = off | (far - mine)
    near = beside_pipes([r.layout for r in stands.readings]) - set(joins) - stands.cells
    if joins: off = off | (near - mine)
    lay, routed = base, None
    if d.nets:
        t = asks(d)
        beside = [(r.layout, (0, 0)) for r in stands.readings] + list(others)
        for again in range(6):
            routed = route(d, base, t, options=Options(keep_off=off, effort=Scoped(Effort(lanes=True, ground=ground, inserters=hands, tier=tier or "transport-belt"))))
            lay = routed.layout; bad = crossed(lay, beside)
            if not bad: break
            print("  undergrounds that would pair with another drawing's, laid again without", bad); off = off | (set(bad) - mine)
        else: print("  UNDERGROUNDS STILL PAIR WITH ANOTHER DRAWING'S:", bad)
        j = judge(d, lay, t, routed=routed)
        say += [f for f in j.findings if not f.warning]
    on = (cells(lay) & (stands.cells | HARD))      # a port named on a standing pole laid its belt there: the pole went, and the eastern half of the base with it
    if on: print('  LAID ON WHAT STANDS:', sorted(on)[:12])
    w = place_wires(d, lay, keep_off=off, pole=pole); say += [f for f in w.findings if not f.warning]; lay = w.layout
    own = [k for k, e in lay.entities.items() if is_pole(e)]
    keys = []
    for r in stands.readings:
        lay, ps, _ = join_standing(lay, r); keys += ps
    c = place_poles(lay, pole=pole, standing=keys + own, keep_off=off); say += [f for f in c.findings if not f.warning]
    # a pole outside the box only bridges two standing nets that the edge of the reading cut apart
    lay = merge(lay, c.layout); out = [k for k, e in lay.entities.items() if is_pole(e) and k.startswith('+power') and tuple(lay.xy(e)) not in rect(*box)]
    lay = dataclasses.replace(lay.with_entities(remove=out), wires=tuple(w for w in lay.wires if w.a not in out and w.b not in out))
    lay = join_islands(plain_names(lay), off, set(keys))
    old = {k for k in lay.entities if k in set(keys)}
    there = {tuple(r.layout.xy(e)) for r in stands.readings for e in r.layout.entities.values() if is_pole(e)}; old |= {k for k, e in lay.entities.items() if is_pole(e) and tuple(lay.xy(e)) in there}      # a standing pole outside the joined net is standing all the same: carried along, it stretched a paste over ground nobody has seen, and the whole paste was refused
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
    odd = strangers(lay, [r.layout for r in stands.readings], joins)
    if odd: print("  PIPES THAT MEET STANDING ONES (say which are meant with joins=):", odd[:10])
    print(f"{name}: {len(lay.entities)} pieces;", "clean" if not say else f"{len(say)} findings")
    for f in sorted(say, key=lambda f: ("unrouted", "no-route", "partly-connected", "short", "leak").index(f.code) if f.code in ("unrouted", "no-route", "partly-connected", "short", "leak") else 9)[:15]: print("   ", f.code, f.where, f.msg[:220])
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

# The least load a silo sends of an item: Spine asks for the count's odd part; ten left aboard from the trip before made ninety of a hundred, and the rocket never went. Half of it
LEAST = ('math.min(count % whole > 0 and count % whole or whole, math.ceil(whole / 2))', '(FROM[item] and count <= 5) and 1 or math.ceil(math.min(count % whole > 0 and count % whole or whole, math.ceil(whole / 2)) / 2)')      # five or fewer from another planet: one will do. A list of five foundries (least two) beside a list of one held the ship over Vulcanus for the sixth, which lay beside a ready rocket
def least(text):
    """Spine's cargo script with our least loads, and a margin on each planet's silo: trip 4 is its bill to the piece, but the works round it eat of the same pad. On Vulcanus the silo's maker stood at 794 steel and 183 engines while the ship fetched the whole load again; with thirty engines over, ten were short."""
    assert LEAST[0] in text; text = text.replace(*LEAST); k = text.find('["4"] = {')
    if k < 0: return text
    e = text.index("}", k); four = text[k:e]
    for item, n in (("steel-plate", 1400), ("electric-engine-unit", 300)): four = re.sub(rf'\["{item}"\] = \d+', f'["{item}"] = {n}', four)
    if text.startswith('local PLANET = "fulgora"'): four = four.replace('["concrete"] = 1000', '["concrete"] = 1300'); assert "1300" in four      # the plants' maker keeps 240 by it: the silo's stood at 766 and the ship over Nauvis for a second thousand
    text = text[:k] + four + text[e:]
    # "keep" makes a planet's pad ask for all its earlier trips' goods too, so that a hold gets rid of leftovers; "stay" is the same list alone, for when the ship calls there with another planet's goods aboard: Vulcanus took the pad, the ports and the robots meant for Fulgora out of her
    if text.startswith('local PLANET = "vulcanus"'):      # five rockets go up from there at each call (packs, foundries, calcite, drills) and all their parts come from home: with a hundred of each she hung over Vulcanus, "loaded" but for fifty calcite
        k = text.find('["keep"] = {'); e = text.index("}", k); keep = text[k:e]
        for item in ("low-density-structure", "processing-unit", "rocket-fuel"): keep = keep.replace(f'["{item}"] = 100', f'["{item}"] = 250'); assert f'["{item}"] = 250' in keep, item
        keep, n = re.subn(r'\["refined-concrete"\] = 100, ', "", keep); assert n == 1; keep, n = re.subn(r'\["lubricant-barrel"\] = 5, ', "", keep); assert n == 1      # her foundry takes twenty for each foundry and never stops: eighteen stood ready, and she waited over Nauvis for concrete nobody made any more
        text = text[:k] + keep + text[e:]; text = text.replace('["4"] = {', '["4"] = {["refined-concrete"] = 200, ["lubricant-barrel"] = 20, ', 1)      # ten foundries; more from M11 on, with the lime rounds' parts. The barrels: all thirty go once, and nobody sends the empty ones back; asked for by the list for good they held her over Nauvis
    if text.startswith('local PLANET = "fulgora"'):      # spare rods and fast belts, which the bench made to the piece: no more came, and she waited over Nauvis with Gleba's first load
        for item in ("fast-transport-belt", "lightning-rod"): text, n = re.subn(rf'(\["keep"\] = \{{[^}}]*?)\["{item}"\] = \d+, ', r"\1", text); assert n == 1, item
    m = re.search(r'\["keep"\] = (\{[^}]*\})', text)
    return text if not m else text[:m.start()] + f'["stay"] = {m[1]}, ' + text[m.start():]

def threeround(parts, lime="", full=False):
    """The freighter's round of all three planets: Vulcanus, Gleba, Fulgora and home, four legs of some 430 rounds each. Vulcanus to Fulgora leads back past Nauvis: with Gleba last it was five, and with 1,300 aboard she came to Fulgora with none and went to pieces on the way home. Seventeen hundred rounds, and plates for the press to make seven hundred more on the way. FULL: from M11 on what she carries is packs for the labs of Gleba (make_glabs.py), and none of Gleba's own."""
    m, a, e = (1500, "quiet>60", 1500) if full else (600, "quiet>60", 300)      # none of Gleba's packs come home: its labs stand there
    return "lua/route.lua name=swallow home=firearm-magazine<600 nauvis:firearm-magazine>1600,iron-plate>2400,ice>100," + ",".join(f"{i}>{n}" for i, n in parts) + f" vulcanus:metallurgic-science-pack>{m},{lime}quiet>60,ice>100 gleba:{a} fulgora:electromagnetic-science-pack>{e},quiet>60"
PACKS = "metallurgic-science-pack=400 electromagnetic-science-pack=400 spoilage=4000 electric-engine-unit=400"
SPARES = " electromagnetic-plant=6 foundry=4 big-mining-drill=5"      # what an attack takes and nobody at home makes
SPIDER = " spidertron=1"      # Gleba's comes home with the freighter and waits in the pad for Albatross: beside the egg cells it died in one chain, away from the guns in another      # what home's labs keep by them; the rest goes to Gleba. And what is left in the freighter's hold: packs gone bad and motors took fourteen slots, and no rocket of plates went in any more
PLATES = "game --file out/cargo_yard.lua hub=swallow trip=round as=round      # fifteen hundred plates over her own fifteen hundred: the round's rounds"

def ahead(text, cargo, planet, pad, marks):
    """The freighter's list goes on to the next trip as soon as this one has landed, and the pad's too, or she would carry the next load to and fro till the works ask for it. She used to keep the list till the works stood, came home and loaded it all a second time: what the benches had made to the piece was gone, 264 fast belts lay twice on Fulgora and Gleba's fifty never came.
    MARKS are (the works' paste, its layout, a piece only this trip brings, the list then): one such piece is pasted once more under a name of its own, and when it stands the load is down. (`ghosts` and `stands` count on Nauvis alone.) Not for the silos' own load: its machine lay in Gleba's store already, the list was cleared with 190 steel missing, and the silo stood."""
    out = []
    for label, layout, piece, trip in marks:
        lines = [f"  game --file out/{cargo}.lua {to} trip={trip}" for to in (f"pad={pad}", "hub=swallow")][trip == "0":]
        for line in lines if trip != "0" else (): assert text.count(line + "\n") == 1, line; text = text.replace(line + "\n", "")
        assert f" {label}: paste" in text, label
        e = next(l for l in open(os.path.join(HERE, layout)) if l.startswith("e ") and l.split()[2] == piece); name = "landed_" + label
        open(os.path.join(OUT, name + ".fkp"), "w").write(f"fkp 3 {name}\ne x " + e.split(" ", 2)[2])
        out += [f"[ when done {label}      # landed (base.py, ahead)", "  at +20s", f"  l_{label}: paste out/{name}.fkp @0,0 ghosts on {planet}", f"  when built l_{label}" + (f" or built {label}" if trip == "0" else ""), *lines, "]"]
    i = text.index("\non ") + 1; return text[:i] + "\n".join(out) + "\n" + text[i:]

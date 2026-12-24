"""A small `.fk` module written from a recipe, tried from small shapes to larger ones until the toolkit compiles one complete.
Uses only ``fk.api`` (B18).

    python3.12 -m scripts.author logistic-science-pack 15/min -o green.fk --make make_green.py

    from scripts.author import author
    m = author("logistic-science-pack", "15/min")       # or 0.25/s, 900/h; the kinds: machine=, belt=, inserter=, fuel=, research=
    m.write("green.fk")
    m.ports["inserter"]                                  # End(item, out, cell, side, rate, fluid)

The toolkit places no machine (R5), and this keeps it so: the script writes source, which the player reads, changes and compiles
like their own. What it writes is a cell, one machine with the belts and pipes that pass it from west to east, a ``Stack`` of ``n``
cells, and a port for each thing taken or made. A row that is too long turns back: the next row is fed by the end of the one above it,
turned about, so no line crosses another and none is split. The nets are written and the router lays them.

- ``make_plan``: the machine, how many, and what passes each: two solids to a belt, one a lane, where a lane carries each.
- ``shapes``: every way to pass those lines above and below the machine, the most promising first.
- ``write``: one shape as source; ``compile_source``: its verdict, with poles.
- ``author``: the first shape that is complete with two machines and then with all of them.
"""
from __future__ import annotations

import argparse
import dataclasses
import itertools
import math
import os
import re
import sys
import tempfile
import time

if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fk.api import (Catalog, Effort, Misuse, Options, Scoped, asks, elaborate, force, force_stated, hand_cells, judge,
                    merge, place_poles, technologies, write_layout)

from scripts._common import plural
from scripts.hierarchy import route_hierarchy


class CannotAuthor(Misuse):
    """No module can be written as asked: the message says why and what to do, ``why`` in a word."""

    def __init__(self, msg, why="", **kw):
        super().__init__(msg, **kw)
        self.why = why


# -- what is researched, and the kinds it offers ---------------------------------------------------

def is_recycling(r):
    return "recycling" in (r.get("categories") or [r.get("category")])


class Kinds:
    """What a research offers: the recipes it gives, and so the machines, belts, hands and poles there are to build."""

    def __init__(self, catalog=None):
        self.cat = catalog or Catalog.load()
        self.tech = technologies()
        self.unlock, self.makes, self._closure = {}, {}, {}
        for t in self.tech.values():
            for r in t.unlocks:
                self.unlock.setdefault(r, []).append(t.name)
        for r in self.cat.recipes():
            if not is_recycling(r):
                for p in r["products"]:
                    self.makes.setdefault(p["name"], []).append(r["name"])
        plain = [r for r in self.cat.recipes() if not is_recycling(r)]
        #: whether the technologies are this data set's own (one with none of its own reads the plain game's)
        self.told = sum(bool(r.get("enabled")) or r["name"] in self.unlock for r in plain) > 0.6 * len(plain)
        self.hands = self._hands()              # {electric inserter: how far it reaches}
        self.belts = self._belts()              # every belt there is to build, the slowest first

    def closure(self, tech):
        """A technology with all that comes before it."""
        if tech not in self._closure:
            done, todo = set(), [tech]
            while todo:
                t = todo.pop()
                if t not in done:
                    done.add(t)
                    todo += self.tech[t].prerequisites
            self._closure[tech] = frozenset(done)
        return self._closure[tech]

    def recipe_ways(self, name):
        """The sets of technologies that each give a recipe: one empty set where it needs none, none where nothing ever gives it. A
        furnace, and a recycler, works by what is put in it, whatever is researched."""
        r = self.cat.recipe(name)
        if r.get("enabled") or not self.told or all(e["type"] == "furnace" for e in self.crafters(r)):
            return [frozenset()]
        return [self.closure(t) for t in self.unlock.get(name, ())]

    def entity_ways(self, name):
        """The same for an entity: the recipes that make the item it is placed by."""
        return [w for item in self.cat.entity(name).get("placed_by") or () for r in self.makes.get(item, ())
                for w in self.recipe_ways(r)]

    @staticmethod
    def least(ways):
        return min(ways, key=lambda w: (len(w), sorted(w)), default=None)

    def has(self, name, done):
        return any(w <= done for w in self.entity_ways(name))

    def crafters(self, recipe, name=None):
        """The machines that make a recipe, or the one named where it does."""
        cats = set(recipe.get("categories") or [recipe.get("category")])
        return [e for e in self.cat.entities() if cats & set(e.get("crafting_categories") or ()) and e.get("placed_by")
                and name in (None, e["name"])]

    def _hands(self):
        out = {}
        for e in self.cat.entities():
            if e["type"] == "inserter" and (e.get("energy") or {}).get("source") == "electric":
                (px, py), (dx, dy) = hand_cells(e["name"], (0, 0))
                if (px, py) == (-dx, -dy) and 1 <= max(abs(px), abs(py)) <= 2:
                    out[e["name"]] = max(abs(px), abs(py))
        return out

    def _belts(self):
        """Not one whose underground is shorter than the router's tunnels, which are the plain game's (Bob's first belt)."""
        def tunnel(b):
            return self.cat.entity(self.cat.tier_mate(b, "underground")).get("max_distance") or 0
        return sorted((e["name"] for e in self.cat.entities() if e["type"] == "transport-belt" and tunnel(e["name"]) >= 5),
                      key=self.cat.belt_throughput)


def leaves(kinds, done):
    """The technologies of a set that none of the others needs: naming them names the set."""
    return sorted(t for t in done if not any(t != u and t in kinds.closure(u) for u in done))


# -- the plan: how many machines, and what each belt and pipe carries ------------------------------

@dataclasses.dataclass(frozen=True)
class Line:
    """One belt or pipe past the machines. ``items``: one, or two on a belt, one a lane."""
    items: tuple
    out: bool = False
    fluid: bool = False
    flows: tuple = ()           # of each item, a machine's share, items a second

    @property
    def flow(self):
        return sum(self.flows)


@dataclasses.dataclass
class Plan:
    recipe: str
    product: str                # the rate is of this
    machine: str
    count: int
    rate: float                 # a second, what ``count`` machines make of the product, less what they take of it
    needs: dict                 # a machine's, a second, its fuel included
    makes: dict
    fuel: str
    belt: str
    hands: tuple
    poles: tuple
    research: object            # as ``force`` takes it
    lines: list
    kinds: Kinds
    exact: bool = False         # the duty is written whatever it is
    fits: bool = True           # whether hands can serve a machine at full speed
    duty: float = 1.0           # the part of its full speed asked of each machine: below 1 where hands cannot serve one at that


def rate_of(rate):
    """``"15/min"``, ``"0.25/s"``, ``"900/h"`` or a number (a second) -> a second."""
    if isinstance(rate, (int, float)) and rate > 0:
        return float(rate)
    m = re.fullmatch(r"\s*([\d.]+)\s*/\s*(s|sec|second|m|min|minute|h|hour)\s*", str(rate))
    if not m or float(m[1]) <= 0:
        raise Misuse(f"rate {rate!r}: write a number and a time, 15/min, 0.25/s or 900/h")
    return float(m[1]) / {"s": 1, "m": 60, "h": 3600}[m[2][0]]


def a_minute(r):
    return f"{r * 60:.4g}"


def at_most(r):
    """A rate a minute, rounded down to three figures."""
    r *= 60
    step = 10 ** (math.floor(math.log10(r)) - 2)
    return f"{math.floor(r / step + 1e-6) * step:.4g}"


@dataclasses.dataclass
class Offer:
    """What a compile may use: its research as ``force`` takes it, the technologies that is, and the kinds they give."""
    research: object
    done: frozenset
    belts: list                 # the slowest first
    hands: tuple
    poles: tuple

    @property
    def belt(self):
        return self.belts[0]


_OWN = [None]                   # the research stated here, where the script stated none


def offer(kinds, recipes, *, machine=None, belt=None, inserter=None, research=None):
    """The research stated (``research``, else the script's own ``force``), or where there is none the least that gives the
    recipes, a machine for each, belts, hands and pipes; and what is there to build with it. States it (``force``)."""
    k, cat, hands = kinds, kinds.cat, kinds.hands
    if inserter is not None:
        inserter = (inserter,) if isinstance(inserter, str) else tuple(inserter)
        for h in inserter:
            if h not in hands:
                raise CannotAuthor(f"{h} is no electric inserter: {', '.join(hands)} are", "wrong-inserter")
    if belt is not None and belt not in k.belts:
        raise CannotAuthor(f"{belt} is no belt: {', '.join(k.belts)} are", "wrong-belt")
    stated = force_stated()
    if research is None and stated is not None and stated.research != _OWN[0]:
        research = stated.research
    if research is not None:
        force(research)
        names = [t.strip() for t in research.split(",")] if isinstance(research, str) else list(research)
        done = frozenset(k.tech) if names == ["all"] else frozenset().union(*(k.closure(t) for t in names if t != "none"))
        for name in recipes:
            if not any(w <= done for w in k.recipe_ways(name)):
                raise CannotAuthor(f"{name} is not researched: it comes with {' or '.join(sorted(k.unlock[name]))}", "not-researched")
    else:
        low = belt or k.belts[0]
        ways = [k.recipe_ways(name) for name in recipes]
        ways += [[w for e in k.crafters(cat.recipe(name), machine) for w in k.entity_ways(e["name"])] for name in recipes]
        ways += [[w for h, n in hands.items() if n == reach for w in k.entity_ways(h)] for reach in (1, 2)]
        ways += [k.entity_ways(n) for n in (low, cat.tier_mate(low, "underground"), cat.tier_mate(low, "splitter"), *(inserter or ()))]
        ways.append([w for p in cat.electric_poles() for w in k.entity_ways(p["name"])])
        if any(i.get("type") == "fluid" for name in recipes for part in ("ingredients", "products") for i in cat.recipe(name)[part]):
            ways += [[w for e in cat.entities() if e["type"] == t for w in k.entity_ways(e["name"])] for t in ("pipe", "pipe-to-ground")]
        done = frozenset().union(*(k.least(w) or () for w in ways))
        research = tuple(leaves(k, done)) or "none"
        _OWN[0] = force(research).research
    inserter = inserter or tuple(h for h in hands if k.has(h, done))
    if not inserter:
        raise CannotAuthor("no electric inserter is researched: electronics gives the first", "not-researched")
    poles = tuple(p["name"] for p in sorted(cat.electric_poles(), key=lambda p: p["max_wire_distance"])
                  if p["tile_width"] == 1 and k.has(p["name"], done))
    return Offer(research, done, [belt] if belt else [b for b in k.belts if k.has(b, done)], inserter, poles)


def find_recipe(k, what):
    """A recipe by its name, or the one that makes the item so named."""
    if k.cat.has_recipe(what):
        return what
    found = k.makes.get(what, [])
    if len(found) == 1:
        return found[0]
    raise CannotAuthor(f"no recipe is named {what}" + (f"; these make it, name one: {', '.join(found)}" if found else
                       " and none makes it: check the name (hyphens, as in iron-gear-wheel)"), "no-recipe")


def make_plan(what, rate, *, machine=None, belt=None, inserter=None, fuel=None, research=None, pair=True, product=None, exact=False,
              kinds=None):
    """How many machines of which kind, and what each belt and pipe past them carries. ``product``: what the rate is of, where the
    recipe gives several things; ``exact``: each machine is asked for just its part of the rate, not for its full speed."""
    k = kinds or Kinds()
    cat, name = k.cat, find_recipe(k, what)
    r = cat.recipe(name)
    if not k.crafters(r):
        raise CannotAuthor(f"no machine makes {name}: it is made by hand or in a way of its own "
                           f"({', '.join(r.get('categories') or [r.get('category')])})", "no-machine")
    if not k.crafters(r, machine):
        raise CannotAuthor(f"{machine} does not make {name}: {', '.join(e['name'] for e in k.crafters(r))} do", "wrong-machine")
    if not k.recipe_ways(name):
        raise CannotAuthor(f"no technology gives {name}: the game never lets a machine make it", "never-given")
    o = offer(k, [name], machine=machine, belt=belt, inserter=inserter, research=research)
    have = [e for e in k.crafters(r, machine) if machine or k.has(e["name"], o.done)]
    if not have:
        raise CannotAuthor(f"no machine that makes {name} is researched: {', '.join(e['name'] for e in k.crafters(r))} would", "not-researched")
    # electric before burning, then the most work on a tile
    e = max(have, key=lambda e: (e["energy"]["source"] == "electric", e["crafting_speed"] / (e["tile_width"] * e["tile_height"]), e["name"]))
    if e["energy"]["source"] == "burner":
        burns = cat.burns(e["name"])
        fuel = fuel or ("coal" if "coal" in burns else min(burns, default=None))
        if fuel not in burns:
            raise CannotAuthor(f"{e['name']} does not burn {fuel}: it burns {', '.join(burns)}", "wrong-fuel")
    elif fuel:
        raise CannotAuthor(f"{e['name']} burns no fuel: name a machine= that does, or leave fuel= out", "wrong-fuel")
    needs, makes = figures(k, name, e["name"], fuel)
    more = [i for i in makes if makes[i] > needs.get(i, 0)]         # the rate is of the item asked, else of the first it gives
    if not more:
        raise CannotAuthor(f"{name} gives nothing but what it takes, and no more of it: there is no rate to make", "makes-nothing")
    if product is not None and product not in more:
        raise CannotAuthor(f"{name} does not make {product}: it makes {', '.join(more)}", "wrong-product")
    product = product or (what if what in more else name if name in more else more[0])
    net = makes[product] - needs.get(product, 0)
    if e["type"] == "rocket-silo":
        makes = {}                                  # the parts stay in the silo
    asked = rate_of(rate)
    least = max(1, math.ceil(asked / net - 1e-6))
    p = Plan(name, product, e["name"], least, 0, needs, makes, fuel or "", o.belts[0], o.hands, o.poles, o.research, [], k, exact)

    def load(count, duty):
        """The plan with this many machines working this part of the time; False where a flow is more than its belt."""
        p.count, p.duty, p.rate = count, duty, count * net * duty
        for p.belt in o.belts:                      # the slowest belt that carries every flow
            p.lines = belts_of({i: v * duty for i, v in needs.items()}, {i: v * duty for i, v in makes.items()}, count,
                               cat.belt_throughput(p.belt) / 2, cat.is_fluid, pair)
            if p.lines is not None:
                return True
        return False

    def part(count):
        return min(1.0, math.ceil(asked / net / count * 10000 - 1e-6) / 10000)
    fast = load(least, part(least) if exact else 1.0)
    if fast and hands_fit(p):
        return p
    p.fits = False
    if fast and sum(not l.fluid for l in p.lines) > 2 * SIDE:
        raise CannotAuthor(f"{name} has {plural(sum(not l.fluid for l in p.lines), 'belt')} of different things, and {2 * SIDE} are the most that "
                           "pass a machine here: sort what it gives in a design of your own", "too-many-things")
    # more machines, each with less to do, until its hands can bring and take it
    for count in range(least, 6 * least + 24):
        if load(count, part(count)) and hands_fit(p):
            return p
    if not load(least, min(1.0, asked / net / least)):
        lane = cat.belt_throughput(p.belt) / 2
        most, i, how = min([(2 * lane / v, i, "takes more") for i, v in needs.items() if not cat.is_fluid(i)]
                           + [(lane / v, i, "makes more") for i, v in makes.items() if not cat.is_fluid(i)])
        raise CannotAuthor(f"{a_minute(asked)} {product} a minute {how} {i} than a {p.belt} "
                           + (f"brings, {a_minute(2 * lane)}/min" if how == "takes more" else
                              f"takes away, {a_minute(lane)}/min: hands put it on one lane")
                           + f". Ask for at most {at_most(most * net)}/min and place the module more than once, or name a faster belt", "belt-full")
    raise CannotAuthor(f"{name} moves more than the hands round a {e['name']} carry, whatever the number of machines", "hands")


def hands_fit(p):
    """Whether some way to pass the belts leaves the hands of each side room beside the machine."""
    return any(not crowd for *_, crowd, _lost in sides_of(p))


def machine_source(k, recipe, machine, fuel, name="$machine", burn="$fuel"):
    """How a machine is written: (the lines of a module for it, or none where the library has one; what to import; its kind as an
    instance names it). It has a port `feed` and `take` for hands, and one for each fluid, named for it."""
    cat, r = k.cat, k.cat.recipe(recipe)
    size = w, h = cat.size(machine)
    rows = [(i, False) for i in r["ingredients"]] + [(i, True) for i in r["products"]]
    fluids = [(i["name"], out) for i, out in rows if i.get("type") == "fluid"]
    drop = cat.drop_cell(machine, (0, 0), 0)
    gives = [i["name"] for i in r["products"] if i.get("type") != "fluid"]
    if not fluids and size == (3, 3) and not fuel and not drop and len(gives) == 1:
        return [], "Assembler", f"Assembler<entity={name}, recipe={recipe}>"
    if not fluids and size == (2, 2) and fuel and len(gives) == 1:
        return [], "Furnace", f"Furnace<entity={name}, recipe={recipe}, fuel={burn}>"
    b = f"box ({-(w // 2)}, {-(h // 2)}) ({w - w // 2 - 1}, {h - h // 2 - 1})"
    whole = "box ({}, {}) ({}, {})".format(*machine_box(cat, machine, 0))
    taken = {i["name"] for i in r["ingredients"]}
    T = ["# the machine: hands meet it at `feed` and `take`" + ("..., a port for each product" if len(gives) > 1 else "")
         + (", a pipe wherever its fluid's connection is free" if fluids else ""),
         f"module {title(recipe)}Machine<machine{', fuel' if fuel else ''}> {whole} {{",
         f'  m = Literal<file="ents/{"burner_crafter" if fuel else "crafter"}.ent", entity=$machine, recipe={recipe}'
         + (", fuel=$fuel" if fuel else "") + "> @(0, 0)"]
    if drop:
        pole = min((q for q in cat.electric_poles() if q["tile_width"] == 1), key=lambda q: q["max_wire_distance"])["name"]
        T += ["  # it drops all it makes on the tile ahead of it: with a pole there, hands take each thing out",
              f'  stop = Literal<file="ents/single.ent", entity={pole}> @({drop[0]}, {drop[1]})']
    if fuel or any(i.get("type") != "fluid" for i in r["ingredients"]):
        T.append(f"  port feed: in @cells {b}")
    if gives and cat.kind(machine) != "rocket-silo":
        T += [f"  port {take_port(r, q)}: out {q + ' ' if len(gives) > 1 else ''}@cells {b}" for q in gives]
    T += [f"  port {port_name(q, out and q in taken)}: {'out' if out else 'in'} {q} @cells {b}" for q, out in fluids]
    return T + ["}", ""], None, f"{title(recipe)}Machine<machine={name}" + (f", fuel={burn}" if fuel else "") + ">"


def port_name(item, again):
    return ("made_" if again else "") + ident(item)


def take_port(r, item):
    """The machine's port for a solid product: `take`, or one for each where there are several."""
    several = sum(i.get("type") != "fluid" for i in r["products"]) > 1
    return "take_" + ident(item) if several else "take"


def figures(k, recipe, machine, fuel):
    """What one machine takes and makes a second at full speed, as the toolkit's own ask table has it."""
    cat, r = k.cat, k.cat.recipe(recipe)
    T, lib, kind = machine_source(k, recipe, machine, fuel, machine, fuel)
    takes = dict.fromkeys([i["name"] for i in r["ingredients"]] + ([fuel] if fuel else []))
    gives = dict.fromkeys(i["name"] for i in r["products"])
    silo = cat.kind(machine) == "rocket-silo"                   # what it makes stays in it
    body = [f"  m = {kind} @(0, 0)"]
    for a, (q, out) in enumerate([(q, False) for q in takes] + [(q, True) for q in gives if not silo]):
        port = port_name(q, out and q in takes) if cat.is_fluid(q) else take_port(r, q) if out else "feed"
        if out:
            body += [f"  port p{a}: out {q} @(9, {a - 9}, e)", f"  net n{a}: m.{port} -> p{a}"]
        else:
            body += [f"  port p{a}: in {q} @(-9, {a - 9}, w)", f"  net n{a}: p{a} -> m.{port}"]
    text = "\n".join(([f'import {lib} from "machines.fk"'] if lib else []) + T + ["module One box (-9, -9) (9, 9) {", *body, "}", ""])
    with tempfile.TemporaryDirectory(prefix="fk-author-") as tmp:
        with open(os.path.join(tmp, "one.fk"), "w", encoding="utf-8") as f:
            f.write(text)
        nets = {n.net: n for n in asks(elaborate(os.path.join(tmp, "one.fk"), module="One")).nets}
    needs = {q: nets[f"n{a}"].need for a, q in enumerate(takes)}
    if silo:
        return needs, dict(cat.recipe_rates(recipe, cat.entity(machine)["crafting_speed"])[1])
    return needs, {q: nets[f"n{a}"].supply for a, q in enumerate(gives, len(takes))}


def belts_of(needs, makes, count, lane, is_fluid, pair=True):
    """The lines past the machines, or None where a flow is more than its belt: an item that needs both lanes has a belt of its
    own, the others go two to a belt (``pair``). A hand drops on one lane, so a product has a lane."""
    solid = sorted(((v, i) for i, v in needs.items() if not is_fluid(i)), reverse=True)
    if any(v * count > 2 * lane * 1.0001 for v, _ in solid) or any(v * count > lane * 1.0001 for i, v in makes.items() if not is_fluid(i)):
        return None
    heavy = [i for v, i in solid if v * count > lane * 1.0001]
    light = [i for v, i in solid if i not in heavy]
    two = 2 if pair else 1
    groups = [(i,) for i in heavy] + [tuple(light[a:a + two]) for a in range(0, len(light), two)]
    return ([Line(g, flows=tuple(needs[i] for i in g)) for g in groups]
            + [Line((i,), out=True, flows=(v,)) for i, v in makes.items() if not is_fluid(i)]
            + [Line((i,), fluid=True, flows=(v,)) for i, v in needs.items() if is_fluid(i)]
            + [Line((i,), out=True, fluid=True, flows=(v,)) for i, v in makes.items() if is_fluid(i)])


# -- shapes: which side of the machine each line passes on, and how far out ------------------------

@dataclasses.dataclass(frozen=True)
class Shape:
    """A cell: the machine's turn, the rows above and below it from the machine outward (a Line, or None for a row left free),
    the free columns beside it, and the free columns where the rows turn."""
    rot: int
    top: tuple
    low: tuple
    gap: int
    turn: int = 0


def machine_box(cat, machine, rot):
    """The cells a machine takes about its origin when its module is turned, with the tile it drops on where it has one."""
    w, h = cat.size(machine)
    x0, y0 = -(w // 2), -(h // 2)
    c = [(x0, y0), (x0 + w - 1, y0 + h - 1), cat.drop_cell(machine, (0, 0), 0) or (x0, y0)]
    for _ in range(rot):
        c = [(-y, x) for x, y in c]
    return min(a[0] for a in c), min(a[1] for a in c), max(a[0] for a in c), max(a[1] for a in c)


def fluid_sides(p, rot):
    """{(fluid, out): the sides of the turned machine a pipe can meet it on}."""
    out = {}
    for b in p.kinds.cat.fluid_boxes(p.machine, (0, 0), 0, recipe=p.recipe):
        for c in b.conns:
            if c.target is not None:
                for way in ((False, True) if b.production == "input-output" else (b.production == "output",)):
                    out.setdefault((b.fluid, way), set()).add("nesw"[(c.dir // 4 + rot) % 4])
    return out


def rows_of(belts, pipes):
    """A side's rows from the machine outward: a row for the hands, the belts, then each pipe with a row for its branch."""
    if belts:
        out = [None, *belts]
        for q in pipes:
            out += [None, q]
        return tuple(out)
    if len(pipes) == 1:
        return tuple(pipes)
    out = []
    for q in pipes:
        out += [None, q]
    return tuple(out)


SIDE = 3                        # the most belts on one side of a machine


def hands_for(p, line, far):
    """About how many hands a machine needs at a belt ``far`` places out: the second one out takes long-handed ones, and one
    further out a branch to a hand of its own."""
    hand = force_stated()
    fast = [p.kinds.cat.inserter_throughput(h) * (hand.bulk_hand if p.kinds.cat.entity(h).get("bulk") else hand.hand)
            for h in p.hands if p.kinds.hands[h] == (2 if far == 2 else 1)]
    if not fast:
        return 99
    n = math.ceil(line.flow / max(fast) - 0.03)                 # one hand for two items while one is enough
    return n if n < 2 else sum(math.ceil(f / max(fast) - 0.03) for f in line.flows)


def sides_of(p):
    """Every way to pass the lines above and below the machine: (its turn, (belts, pipes) above, (belts, pipes) below, each from
    the machine outward, how many hands find no place, how many pipes pass on a side their fluid has no connection on)."""
    belts = [l for l in p.lines if not l.fluid]
    pipes = [l for l in p.lines if l.fluid]
    w, h = p.kinds.cat.size(p.machine)
    drops = p.kinds.cat.drop_cell(p.machine, (0, 0), 0) is not None
    reach = max((int(p.kinds.cat.pole_supply(q)) for q in p.poles), default=0)
    for rot in (1, 3) if drops else (0, 1, 2, 3) if pipes else (0,) if w == h else (0, 1):
        x0, _y0, x1, _y1 = machine_box(p.kinds.cat, p.machine, rot)
        meets = fluid_sides(p, rot) if pipes else {}
        may = [[s for s in "ns" if s in meets.get((q.items[0], q.out), ())] or ["n", "s"] for q in pipes]
        lost = sum(not {"n", "s"} & meets.get((q.items[0], q.out), set()) for q in pipes)
        room = x1 - x0 + 1 - drops                  # the poles stand between the hands or at the machine's corner
        room = room if room <= 2 * reach else room - 1
        for at in itertools.product("ns", repeat=len(belts)):
            up, down = ([l for l, s in zip(belts, at) if s == t] for t in "ns")
            if max(len(up), len(down)) > SIDE or not pipes and len(up) < len(down):
                continue
            for pt in itertools.product(*may):
                pu, pd = ([l for l, s in zip(pipes, pt) if s == t] for t in "ns")
                for a, b in itertools.product(itertools.permutations(up), itertools.permutations(down)):
                    crowd = sum(max(0, sum(hands_for(p, l, i) for i, l in enumerate(bs, 1)) + len(ps) - room)
                                for bs, ps in ((a, pu), (b, pd)) if bs)
                    for c, d in itertools.product(itertools.permutations(pu), itertools.permutations(pd)):
                        yield rot, (a, c), (b, d), crowd, lost


def shapes(p):
    """Every shape worth trying, the most promising first: small, the busiest belts next to the machine, a pipe on the side its
    fluid enters by, a cell left beside the hands for a pole."""
    out = []
    for rot, up, down, crowd, lost in sides_of(p):
        x0, y0, x1, y1 = machine_box(p.kinds.cat, p.machine, rot)
        w = x1 - x0 + 1
        top, low = rows_of(*up), rows_of(*down)
        cost = 80 * crowd + 60 * lost
        full = False
        for bs, ps in (up, down):
            cost += sum(l.flow for l in bs[1:2]) + 3 * len(bs[1:2]) + 40 * len(bs[2:]) + (12 * len(ps) if bs else 0) + 6 * max(0, len(ps) - 1)
            full |= bool(bs) and sum(hands_for(p, l, i) for i, l in enumerate(bs, 1)) + len(ps) >= w
        for gap in (0, 1, 2, 3):
            if gap < 2 and max(len(up[0]), len(down[0])) > 2 or (full or lost) and not gap:
                continue
            out.append((cost + 20 * (lost and gap < 2) + (w + gap) * (y1 - y0 + 1 + len(top) + len(low)), len(out), Shape(rot, top, low, gap)))
    return [s for _, _, s in sorted(out, key=lambda s: s[:2])]


# -- the source ------------------------------------------------------------------------------------

_WORDS = {"box", "net", "port", "import", "module", "kind", "power", "set", "seed", "data", "interface", "plug", "socket", "track",
          "shape", "unroute", "hold", "in", "out", "wire", "param", "feed", "take", "row", "m", "fuel", "all"}


def ident(item):
    s = re.sub(r"\W", "_", item)
    return s + "_" if s in _WORDS else "n" + s if s[0].isdigit() else s


def title(recipe):
    s = "".join(w[:1].upper() + w[1:] for w in re.split(r"\W+", recipe))
    return "Make" + s if s[:1].isdigit() else s


@dataclasses.dataclass(frozen=True)
class End:
    """A port of the written module: where it stands for the counts it was written with."""
    item: str
    out: bool
    cell: tuple
    side: str
    rate: float
    fluid: bool


def along(k, more):
    """``k`` cells for each machine of a row, and some more, as an expression of ``$n``."""
    return (f"{k} * $n" if k != 1 else "$n") + (f" {'+' if more > 0 else '-'} {abs(more)}" if more else "")


def write(p, s, rows, per, last):
    """The source of a module in one shape -> (text, name, size, {port: End})."""
    cat = p.kinds.cat
    name = title(p.recipe)
    mx0, my0, mx1, my1 = machine_box(cat, p.machine, s.rot)
    cx0, cx1 = mx0 - (s.gap + 1) // 2, mx1 + s.gap // 2          # the first free column to the west: the last cell has the edge's
    cy0, cy1 = my0 - len(s.top), my1 + len(s.low)
    W, H = cx1 - cx0 + 1, cy1 - cy0 + 1
    at = {}                                                     # line -> its row in the cell
    for i, l in enumerate(s.top):
        if l:
            at[l] = my0 - 1 - i
    for i, l in enumerate(s.low):
        if l:
            at[l] = my1 + 1 + i
    lines = sorted(at, key=at.get)
    needs = {i for l in lines if not l.out for i in l.items}

    def nm(l, i):
        return port_name(i, l.out and i in needs)

    turn = f", rot {s.rot}" if s.rot else ""
    T, lib, m = machine_source(p.kinds, p.recipe, p.machine, p.fuel)
    par = [f"machine = {p.machine}"] + ([f"fuel = {p.fuel}"] if p.fuel else []) + ([f"duty = {p.duty:g}"] if p.duty < 1 or p.exact else [])
    duty = " duty=$duty" if p.duty < 1 or p.exact else ""

    def item(i):
        return "$fuel" if i == p.fuel and i not in {x["name"] for x in cat.recipe(p.recipe)["ingredients"]} else i

    # the cell: one machine and the lines past it
    T += ["# one machine and what passes it, west to east; cells stand side by side and their belts join",
          f"module {name}Cell<{', '.join(par)}> box ({cx0}, {cy0}) ({cx1}, {cy1}) {{",
          f"  m = {m} @(0, 0{turn})"]
    for l in lines:
        for end, x, side in (("in", cx0, "w"), ("out", cx1, "e")):
            T.append(f"  port {', '.join(nm(l, i) + '_' + end for i in l.items)}: {end} {' | '.join(item(i) for i in l.items)} @({x}, {at[l]}, {side})")
    for l in lines:
        for i in l.items:
            q = nm(l, i)
            take = f"m.{q}" if l.fluid else f"m.{take_port(cat.recipe(p.recipe), i)}" if l.out else "m.feed"
            T.append(f"  net {q}: {q}_in, {take}{duty} -> {q}_out" if l.out else f"  net {q}: {q}_in -> {q}_out, {take}{duty}")
    T += ["}", ""]

    # the module: rows of cells, each turned about and fed by the end of the one above it
    any_pipe_out = any(l.fluid and l.out for l in lines)
    west = s.turn if rows > 2 else 1 if rows == 2 or any_pipe_out else 0
    east = s.turn if rows > 1 else 1
    x_end = along(W, west + east - 1)
    var = [f"n = {per}"] + ([f"last = {last}"] if last != per else [])
    ways = ["machine=$machine"] + (["fuel=$fuel"] if p.fuel else []) + (["duty=$duty"] if p.duty < 1 or p.exact else [])
    T += ["# `n` machines a row" + (f", {rows} rows: each row is fed by the end of the one above it, turned about" if rows > 1 else "")
          + ("; `last` in the last row" if last != per else ""),
          f"module {name}<{', '.join(var + par)}> box (0, 0) ({x_end}, {rows * H - 1}) {{"]
    ends = {}
    full = west + per * W + east
    flip = rows % 2 == 0                                        # the last row runs west
    body, nets = [], []
    r_names = ["row"] if rows == 1 else [f"row{i + 1}" for i in range(rows)]
    for i, rn in enumerate(r_names):
        cnt = "last" if i == rows - 1 and last != per else "n"
        if i % 2 == 0:
            pos = f"@({west - cx0}, {i * H - cy0})"
        else:
            pos = f"@({along(W, west - 1 + cx0)}, {i * H + cy1}, rot 2)"
        body.append(f"  {rn} = Stack<cell={name}Cell, n=${cnt}, {', '.join(ways)}> {pos}")
    total = per * (rows - 1) + last

    def row_y(l, i):
        return i * H + (at[l] - cy0 if i % 2 == 0 else cy1 - at[l])
    ports = []
    for l in lines:
        names = [nm(l, i) for i in l.items]
        i, side = (0, "w") if not l.out else (rows - 1, "w" if flip else "e")
        y = row_y(l, i)
        words = " | ".join(item(q) for q in l.items)
        ports.append(f"  port {', '.join(names)}: {'out' if l.out else 'in'} {words} @({'0' if side == 'w' else x_end}, {y}, {side})")
        for q, nn in zip(l.items, names):
            ends[nn] = End(q, l.out, (0 if side == "w" else full - 1, y), side, (p.makes if l.out else p.needs)[q] * total * p.duty, l.fluid)
        for nn in names:
            if not l.out:
                nets.append(f"  net {nn}: {nn} -> {r_names[0]}[0].{nn}_in")
            for a, b in zip(r_names, r_names[1:]):
                nets.append(f"  net {nn}_{a}: {a}[-1].{nn}_out -> {b}[0].{nn}_in")
            if l.out:
                nets.append(f"  net {nn}: {r_names[-1]}[-1].{nn}_out -> {nn}")
    T += ports + body + nets + ["}", ""]
    head = header(p, name, total, ends)
    imp = [f'import {lib} from "machines.fk"', ""] if lib else []
    return "\n".join(head + imp + T[:-1]) + "\n", name, (full, rows * H), ends


def header(p, name, total, ends):
    def say(out):
        return ", ".join(f"{e.item} {a_minute(e.rate)}" for e in ends.values() if e.out == out)
    out = [f"# {p.recipe}: {total} {p.machine}" + (f", asked for {p.duty * 100:.3g}% of full speed" + ("" if p.fits else ": hands cannot serve one at more") if p.duty < 1 else ""),
           f"# makes a minute: {say(True) or 'nothing that leaves it'}", f"# takes a minute: {say(False) or 'nothing'}",
           f'# compiled complete by itself, elaborate(FILE, module="{name}"), with force(research={research_text(p.research)}) and',
           f"# {effort_text(p)}", ""]
    return [l for h in out for l in ([h] if len(h) <= 150 else wrap(h))]


def research_text(r):
    return f'"{r}"' if isinstance(r, str) else "[" + ", ".join(f'"{t}"' for t in r) + "]"


def effort_text(p):
    return f'Effort(lanes=True, ground=True, tier="{p.belt}", inserters={p.hands!r})'.replace("'", '"')


def make_script(p, name, size, source, layout):
    """A make script for the module by itself."""
    return f'''from fk.api import *

force(research={research_text(p.research)})
d = elaborate("{source}", module="{name}")
t = asks(d)
effort = {effort_text(p)}
r = route(d, standing_layout(d), t, options=Options(effort=Scoped(effort)))
j = judge(d, r.layout, t, routed=r)
print(j.verdict)
for f in j.findings:
    if not f.warning:
        print(f.code, f.where, f.msg)
outside = frozenset((x, y) for x in range(-8, {size[0] + 8}) for y in range(-8, {size[1] + 8}) if not (0 <= x < {size[0]} and 0 <= y < {size[1]}))
poles = place_poles(r.layout, keep_off=outside, pole=[{", ".join(f'"{q}"' for q in p.poles)}], standing=[k for k, e in r.layout.entities.items() if "electric-pole" in e.name])
write_layout(merge(r.layout, poles.layout), "{layout}")
'''


def wrap(line, width=140):
    out, cur = [], ""
    for w in line.split(" "):
        if cur and len(cur) + len(w) + 1 > width:
            out.append(cur)
            cur = "#   " + w
        else:
            cur = cur + " " + w if cur else w
    return out + [cur]


# -- compiling -------------------------------------------------------------------------------------

@dataclasses.dataclass
class Tried:
    ok: bool
    problems: list              # (code, sentence)
    design: object = None
    layout: object = None
    judged: object = None


def compile_source(text, name, p, size, *, seconds=60):
    """The text compiled with the plan's belts and hands, and powered: is it complete, and what is wrong where it is not."""
    t0 = time.time()
    with tempfile.TemporaryDirectory(prefix="fk-author-") as tmp:
        f = os.path.join(tmp, "module.fk")
        with open(f, "w", encoding="utf-8") as fh:
            fh.write(text)
        w, h = size
        off = frozenset((x, y) for x in range(-8, w + 8) for y in range(-8, h + 8) if not (0 <= x < w and 0 <= y < h))
        o = Options(effort=Scoped(Effort(lanes=True, ground=True, inserters=p.hands, tier=p.belt)), keep_off=off)
        # its ports are the ends of its nets, so each asks what the machines take; a cell is laid once, for all its copies
        got = route_hierarchy(f, module=name, options=o, stop=lambda: time.time() - t0 > seconds)
        d, r = got.design, got.routed
        j = judge(d, r.layout, got.table, routed=r)
        bad = [(x.code, f"{x.where} {x.msg}") for x in (*d.findings, *j.findings) if not x.warning]
        if not j.verdict.complete and not bad:
            bad = [("incomplete", str(j.verdict))]
        layout = r.layout
        if not bad and p.poles:                             # the design's own pole, at a recycler, is joined to the others
            standing = [k for k, e in layout.entities.items() if "electric-pole" in e.name]
            c = place_poles(layout, pole=list(p.poles), standing=standing, keep_off=off)
            bad = [("power", x.msg) for x in c.findings if x.code != "no-source" and not x.warning]
            layout = merge(layout, c.layout)
        return Tried(not bad, bad, d, layout, j)


@dataclasses.dataclass
class Authored:
    """A written module. ``text`` is the source, ``name`` its module's name, ``ports`` {name: End}, ``size`` its box in tiles,
    ``rate`` what it makes a second, ``layout`` the compile's layout with its poles, ``tried`` how many shapes it took."""
    text: str
    name: str
    recipe: str
    product: str
    machine: str
    count: int
    rate: float
    ports: dict
    size: tuple
    layout: object
    tried: int
    plan: Plan
    shape: Shape
    rows: int = 1

    def write(self, path):
        """The source into a file -> its path."""
        with open(path, "w", encoding="utf-8") as f:
            f.write(self.text)
        return path

    def make_script(self, source, layout):
        """The text of a make script that compiles the file ``source`` into ``layout``."""
        return make_script(self.plan, self.name, self.size, source, layout)


def row_counts(count, w, width, rows):
    """(rows, machines a row, machines in the last)."""
    if rows is None:
        rows = max(1, math.ceil(count * w / width))
    per = math.ceil(count / rows)
    rows = math.ceil(count / per)
    return rows, per, count - per * (rows - 1)


def author(recipe, rate="15/min", *, machine=None, belt=None, inserter=None, fuel=None, research=None, rows=None, width=36,
           pair=True, product=None, exact=False, tries=40, seconds=60, show=None, kinds=None):
    """A module that makes ``recipe`` at ``rate`` -> Authored; CannotAuthor says why there is none."""
    p = make_plan(recipe, rate, machine=machine, belt=belt, inserter=inserter, fuel=fuel, research=research, pair=pair,
                  product=product, exact=exact, kinds=kinds)
    t0 = time.time()
    tried, why = 0, []
    for s in shapes(p)[:tries]:
        if time.time() - t0 > seconds:
            break
        w = machine_box(p.kinds.cat, p.machine, s.rot)
        w = w[2] - w[0] + 1 + s.gap
        full = row_counts(p.count, w, width, rows)
        turn = sum(2 if l.fluid else 1 for l in p.lines) + (1 if any(l.fluid for l in p.lines) else 0)
        small = (1, min(2, p.count), min(2, p.count))
        for stage in dict.fromkeys((small, full)):
            text, name, size, ends = write(p, dataclasses.replace(s, turn=turn), *stage)
            tried += 1
            got = compile_source(text, name, p, size, seconds=max(5.0, seconds - (time.time() - t0)))
            if show:
                show(f"{size[0]}x{size[1]} {'complete' if got.ok else got.problems[:2]}")
            if not got.ok:
                why.append(got.problems)
                break
        else:
            return Authored(text, name, p.recipe, p.product, p.machine, p.count, p.rate, ends, size, got.layout, tried, p, s, full[0])
    last = why[-1][0] if why else ("no-shape", "no shape to try")
    raise CannotAuthor(f"{p.recipe} x{p.count}: none of {plural(tried, 'shape')} compiled complete; the last: {last[0]} {last[1][:200]}", last[0])


def main(argv=None):
    a = argparse.ArgumentParser(prog="python3.12 -m scripts.author", description=__doc__)
    a.add_argument("recipe")
    a.add_argument("rate", nargs="?", default="15/min")
    a.add_argument("-o", "--out", help="the .fk to write (default: printed)")
    a.add_argument("--machine")
    a.add_argument("--belt")
    a.add_argument("--inserter", action="append")
    a.add_argument("--fuel")
    a.add_argument("--research", help='"all", "none" or technologies, a comma between (default: what the recipe itself needs)')
    a.add_argument("--rows", type=int)
    a.add_argument("--make", metavar="FILE", help="with -o: also write a make script for it")
    a.add_argument("--layout", metavar="FILE", help="also write the compiled layout (.fkp)")
    a.add_argument("-v", action="store_true", help="say each shape tried")
    o = a.parse_args(argv)
    try:
        m = author(o.recipe, o.rate, machine=o.machine, belt=o.belt, inserter=o.inserter, fuel=o.fuel, research=o.research, rows=o.rows,
                   show=print if o.v else None)
    except Misuse as e:
        print(e)
        return 1
    if o.out:
        m.write(o.out)
    else:
        print(m.text)
    if o.make:
        if not o.out:
            print("--make writes a script for a file: name it with -o")
            return 1
        with open(o.make, "w", encoding="utf-8") as f:
            f.write(m.make_script(os.path.basename(o.out), os.path.basename(o.out).removesuffix(".fk") + ".fkp"))
    if o.layout:
        write_layout(m.layout, o.layout)
    print(f"{m.name}: {m.count} {m.machine} in {m.size[0]}x{m.size[1]}, {a_minute(m.rate)} {m.product} a minute, complete ({plural(m.tried, 'shape')} tried)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

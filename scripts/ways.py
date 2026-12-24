"""Which way to make a thing: the machines, qualities, modules and beacons worth having for one
recipe, and the cheapest of them at given prices. Uses only ``fk.api`` (B18).

    from scripts.ways import have, ways, cheapest
    h = have(science="chemical")                    # everything the first three packs open
    w = ways("processing-unit", h)                  # a Ways: rows, lines
    cheapest(w, hours=10)                           # the one way that costs least an item

**What a player has** (``have``): the technologies they researched, by name (each with all it needs
first) or by science pack (``science="chemical"``: all that can be researched with that pack and
those before it). From them come the machines, modules, beacons and qualities they can build, the
size of an inserter's hand and the fastest belt. Or name the things themselves.

**A way** is one machine at one quality, one fill of its slots and one layout of beacons. A row
says what one machine makes a second, its productivity, the power it and its share of the beacons
draw, what the lot costs to build in raw units (``Prices``) and the tiles it takes. The game's
own rules for modules and beacons are the toolkit's (``fk.api.machine_work``, SPEC A2).

**Worth having** means the cheapest at some price of time, energy and ground: no other way beats it
there. The rows are few on purpose: at any price tried (written off over 1 to 1,000 hours, energy from
a tenth of coal's price to four times it, ground free to 300 raw units a tile) one of them is the
cheapest of all, or costs at most ``near`` (2%) more.

**Beacons** stand in one of five layouts, their sizes worked out from the machine's and the beacon's:
none; one beacon with machines all round it; a row of machines with beacons along one side, or both;
a lone machine ringed by its own. Counts were checked in the game for machines of 3, 4, 5 and 9 tiles.

**A thing of a better quality** costs what a loop of crafting and recycling takes to get one, with
the best quality modules the player has (``scripts.quality``); with no recycler, the lesser ones made
on the way count as lost. ``prices=`` gives any price outright.

Not counted: belts and inserters themselves, shipping between planets, spoilage, where a recipe
can run. A biochamber's nutrients are priced as energy. In a large mod set the prices are rough:
recipes there loop and give many things at once.
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import math
import os
import sys

if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fk.api import (Catalog, Misuse, beacon_share, beacon_strength, game_facts, machine_work,
                    module_effects, qualities, quality_roll, technologies)

from scripts._common import researched
from scripts.quality import recycling_loop

NEVER = float("inf")
RING = "a ring of its own"
#: the sides of a machine its inserters stand on, and the tiles an inserter and a belt take there
SIDES, STRIP = 2, 2
#: rounding within which two ways are one (the grid of the first, coarse, sieve)
FINE = 0.01


class _Data:
    """The facts, read once a run."""

    def __init__(self):
        self.cat, self.facts, self.techs = Catalog.load(), game_facts(), technologies()
        self.q = qualities()
        self.placer = {}                        # machine -> the item that places it
        for name, row in self.facts["entities"].items():
            by = self.cat.entity(name).get("placed_by") if self.cat.has_entity(name) else None
            self.placer[name] = (by or [name])[0]
        self.opened = {}                        # recipe -> the technologies that open it
        for t in self.techs.values():
            for r in t.unlocks:
                self.opened.setdefault(r, []).append(t.name)
        self.made_by = {}                       # item -> recipes that make it
        self.gives = {}                         # recipe -> {product: how many a craft, on average}
        self.known = set()                      # every item and fluid of a recipe or a drill
        self.back = set()                       # recipes that only undo another: recycling, barrels
        for r in self.cat.recipes():
            name = r["name"]
            if str(r.get("category", "")).startswith("recycling") or name.endswith("-barrel"):
                self.back.add(name)
            self.gives[name] = self.cat.recipe_rates(name, float(r["energy"]))[1]
            self.known |= {x["name"] for k in ("ingredients", "products") for x in r.get(k) or ()}
            if name not in self.back:
                for p in r.get("products") or ():
                    self.made_by.setdefault(p["name"], []).append(name)
        self.dug = {x for r in self.facts["resources"].values() for x in r["results"]}
        self.known |= self.dug


_DATA = {}


def data() -> _Data:
    key = os.environ.get("FK_PACK") or ""
    if key not in _DATA:
        _DATA[key] = _Data()
    return _DATA[key]


# -- what the player has ------------------------------------------------------------------------------

@dataclasses.dataclass(frozen=True)
class Have:
    """What a player can build. Keys carry their quality (``speed-module@rare``)."""
    technologies: frozenset
    recipes: frozenset                  # the recipes that are open
    qualities: tuple                    # lowest first
    machines: tuple                     # crafting machines, by name
    modules: tuple                      # keys
    beacons: tuple                      # keys
    research: dict                      # {recipe: productivity research has added}
    hand: float                         # items a second one of their best inserters moves
    belt: float                         # items a second their fastest belt carries
    said: str                           # in words

    def lines(self, recipe=None) -> tuple:
        """In words; the machines that craft ``recipe`` alone, where one is named."""
        def names(xs):
            return ", ".join(xs) or "none"
        useful = [m for m in {k.split("@")[0]: 0 for k in self.modules}
                  if any(v > 0 and k in ("speed", "productivity") or v < 0 and k == "consumption"
                         for k, v in module_effects(m).items())]
        ms = [m for m in self.machines if recipe is None or _can(m, recipe)]
        return (f"you have: {self.said}",
                f"  machines{' for it' if recipe else ''}: {names(ms)}",
                f"  modules: {names(sorted(useful, key=_tier))}; "
                f"beacons: {names(sorted({b.split('@')[0] for b in self.beacons}))}; "
                f"quality: up to {self.qualities[-1]}")


def _tier(module):
    row = data().facts["modules"].get(module) or {}
    return row.get("category") or "", row.get("tier") or 0, module


def _open(techs) -> frozenset:
    """The recipes open with these technologies."""
    d = data()
    return frozenset(r["name"] for r in d.cat.recipes()
                     if r.get("enabled", True) and r["name"] not in d.opened
                     or any(t in techs for t in d.opened.get(r["name"], ())))


def _buildable(name, recipes) -> bool:
    item = data().placer.get(name, name)
    return any(r in recipes for r in data().made_by.get(item, ()))


def have(*, technologies=None, science=None, quality=None, machines=None, modules=None,
         beacons=None) -> Have:
    """What a player has. ``technologies``: names, each with all it needs first, a name with
    ``=LEVEL`` for one of many levels (``processing-unit-productivity=4``); ``science``: a pack or
    several (``"chemical"``, ``("chemical", "space")``), for all that they and those before them
    can research; ``"all"`` for everything. Neither: everything.

    ``quality``: the best quality to use, where it is below the best unlocked (``"normal"``: none).
    ``machines``, ``modules``, ``beacons``: names to use in place of what the technologies open; an
    empty tuple for none. A module or beacon with no quality stands for every one of them allowed."""
    d = data()
    if technologies is None and science is None:
        science = "all"
    got, levels, said = researched(d.techs, technologies or (), science)
    recipes = _open(got)
    tiers = ["normal"] + [q for q in d.q if any(q in d.techs[t].qualities for t in got)]
    tiers = [q for q in d.q if q in tiers]
    if quality is not None:
        if quality not in d.q:
            raise Misuse(f"no quality {quality}: one of {', '.join(d.q)}")
        tiers = [q for q in tiers if d.q[q]["level"] <= d.q[quality]["level"]] or ["normal"]
        if tiers[-1] != quality:
            raise Misuse(f"{quality} quality is not unlocked with {said}")
    ents = d.facts["entities"]
    crafters = [n for n, r in ents.items() if r.get("crafting_categories")]

    def chosen(given, known, what):
        """Names a player gave, checked and spread over the qualities, or all that are open."""
        if given is None:
            return tuple(f"{n}@{q}" if q != "normal" else n
                         for n in known if _buildable(n, recipes) for q in tiers)
        out = []
        for k in ([given] if isinstance(given, str) else given):
            n, _, q = k.partition("@")
            if n not in known:
                raise Misuse(f"no {what} {n}" + _near(n, known))
            out += [k] if q else [f"{n}@{x}" if x != "normal" else n for x in tiers]
        return tuple(out)

    names = tuple(n for n in crafters if _buildable(n, recipes)) if machines is None \
        else tuple(dict.fromkeys(k.split("@")[0] for k in chosen(machines, crafters, "machine")))
    research = {}
    for t in got:
        for r, more in d.techs[t].recipe_productivity.items():
            research[r] = research.get(r, 0.0) + more * levels.get(t, 1)
    hand = belt = 0.0
    bonus = {k: sum(d.techs[t].effects.get(k, 0) for t in got) for k in
             ("inserter-stack-size-bonus", "bulk-inserter-capacity-bonus", "belt-stack-size-bonus")}
    for r in d.facts["entities"]:
        row = d.cat.entity(r) if d.cat.has_entity(r) else {}
        if row.get("type") == "inserter" and row.get("rotation_speed") and _buildable(r, recipes):
            grip = 1 + bonus["bulk-inserter-capacity-bonus" if row.get("bulk")
                             else "inserter-stack-size-bonus"] + (row.get("stack_size_bonus") or 0)
            hand = max(hand, d.cat.inserter_throughput(r) * grip)
        elif row.get("type") == "transport-belt" and _buildable(r, recipes):
            belt = max(belt, d.cat.belt_throughput(r) * (1 + bonus["belt-stack-size-bonus"]))
    return Have(got, recipes, tuple(tiers), names, chosen(modules, list(d.facts["modules"]), "module"),
                chosen(beacons, [n for n, r in ents.items() if r["type"] == "beacon"], "beacon"),
                research, hand, belt, said)


def _near(name, known) -> str:
    import difflib
    got = difflib.get_close_matches(name, list(known), 3)
    return f": did you mean {', '.join(got)}?" if got else ""


# -- prices --------------------------------------------------------------------------------------------

class Prices:
    """What a thing costs in raw units, as ``scripts.bill`` counts them: what a drill digs is 1 (and
    what nothing makes), a raw fluid 0, everything else what goes into it, by the recipe named after
    it, else by the cheapest that is open; several products share a recipe's cost by the piece, and
    where recipes only loop the thing most of them need counts as raw. At a better quality, that times what the loop of crafting and recycling takes to get one. ``given``
    prices stand, and count in all that is made of them."""

    def __init__(self, h: Have, given=None):
        self.h, self.given, self._known = h, {k: float(v) for k, v in (given or {}).items()}, {}
        for k in self.given:
            if k.partition("@")[0] not in data().known:
                raise Misuse(f"a price for {k}: no such thing" + _near(k, data().known))
        self.taken = []                         # what only loops make, counted as raw
        self.plain, self._rest = self._solve(h.recipes), None

    def __call__(self, key) -> float:
        if key in self.given:
            return self.given[key]
        if key not in self._known:
            name, _, q = key.partition("@")
            if name not in self.plain and self._rest is None:
                self._rest = self._solve(None)  # what only recipes not open yet make
            v = self.plain.get(name, (self._rest or {}).get(name, NEVER))
            self._known[key] = v * self.effort(name, q) if q and q != "normal" else v
        return self._known[key]

    def _solve(self, only) -> dict:
        d, out = data(), {k: v for k, v in self.given.items() if "@" not in k}
        for name in d.known - set(out):         # what the ground gives, or nothing makes
            if name in d.dug or not d.made_by.get(name):
                out[name] = 0.0 if d.cat.is_fluid(name) else 1.0
        fixed, rows = set(out), []
        for r in d.cat.recipes():
            if (only is None or r["name"] in only) and r["name"] not in d.back:
                goods = [(p["name"], d.gives[r["name"]][p["name"]]) for p in r.get("products") or ()]
                whole = sum(n for _, n in goods)
                if whole > 0:
                    rows.append((r["name"], [(i["name"], i["amount"]) for i in
                                             r.get("ingredients") or ()], goods, whole))
        while True:
            for _ in range(100):
                new = {}
                for name, inputs, goods, whole in rows:
                    if all(i in out for i, _ in inputs):
                        each = sum(n * out[i] for i, n in inputs) / whole
                        for x, n in goods:
                            if n > 0 and x not in fixed:
                                new.setdefault(x, []).append((name != x, each))
                step = {x: min(v)[1] for x, v in new.items()}
                if all(abs(out.get(x, NEVER) - v) <= 1e-9 * max(1.0, v) for x, v in step.items()):
                    break
                out.update(step)
            # what is left has only recipes that loop: at the bottom of the loops (the thing with
            # the fewest others behind it) the one that most recipes wait for counts as raw
            behind, wait = {}, {}
            for _name, inputs, goods, _whole in rows:
                left = [i for i, _ in inputs if i not in out]
                for x, _ in goods:
                    if x not in out:
                        behind.setdefault(x, set()).update(left)
                        for i in left:
                            wait[i] = wait.get(i, 0) + 1
            if not wait:
                return out

            def depth(x):
                seen, todo = set(), [x]
                while todo:
                    y = todo.pop()
                    if y not in seen:
                        seen.add(y)
                        todo += behind.get(y, ())
                return len(seen)
            first = min(sorted(wait), key=lambda x: (depth(x), -wait[x]))
            out[first] = 0.0 if d.cat.is_fluid(first) else 1.0
            fixed.add(first)
            self.taken.append(first)

    def effort(self, name, q) -> float:
        """How many times a normal one's cost one of quality ``q`` costs. For ever dear where no
        quality module is unlocked."""
        recipe = name if data().cat.has_recipe(name) else None
        rolls = [m for m in self.h.modules if module_effects(m).get("quality", 0) > 0]
        if recipe is None or not rolls:
            return NEVER
        best = max(rolls, key=lambda m: module_effects(m)["quality"])

        def full(m, r):
            slots = data().facts["entities"][m].get("module_slots") or 0
            return machine_work(m, r, modules=[best] * slots)
        crafts = [full(m, recipe) for m in self.h.machines if _can(m, recipe)]
        back = f"{name}-recycling"
        returns = [full(m, back) for m in self.h.machines
                   if data().cat.has_recipe(back) and _can(m, back)]
        craft = max(crafts, key=lambda w: w.quality * (1 + w.productivity), default=None)
        if craft is None or craft.quality <= 0:
            return NEVER
        if not returns:                         # the lesser ones are lost
            lv = [x for x in data().q if data().q[x]["level"] >= data().q[q]["level"]]
            roll = quality_roll("normal", craft.quality, self.h.qualities[-1])
            return 1 / max(1e-12, sum(roll.get(x, 0.0) for x in lv))
        loop = recycling_loop(recipe, q, quality=craft.quality, productivity=craft.productivity,
                              final_productivity=craft.productivity, top=self.h.qualities[-1],
                              recycler_quality=max(w.quality for w in returns), catalog=data().cat)
        made = sum(p.get("amount", 1) for p in data().cat.recipe(recipe)["products"]
                   if p["name"] == name)
        return loop.per_target * made


def _can(machine, recipe) -> bool:
    cats = data().facts["entities"][machine].get("crafting_categories") or ()
    want = (data().facts["recipes"].get(recipe) or {}).get("categories") \
        or [data().cat.recipe(recipe).get("category")]
    if not set(cats) & set(want):
        return False
    rec = data().cat.recipe(recipe)
    wet = any(x.get("type") == "fluid" for x in (*(rec.get("ingredients") or ()),
                                                 *(rec.get("products") or ())))
    return not wet or data().cat.has_fluid_boxes(machine)


# -- the sieve -------------------------------------------------------------------------------------------

def sieve(rows, near) -> list:
    """What of ``rows`` (``(numbers above 0 that are better small, anything)``) no kept row beats: a
    row is left out where a kept one is at most ``near`` worse on every number. The best on the
    whole are taken first."""
    grid, best = math.log1p(max(near / 3, 1e-9)), {}
    for numbers, thing in rows:                 # first one row for each small cell of the space
        logs = [math.log(v) if v > 0 else -60.0 for v in numbers]
        cell, total = tuple(int(v // grid) for v in logs), sum(logs)
        if cell not in best or total < best[cell][0]:
            best[cell] = (total, logs, thing)
    slack, kept = math.log1p(near), []
    for _total, logs, thing in sorted(best.values(), key=lambda x: x[0]):
        lim = [v + slack for v in logs]
        for k, _ in kept:
            if all(x <= y for x, y in zip(k, lim)):
                break
        else:
            kept.append((logs, thing))
    return [thing for _, thing in kept]


def _worth(mods, price) -> dict:
    """{sort: [(speed, productivity, consumption, cost, key), ...]}: the modules that raise speed or
    productivity or save energy, less those that another beats, or a mix of two others (the second
    in part of the slots) for the same money."""
    sorts, out = {}, {}
    for m in mods:
        e, cost = module_effects(m), price(m)
        if cost < NEVER and (e.get("speed", 0) > 0 or e.get("productivity", 0) > 0
                             or e.get("consumption", 0) < 0):
            sorts.setdefault(data().facts["modules"][m.split("@")[0]]["category"], []).append(
                (e.get("speed", 0.0), e.get("productivity", 0.0), e.get("consumption", 0.0), cost, m))

    def beats(b, c, a):
        """Whether ``b`` and ``c`` mixed to cost what ``a`` does are nowhere worse than it."""
        lo, hi = sorted((b[3], c[3]))
        if not lo <= a[3]:
            return False
        z = 1.0 if hi <= a[3] else (a[3] - lo) / (hi - lo)      # the share of the dear one
        cheap, dear = sorted((b, c), key=lambda x: x[3])
        mix = [cheap[i] + z * (dear[i] - cheap[i]) for i in range(3)]
        return (mix[0] >= a[0] - 1e-9 and mix[1] >= a[1] - 1e-9 and mix[2] <= a[2] + 1e-9)
    for sort, ms in sorts.items():
        ms = sorted(ms, key=lambda x: x[3])
        out[sort] = [a for a in ms if not any(beats(b, c, a) for i, b in enumerate(ms)
                                              for c in ms[i:] if a is not b and a is not c)]
    return out


def _fills(slots, mods, price) -> list:
    """The fills of ``slots`` slots worth trying: ``(speed, productivity, consumption, cost,
    ((module, count), ...))``, one or two modules, not of one sort."""
    sorts = list(_worth(mods, price).values())
    out = [(0.0, 0.0, 0.0, 0.0, ())]
    for i, ms in enumerate(sorts):
        for a in ms:
            for k in range(1, slots + 1):
                one = tuple(k * v for v in a[:4]) + (((a[4], k),),)
                out.append(one)
                for others in sorts[i + 1:]:
                    out += [tuple(x + n * y for x, y in zip(one[:4], b[:4])) + (one[4] + ((b[4], n),),)
                            for b in others for n in range(1, slots - k + 1)]
    return sieve([((math.exp(-f[0]), math.exp(-f[1]), math.exp(f[2]), f[3] + 1.0), f) for f in out],
                 FINE)


def layouts(w, h, beacon) -> list:
    """The ways to stand beacons with machines of ``w`` by ``h``: ``(name, beacons that reach a
    machine, beacons it pays for)``. ``b`` the beacon's side, ``r`` how far past it the effect goes."""
    d = data()
    b = d.cat.size(beacon)[0]
    r = int(d.facts["entities"][beacon].get("supply_area_distance") or 3)
    gap = r - 1                                 # the widest gap across which it still reaches
    ring = lambda one, other: 2 * sum((other + 2 * gap + side) // side for side in one)
    side = (w + 2 * r + b - 1) / b              # beacons in reach along one side of a row
    if w % b == 0:                              # machine and beacon keep step
        side = math.ceil(side)
    star = 2 * ((b + 2 * gap + w) // w + (b + 2 * gap + h) // h)
    alone = 2 * ((w + 2 * gap + b) // b + (h + 2 * gap + b) // b)
    return [("none", 0, 0.0), (f"1 for {star} machines", 1, 1 / star),
            ("a row on one side", side, w / (2 * b)), ("rows on both sides", 2 * side, w / b),
            (RING, alone, float(alone))]


def together(reach, beacon) -> float:
    """What ``reach`` beacons on one machine come to: each its strength, shared among them. Where
    the count is not whole (a row in which some machines have one more), the mean of the two."""
    lo = int(reach)
    whole = lambda n: n * beacon_share(n, beacon) * beacon_strength(beacon)
    return whole(lo) + ((reach - lo) * (whole(lo + 1) - whole(lo)) if reach > lo else 0.0)


# -- the ways ------------------------------------------------------------------------------------------------

@dataclasses.dataclass(frozen=True)
class Way:
    """One machine running a recipe one way. ``makes``: the recipe's main product a second, its
    productivity in; ``power_w``: with its share of the beacons; ``cost``: raw units, the machine,
    its modules and its share of the beacons; ``tiles``: with inserters, belts and that share."""
    recipe: str
    item: str
    machine: str                        # a key
    modules: tuple                      # ((module key, count), ...)
    layout: str                         # how the beacons stand
    beacons: float                      # how many reach the machine
    share: float                        # how many it pays for
    beacon: str                         # a key, "" for none
    beacon_modules: tuple               # ((module key, count), ...) in each
    crafts: float                       # a second
    makes: float
    productivity: float
    power_w: float
    cost: float
    tiles: float
    held: bool                          # its inserters or belts are what holds it back

    @property
    def stock(self) -> dict:
        """What stands for one such machine: {key: how many}, the beacons' share as a fraction."""
        out = {self.machine: 1.0}
        for m, k in self.modules:
            out[m] = out.get(m, 0.0) + k
        if self.beacon:
            out[self.beacon] = self.share
            for m, k in self.beacon_modules:
                out[m] = out.get(m, 0.0) + k * self.share
        return out

    def words(self) -> str:
        return ", ".join(x for x in (self.machine, _mods(self.modules),
                                     self.beacon and f"{_beacons(self)}") if x and x != "-")


@dataclasses.dataclass(frozen=True)
class Ways:
    recipe: str
    item: str
    have: Have
    rows: tuple                         # (Way, ...), the cheapest to build for its output first
    tried: int                          # how many were weighed
    near: float
    rate: float | None = None           # the rate asked for, machines then counted whole
    prices: Prices = dataclasses.field(repr=False, default=None)
    field: object = dataclasses.field(repr=False, default=None)

    @property
    def lines(self) -> tuple:
        return table(self)


#: the prices a way is tried at: hours to write things off over, energy (times coal's price),
#: raw units a tile
HOURS, ENERGY, GROUND = (1, 3, 10, 30, 100, 300, 1000), (0.1, 1, 4), (0, 30, 300)


def coal_price() -> float:
    """Raw units a MJ of coal burnt whole."""
    j = (data().facts["fuels"].get("coal") or {}).get("fuel_value_j")
    return 1e6 / j if j else 0.25


class _Field:
    """Every way to run one recipe, not written out: for each machine its qualities, the fills worth
    trying and the beacons worth trying."""

    def __init__(self, recipe, h, price):
        d = data()
        rec, facts = d.cat.recipe(recipe), d.facts["recipes"].get(recipe) or {}
        self.recipe, self.h, self.price, self.seconds = recipe, h, price, float(rec["energy"])
        self.unit, self.base = d.cat.recipe_rates(recipe, self.seconds)
        self.more = d.cat.bonus_rates(recipe, self.seconds)
        self.item = recipe if recipe in self.base else max(self.base, key=lambda k: self.base[k])
        self.solid = sum(a for x, a in self.unit.items() if not d.cat.is_fluid(x))
        self.goods = [x for x in self.base if not d.cat.is_fluid(x)]
        self.inputs = sum(a * price(x) for x, a in self.unit.items() if a)
        # what one craft moves by hand, and what productivity adds to that
        self.load = self.solid + sum(self.base[x] for x in self.goods)
        self.load_more = sum(self.more[x] for x in self.goods)
        self.last = None                        # the last cheapest: a good first guess
        research = h.research.get(recipe, 0.0)
        cap = float(facts.get("max_productivity") or NEVER)
        self.machines, self.tried = [], 0
        for m in h.machines:
            if not _can(m, recipe):
                continue
            row = d.facts["entities"][m]
            w, hgt = d.cat.size(m)
            slots = int(row.get("module_slots") or 0)
            plain = machine_work(m, recipe)
            mods = [k for k in h.modules if slots and machine_work(m, recipe, modules=[k]) != plain]
            fills, around = _fills(slots, mods, price), _around(h, m, w, hgt, slots, price)
            own = (row.get("base_effect") or {}).get("productivity", 0.0) + research
            bodies = [(m if q == "normal" else f"{m}@{q}",
                       price(d.placer.get(m, m) + ("" if q == "normal" else f"@{q}")))
                      for q in h.qualities]
            bodies = [(k, cost, machine_work(k, recipe).speed) for k, cost in bodies if cost < NEVER]
            self.machines.append((bodies, fills, around, own, cap, float(row.get("energy_w") or 0.0),
                                  float(row.get("drain_w") or 0.0), w, w * (hgt + SIDES * STRIP)))
            self.tried += len(bodies) * len(fills) * len(around)

    def cheapest(self, hours, energy, ground, rate=None):
        """The way whose item costs least at these prices: ``(cost, Way)``. With ``rate`` items a
        second asked for, machines are counted whole."""
        stand = 1 / (hours * 3600)              # what a raw unit that stands costs a second
        best = (NEVER, None) if self.last is None else \
            (self._each(*self.last, stand, energy, ground, rate), self.last)
        floors = (-0.8, -NEVER)                 # past the floor of energy use saving is worth nothing
        weights = (1,) if rate is None else (1, 5, 25, 125)     # a part of a machine costs a whole one
        one, more = self.base[self.item], self.more[self.item]
        for i, (bodies, fills, around, own, cap, use, *_rest) in enumerate(self.machines):
            joule = use / 1e6 * energy
            near = {id(a): a for floor in floors for z in weights for a in _front(
                around, lambda a: (a[4], 0.0, max(floor, a[5]) * joule + a[6] / 1e6 * energy
                                   + (a[7] + a[8] * ground) * stand * z))}
            inside = {id(f): f for floor in floors for z in weights for f in _front(
                fills, lambda f: (f[0], f[1], max(floor, f[2]) * joule + f[3] * stand * z))}
            top = max(a[4] for a in near.values())
            fills = sorted(inside.values(), key=lambda f: -f[1])
            for body in bodies:
                for f in fills:                 # first what it costs at the least, with the best beacons
                    gives = one + min(cap, own + f[1]) * more
                    crafts = body[2] * max(0.2, 1 + f[0] + top) / self.seconds
                    if (self.inputs + (body[1] + f[3]) * stand / crafts) / gives >= best[0]:
                        continue
                    for a in near.values():
                        each = self._each(i, body, f, a, stand, energy, ground, rate)
                        if each < best[0]:
                            best = (each, (i, body, f, a))
        if best[1] is None:
            return best
        self.last = best[1]
        return best[0], self._way(*best[1])

    def _each(self, i, body, f, a, stand, energy, ground, rate):
        """What one item costs this way."""
        crafts, prod, watts, cost, tiles, _held = self._figures(i, body, f, a)
        makes = crafts * (self.base[self.item] + prod * self.more[self.item])
        machines = 1 / makes if rate is None else math.ceil(rate / makes - 1e-9) / rate
        return ((self.inputs * crafts + watts / 1e6 * energy) / makes
                + (cost + tiles * ground) * stand * machines)

    def _figures(self, i, body, fill, a):
        """(crafts a second, productivity, W, cost, tiles, held back) of one machine."""
        _b, _f, _a, own, cap, use, drain, w, ground = self.machines[i]
        prod = min(cap, own + fill[1])
        crafts = body[2] * max(0.2, 1 + fill[0] + a[4]) / self.seconds
        part = 1.0
        load = self.load + prod * self.load_more
        if load and self.h.hand and self.h.belt:
            belts = 2 * SIDES if a[0] == RING else SIDES
            part = min(1.0, min(SIDES * w * self.h.hand, belts * self.h.belt) / load / crafts)
        watts = use * max(0.2, 1 + fill[2] + a[5]) * part + drain + a[6]
        return crafts * part, prod, watts, body[1] + fill[3] + a[7], ground + a[8], part < 0.999

    def _way(self, i, body, fill, a):
        crafts, prod, watts, cost, tiles, held = self._figures(i, body, fill, a)
        return Way(self.recipe, self.item, body[0], fill[4], a[0], a[1], a[2], a[3], a[9], crafts,
                   crafts * (self.base[self.item] + prod * self.more[self.item]), prod, watts, cost,
                   tiles, held)


def _front(things, of) -> list:
    """The things no other beats on ``of(thing)``: (speed, productivity: big is good; cost: small)."""
    out = []
    for sp, pr, co, _i, x in sorted(((*of(x), i, x) for i, x in enumerate(things)),
                                    key=lambda r: (r[2], -r[0], -r[1])):
        if not any(s >= sp and p >= pr for s, p, _ in out):
            out.append((sp, pr, x))
    return [x for _, _, x in out]


def ways(recipe, h: Have | None = None, *, rate=None, near=0.02, prices=None, hours=None,
         energy=None, ground=None) -> Ways:
    """The ways to run ``recipe`` with what ``h`` (a ``Have``, default everything) allows that are
    worth having: for any price of time, energy and ground in ``HOURS``, ``ENERGY`` and ``GROUND``
    (and those given here), the cheapest way of all is a row, or a row costs at most ``near`` more.
    ``rate``: how many a second you want; machines are then counted whole, so a machine far too
    fast for the rate is dear. Without it a part of a machine costs that part, as in a large
    factory. ``prices``: {key: raw units} in place of the bill's value of a thing."""
    d, h = data(), h or have()
    if rate is not None and not 0 < rate < NEVER:
        raise Misuse(f"a rate is above 0, got {rate!r}")
    if not d.cat.has_recipe(recipe):
        makers = d.made_by.get(recipe)
        raise Misuse(f"no recipe {recipe}" + (f"; these make it: {', '.join(makers)}" if makers
                                              else _near(recipe, [r["name"] for r in d.cat.recipes()])))
    if recipe not in h.recipes:
        raise Misuse(f"{recipe} is not open with {h.said}: it needs "
                     + (" or ".join(d.opened.get(recipe) or ("what no technology gives",))))
    if not any(_can(m, recipe) for m in h.machines):
        need = [n for n, r in d.facts["entities"].items() if r.get("crafting_categories")
                and d.cat.has_entity(n) and _can(n, recipe)]
        raise Misuse(f"nothing you have crafts {recipe}: it takes one of {', '.join(need) or '?'}")
    price = prices if isinstance(prices, Prices) else Prices(h, prices)
    if any(price(x) >= NEVER for x in d.cat.recipe_rates(recipe, 1.0)[0]):
        raise Misuse("no price for " + ", ".join(x for x in d.cat.recipe_rates(recipe, 1.0)[0]
                                                 if price(x) >= NEVER) + ": give one (prices=)")
    f, coal = _Field(recipe, h, price), coal_price()
    asked = [(hours or 10.0, coal if energy is None else energy, ground or 0.0)]
    asked += [(t, e * coal, g) for g in GROUND for e in ENERGY for t in HOURS]
    found = [f.cheapest(*at, rate) for at in asked]
    rows, left = {}, []
    for at, (cost, way) in zip(asked, found):
        rows.setdefault(way, None)
    fits = {w: {k for k, at in enumerate(asked) if cost_of(w, price, hours=at[0], energy=at[1],
                                                          ground=at[2], rate=rate).each
                <= found[k][0] * (1 + near)}
            for w in rows}
    kept, left = [found[0][1]], set(range(len(asked))) - fits[found[0][1]]
    while left:                                 # as few rows as serve every price
        w = max(rows, key=lambda w: len(fits[w] & left))
        kept.append(w)
        left -= fits[w]
    kept.sort(key=lambda y: (y.cost / y.makes, y.machine))
    return Ways(recipe, f.item, h, tuple(kept), f.tried, near, rate, price, f)


def _around(h, m, w, hgt, slots, price) -> list:
    """The beacons worth trying round machine ``m``: (layout, how many reach it, its share, the
    beacon, speed, consumption, W, cost, tiles, its modules)."""
    none = ("none", 0, 0.0, "", 0.0, 0.0, 0.0, 0.0, 0.0, ())
    if not slots:
        return [none]
    d, out = data(), []
    for b in h.beacons:
        name, _, q = b.partition("@")
        row = d.facts["entities"][name]
        body, n = price(d.placer.get(name, name) + (f"@{q}" if q else "")), int(row["module_slots"])
        if body >= NEVER:
            continue
        watts = row["energy_w"] * d.q[q or "normal"].get("beacon_power_usage_multiplier", 1.0)
        bw, bh = d.cat.size(name)
        mods = [m[4] for ms in _worth([k for k in h.modules if all(
            v <= 0 or e in (row.get("allowed_effects") or ()) for e, v in module_effects(k).items())],
            price).values() for m in ms]
        for lay, reach, share in layouts(w, hgt, name)[1:]:
            f = together(reach, b) * n
            for k in mods:
                e = module_effects(k)
                out.append((lay, reach, share, b, f * e.get("speed", 0.0), f * e.get("consumption", 0.0),
                            share * watts, share * (body + n * price(k)), share * bw * bh, ((k, n),)))
    return [none] + sieve([((math.exp(-r[4]), math.exp(r[5]), r[6] + 1.0, r[7] + 1.0, r[8] + 1.0), r)
                           for r in out], FINE)


# -- the cheapest --------------------------------------------------------------------------------------------

@dataclasses.dataclass(frozen=True)
class Cost:
    """What one item costs made one way, in raw units, and where it goes."""
    way: Way
    each: float
    ingredients: float
    energy: float
    building: float                     # what stands there, over the hours
    ground: float
    machines: float | None = None       # how many make the rate asked for
    lines: tuple = ()


def cost_of(way: Way, price, *, hours=10.0, energy=None, ground=0.0, rate=None) -> Cost:
    """What an item made ``way`` costs. ``hours``: the running time over which what stands there is
    written off; ``energy``: raw units a MJ (default coal, burnt whole); ``ground``: raw units a
    tile; ``rate``: items a second wanted, made by whole machines."""
    d = data()
    energy = coal_price() if energy is None else energy
    unit, _made = d.cat.recipe_rates(way.recipe, float(d.cat.recipe(way.recipe)["energy"]))
    inp = sum(a * price(x) for x, a in unit.items() if a) * way.crafts / way.makes
    en = way.power_w / 1e6 * energy / way.makes
    n = None if rate is None else math.ceil(rate / way.makes - 1e-9)
    each = 1 / (hours * 3600 * way.makes) if n is None else n / (hours * 3600 * rate)
    parts = (inp, en, way.cost * each, ground * way.tiles * each)
    line = (f"{n} of them: " * bool(n) +
            f"{sum(parts):.4g} raw units each: ingredients {parts[0]:.4g}, energy {parts[1]:.3g}, "
            f"what stands there {parts[2]:.3g} over {hours:g} hours"
            + (f", ground {parts[3]:.3g}" if ground else ""))
    return Cost(way, sum(parts), *parts, machines=n, lines=(line,))


def cheapest(w: Ways, *, hours=10.0, energy=None, ground=0.0) -> Cost:
    """The cheapest way of all those tried, at these prices (``cost_of``)."""
    energy = coal_price() if energy is None else energy
    _each, way = w.field.cheapest(hours, energy, ground, w.rate)
    return cost_of(way, w.prices, hours=hours, energy=energy, ground=ground, rate=w.rate)


# -- in words ------------------------------------------------------------------------------------------------

def _mods(fill) -> str:
    return " + ".join(f"{k} {m.replace('-module', '')}" for m, k in fill) or "-"


def _beacons(w: Way) -> str:
    if not w.beacon:
        return "-"
    kind = "" if w.beacon == "beacon" else f" {w.beacon}"
    return f"{w.layout} ({w.beacons:.3g}){kind}: {_mods(w.beacon_modules)}"


def _watts(w) -> str:
    return f"{w / 1e6:.2f} MW" if w >= 1e6 else f"{w / 1e3:.0f} kW"


def table(w: Ways, *, hours=10.0, energy=None, ground=0.0) -> tuple:
    """The lines a player reads: what they have, a row for each way worth having, the cheapest one
    for how long it is to run."""
    prices, rate = dict(hours=hours, energy=energy, ground=ground), w.rate
    costs = {id(x): cost_of(x, w.prices, rate=rate, **prices) for x in w.rows}
    head = ["machine", "modules", "beacons (reach it)", "makes/s", "more", "power", "cost", "tiles",
            "each"] + ([f"for {rate:g}/s"] if rate else [])
    body = [[x.machine, _mods(x.modules), _beacons(x), f"{x.makes:.3g}" + ("*" if x.held else ""),
             f"+{x.productivity:.0%}" if x.productivity else "-", _watts(x.power_w), f"{x.cost:,.0f}",
             f"{x.tiles:.0f}", f"{costs[id(x)].each:.4g}"] + ([str(costs[id(x)].machines)] if rate else [])
            for x in w.rows]
    wide = [max(len(r[i]) for r in (head, *body)) for i in range(len(head))]
    show = lambda r: "  ".join(c.ljust(n) if i < 3 else c.rjust(n)
                               for i, (c, n) in enumerate(zip(r, wide))).rstrip()
    best = cheapest(w, **prices)
    note = ["  makes/s with * is as fast as its inserters and belts allow, not the machine"] \
        if any(x.held for x in w.rows) else []
    free = [x for x in data().cat.recipe_rates(w.recipe, 1.0)[0]
            if data().cat.is_fluid(x) and w.prices(x) == 0]
    if free:
        note.append(f"  priced at 0: {', '.join(free)} (--price {free[0]}=0.1 gives it one)")
    spans = []                                  # the cheapest by how long it is to run
    for t in HOURS:
        words = cheapest(w, **dict(prices, hours=t)).way.words()
        if not spans or spans[-1][1] != words:
            spans.append((t, words))
    return (*w.have.lines(w.recipe),
            f"{w.recipe}: {w.tried:,} way{'s' * (w.tried > 1)} weighed. Worth having: at any price of "
            f"time, energy and ground, " + (f"one of these {len(w.rows)}" if len(w.rows) > 1 else "this")
            + f" is the cheapest or within {w.near:.0%} of it",
            "  " + show(head), *("  " + show(r) for r in body), *note,
            f"cheapest over {hours:g} hours: {best.way.words()}", f"  {best.lines[0]}",
            *([f"  from {t:g} h: {x}" for t, x in spans] if len(spans) > 1 else ()))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m scripts.ways", description="The ways to run a recipe "
                                 "that are worth having with what you have, and the cheapest.")
    ap.add_argument("recipe", nargs="?", default="processing-unit")
    ap.add_argument("--science", help="the packs you can make: chemical, or chemical,space, or all")
    ap.add_argument("--tech", help="technologies you have, with commas (NAME=LEVEL for a level)")
    ap.add_argument("--quality", help="the best quality to use (normal: none)")
    ap.add_argument("--machines", help="use these machines only, with commas")
    ap.add_argument("--modules", help="use these modules only (speed-module@rare), or none")
    ap.add_argument("--beacons", help="use these beacons only, or none")
    ap.add_argument("--price", action="append", default=[], metavar="THING=RAW",
                    help="a price in raw units (crude-oil=0.1, beacon@rare=5000)")
    ap.add_argument("--hours", type=float, default=10.0, help="write machines off over this long")
    ap.add_argument("--energy", type=float, help="raw units a MJ (default: coal, 0.25)")
    ap.add_argument("--ground", type=float, default=0.0, help="raw units a tile")
    ap.add_argument("--rate", type=float, help="items a second you want: machines are then counted whole")
    ap.add_argument("--near", type=float, default=0.02,
                    help="how much more than the cheapest a row may cost (0.02: 2%%)")
    ap.add_argument("--json", help="also write the rows to this file")
    o = ap.parse_args(argv)
    if not (argv or sys.argv[1:]):              # the example
        o.science = "chemical,production"
    split = lambda v: None if v is None else () if v in ("", "none") else tuple(v.split(","))
    try:
        given = {}
        for p in o.price:
            k, eq, v = p.partition("=")
            if not eq:
                raise Misuse(f"--price is THING=RAW, got {p}")
            given[k] = float(v)
        h = have(technologies=split(o.tech), science=split(o.science), quality=o.quality,
                 machines=split(o.machines), modules=split(o.modules), beacons=split(o.beacons))
        w = ways(o.recipe, h, rate=o.rate, near=o.near, prices=given, hours=o.hours, energy=o.energy,
                 ground=o.ground)
        print("\n".join(table(w, hours=o.hours, energy=o.energy, ground=o.ground)))
    except (Misuse, ValueError) as e:
        raise SystemExit(f"ways: {e}") from None
    if o.json:
        with open(o.json, "w", encoding="utf-8") as f:
            json.dump([dict(dataclasses.asdict(x), stock=x.stock) for x in w.rows], f, indent=1)
        print(f"rows kept in {o.json}")


if __name__ == "__main__":
    main()

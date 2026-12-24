"""What can matter for a goal: the recipes, machines, technologies and items a plan may use, read from
the toolkit's facts (``fk.api``) and grown from the goal until nothing is added. No solver here.

A *way* is one machine on one recipe with one fill of modules and one layout of beacons (``fills``).
``FLOWS`` cannot be stored: ``elec`` and ``heat`` (MJ), ``hand`` (items a second carried by inserters
beyond a machine's own two), ``carry`` (items times tiles of way), ``laid`` (things put down),
``charge`` (MJ for robots) and ``smoke`` (pollution that is answered for: ``attacks.py``).
"""
from __future__ import annotations

import dataclasses

from fk.api import (Catalog, Misuse, game_facts, machine_work, module_effects, qualities, tech_cost,
                    technologies)

from scripts._common import needs_first
from scripts.ways import SIDES, layouts, together

from . import attacks as A
from .robots import FLYER, PORT, PORT_MW, TREE

FLOWS = ("elec", "heat", "hand", "carry", "laid", "charge", "smoke")
#: what the ground of nauvis gives; a data set without Space Age gives all its resources
NAUVIS = ("iron-ore", "copper-ore", "coal", "stone", "uranium-ore", "crude-oil")
SPACE_AGE = "space-age"
#: a machine the player feeds and empties by hand: nothing beside it, some of the player's time
FED = {"hand-fed drill": "burner-mining-drill", "hand-fed furnace": "stone-furnace"}
#: the player's time one of them takes: a player keeps twenty going and does nothing else
TEND = 0.05
WOOD_PER_S = 4.0                # wood a second from felling trees
SUN = 0.7                       # a solar panel's mean over a day, of its output at noon
SUN_STORE = 0.84                # accumulators a panel needs to last the night
#: seconds of the player's time for a thing put down by hand, where nothing says otherwise
PLACE = 0.5
ALLOW = ("modules", "beacons", "machines", "research", "robots")


def real(kind) -> str:
    """The machine a kind is: ``electric-mining-drill on iron-ore`` is an electric mining drill (it stays
    on its ore), a hand-fed furnace a stone furnace."""
    name = kind.partition(" on ")[0]
    return FED.get(name, name)


@dataclasses.dataclass(frozen=True)
class Kind:
    """A kind of thing that stands and is counted."""
    name: str
    item: str                       # what places it
    cats: frozenset = frozenset()   # the recipe categories it runs
    speed: float = 1.0
    width: int = 3
    height: int = 3
    slots: int = 0
    beside: tuple = ()              # ((item, how many), ...): what goes down with one
    fed: bool = False

    @property
    def moves(self) -> bool:
        """An inserter or a belt counted on its own."""
        return any(c == "belt" or c.startswith("move ") for c in self.cats)

    @property
    def tiles(self) -> float:
        """Ground: the machine and the strips for inserters and belts on two sides."""
        if self.moves:
            return 0.0
        return self.width * (self.height + (2 * SIDES if self.cats else 0))


@dataclasses.dataclass(frozen=True)
class Rec:
    """A recipe, a thing dug or pumped, a source of power, or a unit of a technology."""
    name: str
    takes: dict
    gives: dict                     # what productivity multiplies
    plain: dict                     # what it does not: a catalyst given back
    seconds: float
    cats: frozenset
    techs: tuple = ()               # any one of these opens it; () for open from the start
    hand: bool = False              # the player's own hands may craft it
    solid: float = 0.0              # items one craft takes and gives back untouched by productivity
    goods: float = 0.0              # items one craft makes


@dataclasses.dataclass(frozen=True)
class Fill:
    """One fill of a machine's slots and the beacons round it, as sums over the machine."""
    speed: float = 0.0
    productivity: float = 0.0
    consumption: float = 0.0
    pollution: float = 0.0
    own: tuple = ()                 # ((module, count), ...) in the machine
    layout: str = "none"
    reach: float = 0.0              # beacons that reach it
    share: float = 0.0              # beacons it pays for
    beacon: str = ""
    inside: tuple = ()              # ((module, count), ...) in each beacon

    @property
    def holds(self) -> dict:
        """{module or beacon: how many one machine takes up}."""
        out = dict(self.own)
        if self.share:
            out[self.beacon] = self.share
            for m, n in self.inside:
                out[m] = out.get(m, 0) + n * self.share
        return out


class Facts:
    """The data set's facts, read once."""

    def __init__(self):
        self.cat, self.f, self.techs = Catalog.load(), game_facts(), technologies()
        ents = self.f["entities"]
        space = SPACE_AGE in self.f["mods"]
        self.ground = {n: r for n, r in self.f["resources"].items() if not space or n in NAUVIS}
        self.placer = {n: (self.cat.entity(n).get("placed_by") or [n])[0] for n in ents
                       if self.cat.has_entity(n)}
        self.opened = {}
        for t in self.techs.values():
            for r in t.unlocks:
                self.opened.setdefault(r, []).append(t.name)
        self.recipes = {}
        for r in self.cat.recipes():
            n = r["name"]
            if r.get("hidden") or "barrel" in n or str(r.get("category", "")).startswith("recycling"):
                continue
            if r.get("enabled", True) or n in self.opened:
                self.recipes[n] = self._recipe(r)
        self._digging()

    def _recipe(self, r) -> Rec:
        n, s = r["name"], float(r["energy"])
        takes, makes = self.cat.recipe_rates(n, s)
        gives = self.cat.bonus_rates(n, s)
        facts = self.f["recipes"].get(n) or {}
        cats = frozenset(facts.get("categories") or [r.get("category")])
        fluid = self.cat.is_fluid
        hands = set(self.f["character"]["crafting_categories"]) & cats \
            and not facts.get("hidden_from_player_crafting") and not any(map(fluid, takes))
        plain = {k: v - gives.get(k, 0.0) for k, v in makes.items() if v - gives.get(k, 0.0) > 1e-12}
        return self._rec(n, takes, {k: v for k, v in gives.items() if v > 0}, plain, s, cats,
                         () if n not in self.opened and r.get("enabled", True)
                         else tuple(self.opened[n]), bool(hands))

    def _rec(self, name, takes, gives, plain, seconds, cats, techs=(), hand=False) -> Rec:
        solid = lambda d: sum(v for k, v in d.items() if k not in FLOWS and not k.startswith("T:")
                              and not self.cat.is_fluid(k))
        return Rec(name, takes, gives, plain, seconds, frozenset(cats), tuple(techs), hand,
                   solid(takes) + solid(plain), solid(gives))

    def _digging(self):
        """What the ground gives, water and power, as recipes of categories of their own."""
        wet = tuple(n for n, t in self.techs.items() if "mining-with-fluid" in t.effects)
        # an ore that lies in the ground in several ways is dug the plainest: with no fluid, soonest
        plain = sorted(self.ground.values(), key=lambda r: (bool(r.get("required_fluid")), r["mining_time"]))
        seen = set()
        for r in plain:
            if set(r["results"]) <= seen:
                continue
            seen |= set(r["results"])
            if r.get("fluid_results"):
                for x in r["results"]:
                    self.recipes[f"pump {x}"] = self._rec(f"pump {x}", {}, {x: 10.0}, {},
                                                          float(r["mining_time"]), (f"pump {x}",))
                continue
            takes, techs = {}, ()
            if r.get("required_fluid"):
                takes, techs = {r["required_fluid"]: r["fluid_amount"] / 10}, wet
            for x in r["results"]:
                self.recipes[f"dig {x}"] = self._rec(f"dig {x}", takes, {x: 1.0}, {},
                                                     float(r["mining_time"]), (f"dig {x}",), techs)
        self.recipes["pump water"] = self._rec("pump water", {}, {"water": 1200.0}, {}, 1.0, ("water",))

    def kind_rows(self):
        """Every machine a plan may use, by name: (Kind without what stands beside it)."""
        out = {}
        for n, r in self.f["entities"].items():
            if n not in self.placer:
                continue
            w, h = self.cat.size(n)
            kw = dict(item=self.placer[n], width=w, height=h, slots=int(r.get("module_slots") or 0))
            burner = r.get("burner") and "chemical" not in (r.get("fuel_categories") or ())
            if r.get("crafting_categories") and not burner:
                out[n] = Kind(n, cats=frozenset(r["crafting_categories"]), speed=r["crafting_speed"], **kw)
            elif r["type"] == "mining-drill" and not burner:
                on = list({x: (x, g) for g in self.ground.values() for x in g["results"]
                           if g["category"] in (r.get("resource_categories") or ())
                           and not (g.get("required_fluid") and r.get("burner"))}.values())
                for x, g in on:                 # a drill stays on its ore
                    name = f"{n} on {x}" if len(on) > 1 else n
                    out[name] = Kind(name, cats=frozenset((
                        ("pump " if g.get("fluid_results") else "dig ") + x,)), speed=r["mining_speed"], **kw)
            elif r["type"] == "lab":
                out[n] = Kind(n, cats=frozenset(("lab",)), speed=r.get("researching_speed") or 1.0, **kw)
            elif r["type"] == "beacon":
                out[n] = Kind(n, **dict(kw, slots=0))
            elif n == "offshore-pump":
                out[n] = Kind(n, cats=frozenset(("water",)), **dict(kw, slots=0))
        return out


_FACTS = {}


def facts() -> Facts:
    import os
    key = os.environ.get("FK_PACK") or ""
    if key not in _FACTS:
        _FACTS[key] = Facts()
    return _FACTS[key]


# -- which technologies a goal needs ------------------------------------------------------------------

def trigger_item(f, tech):
    """What must be made to open a technology that no lab researches: ``(item, count)``; None where a
    plan cannot do it (a platform, a spawner, a rock of another planet)."""
    t = f.techs[tech].trigger
    if not t:
        return None
    if t.get("type") in ("craft-item", "craft-fluid"):
        thing = t.get("item") or t.get("fluid")
        return (thing, float(t.get("count") or 1)) if thing else None
    if t.get("type") == "mine-entity":
        for e in t.get("entities") or ():
            if e in f.ground:
                return f.ground[e]["results"][0], float(t.get("count") or 1)
    return None


def packs(f, tech) -> dict:
    return dict((f.techs[tech].unit or {}).get("ingredients") or {})


def units(f, tech) -> float:
    return float(tech_cost(tech).count or 0) if f.techs[tech].trigger is None else 0.0


def needed(f, have=frozenset(), without=frozenset(), stock=()):
    """What each item and technology needs researched, beyond ``have``: ``(items, techs)``, each
    {name: frozenset of technologies}; what cannot be had is in neither. An item is made by the recipe
    whose technologies cost least; what lies in ``stock`` and cannot be made is there as it is."""
    price = {n: units(f, n) * sum(packs(f, n).values()) + 1.0 for n in f.techs}
    weigh = lambda s: sum(price[x] for x in s)
    item = dict({x: frozenset() for r in f.ground.values() if not r.get("fluid_results")
                 for x in r["results"] if not r.get("required_fluid")})
    item["wood"] = frozenset()
    tech, cost = {n: frozenset() for n in have}, {x: 0.0 for x in item}
    kinds = f.kind_rows()
    by_cat = {}
    for k in kinds.values():
        for c in k.cats:
            by_cat.setdefault(c, []).append(k)
    recipes = [r for r in f.recipes.values() if r.name not in without]
    spare, changed = sorted(stock), True
    while changed or spare:
        if not changed:                         # the rest of the stock: what no recipe reached
            item.update({x: frozenset() for x in spare if x not in item})
            cost.update({x: 0.0 for x in spare if x not in cost})
            spare = []
        changed = False
        for n, t in f.techs.items():            # technologies
            if n in have or n in without:
                continue
            asks = [tech.get(p) for p in t.prerequisites] + [item.get(p) for p in packs(f, n)]
            if t.trigger is not None:
                trig = trigger_item(f, n)
                asks.append(item.get(trig[0]) if trig else None)
            if any(a is None for a in asks):
                continue
            got = frozenset((n,)).union(*asks)
            if n not in tech or weigh(got) < weigh(tech[n]) - 1e-9:
                tech[n], changed = got, True
        for r in recipes:
            asks = [item.get(x) for x in r.takes]
            if any(a is None for a in asks):
                continue
            if r.techs:
                opens = [tech[t] for t in r.techs if t in tech]
                if not opens:
                    continue
                asks.append(min(opens, key=weigh))
            if not r.hand:
                run = [item[k.item] for c in r.cats for k in by_cat.get(c, ())
                       if k.item in item and k.name not in without]
                if not run:
                    continue
                asks.append(min(run, key=weigh))
            got = frozenset().union(*asks)
            w = weigh(got)
            for x in (*r.gives, *r.plain):
                if x not in item or w < cost[x] - 1e-9:
                    item[x], cost[x], changed = got, w, True
    return item, tech


# -- the world of one goal ----------------------------------------------------------------------------------

class World:
    """The recipes, machines and technologies a plan for ``goal`` ({item: how many}) and ``learn``
    (technologies to have at the end) may use."""

    def __init__(self, goal, learn=(), *, state, allow=ALLOW, without=(), extras=(), well=200.0,
                 need=None, nests="far"):
        f = self.f = facts()
        self.goal, self.learn, self.state = dict(goal), tuple(learn), state
        self.allow, self.without, self.well = frozenset(allow), frozenset(without), float(well)
        self.known = frozenset(state.technologies)
        self.nests = A.nests_of(nests) if A.known_here(f.f) else None
        self.attacks = self.nests is not None
        self.begun = A.before(state.hours, state.evolution)     # seconds played, pollution made before
        item, tech = need or needed(f, self.known, self.without, state.stock)
        for x in goal:
            if x not in item:
                raise Misuse(f"{x} cannot be made" + (f" without {', '.join(sorted(self.without))}"
                             if self.without else " from what this ground gives"))
        for x in learn:
            if x not in tech:
                raise Misuse(f"{x} cannot be researched from what this ground gives")
        self.must = frozenset().union(*(item[x] for x in goal), *(tech[x] for x in learn)) - self.known
        more = frozenset().union(*(tech[x] for x in extras if x in tech)) - self.known
        # power and inserters are always wanted, whatever the goal says of them
        self.small = self._small(item)
        for x in ("steam-engine", "boiler", "offshore-pump", *self.small.values()) + (
                ("lab",) if self.must | more else ()) + ((A.ROUNDS[0], A.TURRET) if self.attacks else ()):
            if x == self.small["fast"]:
                continue
            self.must |= item.get(x, frozenset()) - self.known
        self.techs = tuple(sorted(self.must | more))
        self.instead = self._instead()
        self.settle()

    def _small(self, item) -> dict:
        """The belt, inserter and pole that go down with everything: of each kind the one that takes the
        least research, and of those alike the plainest; ``fast``: the inserter beside it."""
        f, rows = self.f, self.f.f["entities"]
        weigh = lambda n: (sum(1 + units(f, t) for t in item[f.placer[n]]), n)

        def first(kind, ok=lambda r: True, usual=""):
            some = [n for n, r in rows.items() if r["type"] == kind and n in f.placer
                    and f.placer[n] in item and n not in self.without and ok(f.cat.entity(n))]
            low = min([weigh(n)[0] for n in some] or [0])
            some = [n for n in some if weigh(n)[0] == low]
            return usual if usual in some else min(some, default=usual)
        return {"belt": first("transport-belt", usual="transport-belt"), "fast": "fast-inserter",
                "inserter": first("inserter", lambda r: not r.get("bulk") and rows[r["name"]].get(
                    "energy_source") == "electric", "inserter"),
                "pole": first("electric-pole", usual="small-electric-pole")}

    def _instead(self) -> dict:
        """{what lies in store: the belt, inserter or pole it stands in for}: a better one that is there goes down
        beside a machine as the plain one does."""
        rows, out = self.f.f["entities"], {}
        for part in ("belt", "inserter", "pole"):
            plain = self.small[part]
            for x, n in self.state.stock.items():
                r = rows.get(x)
                if r and n and x != plain and x != self.small["fast"] and plain in rows \
                        and r["type"] == rows[plain]["type"] and r.get("energy_source") == rows[plain].get("energy_source"):
                    out[x] = plain
        return out

    # -- growing it --

    def open(self, r) -> bool:
        return not r.techs or any(t in self.known or t in self.techs for t in r.techs)

    def settle(self):
        f = self.f
        rows = {n: k for n, k in f.kind_rows().items() if n not in self.without}
        makers = {}                             # item -> the recipes open to the plan that make it
        for r in f.recipes.values():
            if r.name not in self.without and self.open(r):
                for x in (*r.gives, *r.plain):
                    makers.setdefault(x, []).append(r)
        fuels = {n: r["fuel_value_j"] / 1e6 for n, r in f.f["fuels"].items()
                 if r["category"] == "chemical" and n in ("coal", "wood", "solid-fuel")}
        # with no player only robots bring wood, a tree a flight: enough to build with, and no forest to burn
        self.fuels = {n: v for n, v in fuels.items() if n in makers or n == "wood" and self.state.hands}
        want = set(self.goal) | {"coal"} & set(self.fuels) | set(self.instead)
        for t in self.techs:
            want |= set(packs(f, t))
            trig = trigger_item(f, t)
            want |= {trig[0]} if trig else set()
        self.guards = tuple(x for x in A.WEAPONS if x in makers and x not in self.without) if self.attacks else ()
        want |= {*self.guards, *([A.TURRET] if self.guards else ())}
        recipes, kinds, cats = {}, {}, {"lab"} if any(packs(f, t) for t in self.techs) else set()
        self._power(kinds, recipes, makers)
        self._movers(kinds, recipes, makers)
        self._flyers(kinds, recipes, makers)
        for k in kinds.values():
            cats |= {"water"} if any(i == "offshore-pump" for i, _ in k.beside) else set()
        while True:
            size = len(want), len(recipes), len(kinds)
            for k in kinds.values():
                want |= {k.item, *(i for i, _ in k.beside)}
            for x in list(want):
                for r in makers.get(x, ()):
                    if r.name not in recipes:
                        recipes[r.name] = r
                        want |= set(r.takes) - set(FLOWS)
            for r in recipes.values():
                cats |= r.cats
            for n, k in rows.items():
                if n not in kinds and k.cats & cats and (
                        k.item in makers or self.state.stock.get(k.item)
                        or self.state.machines.get(n) or self.state.machines.get(real(n))):
                    kinds[n] = self._beside(k)
            if "modules" in self.allow and any(k.slots for k in kinds.values()):
                for m in f.f["modules"]:
                    if m in makers and m not in self.without and "quality" not in m \
                            and self._useful(m):
                        kinds.setdefault(m, Kind(m, m, width=0))
                if "beacons" in self.allow:
                    for n, k in rows.items():
                        if f.f["entities"].get(n, {}).get("type") == "beacon" and k.item in makers:
                            kinds[n] = dataclasses.replace(k, beside=((self.small["pole"], 0.5),))
            if size == (len(want), len(recipes), len(kinds)):
                break
        for fed, n in FED.items():              # what the player feeds is moved about as it is wanted
            some = [k for k in kinds.values() if real(k.name) == n]
            if some:
                kinds[fed] = dataclasses.replace(some[0], name=fed, beside=(), fed=True, slots=0,
                                                 cats=frozenset().union(*(k.cats for k in some)))
        recipes = {n: r for n, r in recipes.items()
                   if r.hand or any(r.cats & k.cats for k in kinds.values())}
        for t in self.techs:
            if packs(f, t):
                u = tech_cost(t)
                recipes["T:" + t] = f._rec("T:" + t, packs(f, t), {"T:" + t: 1.0}, {}, float(u.time),
                                           ("lab",))
        self.recipes, self.kinds = recipes, dict(sorted(kinds.items()))
        self.items = tuple(sorted({x for r in recipes.values() for x in (*r.takes, *r.gives, *r.plain)
                                   if x not in FLOWS and not x.startswith("T:")}
                                  | want | {"wood"} | set(self.goal)))
        self.modules = tuple(k for k in self.kinds if k in f.f["modules"])
        self.beacons = tuple(k for k in self.kinds if k in f.f["entities"]
                             and f.f["entities"][k]["type"] == "beacon")
        self.pairs = tuple((r, k) for r, v in recipes.items() for k, d in self.kinds.items()
                           if v.cats & d.cats and self._runs(v, d))
        self.units = {t: units(f, t) for t in self.techs}
        self.trigger = {t: trigger_item(f, t) for t in self.techs if f.techs[t].trigger}
        # what opens before it: what the game asks, and what opens its packs, where a start has skipped that
        self.before = {t: tuple(dict.fromkeys(
            p for p in (*f.techs[t].prerequisites, *(o for x in packs(f, t) for o in f.opened.get(x, ())[:1]))
            if p in self.techs and p != t)) for t in self.techs}
        # opened by digging something with a machine the technology before it gives: two steps on
        self.dug = {t for t in self.techs if (f.techs[t].trigger or {}).get("type") == "mine-entity"}
        # the first step a technology can open in: with no hands and no machine that crafts, one is put down first
        self.soonest = 1 if self.state.hands or any(
            "crafting" in self.kinds[k].cats for k in self.state.machines if k in self.kinds) else 2
        self._fills = {}

    def _useful(self, m) -> bool:
        e = module_effects(m)
        return e.get("speed", 0) > 0 or e.get("productivity", 0) > 0 or e.get("consumption", 0) < 0

    def _runs(self, r, k) -> bool:
        """A machine with no fluid boxes runs no recipe with a fluid, nor does one that is fed by hand."""
        wet = any(self.f.cat.is_fluid(x) for x in (*r.takes, *r.gives) if x not in FLOWS)
        if not wet or r.name.startswith(("pump ", "dig ")):
            return True
        return not k.fed and self.f.cat.has_fluid_boxes(k.name)

    def _beside(self, k) -> Kind:
        """What goes down with a machine: an inserter for what comes in and one for what goes out,
        belts shared by the rows on both sides, half a pole; pipes where it handles fluids. Counted
        from the sizes of the machines, not from layouts that were built."""
        row = self.f.f["entities"].get(real(k.name)) or {}
        electric = row.get("energy_source") == "electric"
        belt, hand, pole = self.small["belt"], self.small["inserter"], self.small["pole"]
        if row.get("type") == "mining-drill":
            if any(c.startswith("pump ") for c in k.cats):
                put = [("pipe", 10), (pole, 1)]
            else:
                put = [(belt, k.width / 2), (pole, 0.5) if electric else (hand, 1)]
        elif row.get("type") == "lab":
            put = [(hand, 1), (belt, k.width / 2), (pole, 0.33)]
        elif row.get("type") == "offshore-pump":
            put = []
        elif k.name == "oil-refinery":
            put = [("pipe", 10), (pole, 0.5)]
        else:
            put = [(hand, 3 if k.width >= 9 else 2), (belt, k.width),
                   (pole, 1 if k.width >= 9 else 0.5 if k.width >= 3 else 0.33)]
            if self.f.cat.has_fluid_boxes(k.name) and "crafting" not in k.cats:
                put.append(("pipe", 2))
        return dataclasses.replace(k, beside=tuple(put))

    def _power(self, kinds, recipes, makers):
        f, ents = self.f, self.f.f["entities"]
        steam = f.f["steam_per_s"]
        if "steam-engine" in makers and "boiler" in makers and "steam-engine" not in self.without:
            mw = ents["steam-engine"]["power_output_w"] / 1e6
            boilers = steam["steam-engine"] / steam["boiler"]
            eff = ents["boiler"].get("effectivity") or 1.0
            heat = boilers * ents["boiler"]["energy_w"] / 1e6 / eff
            kinds["steam-engine"] = Kind("steam-engine", "steam-engine", frozenset(("steam power",)), 1.0,
                                         *f.cat.size("steam-engine"), beside=(
                                             ("boiler", boilers), ("offshore-pump", 0.05),
                                             (self.small["inserter"], 0.5), (self.small["belt"], 0.75)))
            recipes["steam power"] = f._rec("steam power", {"heat": heat, "smoke": boilers * self.smoke("boiler")},
                                            {"elec": mw}, {}, 1.0, ("steam power",))
        if "solar-panel" in makers and "accumulator" in makers and "solar-panel" not in self.without:
            mw = (f.cat.entity("solar-panel").get("energy") or {}).get("output_w") or 60000.0
            kinds["solar-panel"] = Kind("solar-panel", "solar-panel", frozenset(("sun",)), 1.0,
                                        *f.cat.size("solar-panel"), beside=(
                                            ("accumulator", SUN_STORE), (self.small["pole"], 0.3)))
            recipes["sun"] = f._rec("sun", {}, {"elec": mw / 1e6 * SUN}, {}, 1.0, ("sun",))

    def _movers(self, kinds, recipes, makers):
        """Inserters beyond the two of a machine, and belts beyond those beside it."""
        for n in (self.small["inserter"], self.small["fast"]):
            if n in makers and n not in self.without:
                kinds[n] = Kind(n, n, frozenset(("move " + n,)), 1.0, 1, 1, beside=((self.small["pole"], 0.1),))
                recipes["move " + n] = self.f._rec("move " + n, {}, {
                    "hand": self.f.cat.inserter_throughput(n)}, {}, 1.0, ("move " + n,))
        belt = self.small["belt"]
        if belt in makers:
            kinds[belt] = Kind(belt, belt, frozenset(("belt",)), 1.0, 1, 1)
            recipes["belt"] = self.f._rec("belt", {}, {"carry": self.f.cat.belt_throughput(belt)}, {}, 1.0,
                                          ("belt",))

    def _flyers(self, kinds, recipes, makers):
        """Construction robots and the roboports that charge them, where there are any or they can be made. What a
        second of flying builds and takes hangs on the way and the research (``Program.flights``)."""
        have = lambda n: n in makers or self.state.stock.get(n) or self.state.machines.get(n)
        if not all(have(n) and n not in self.without and self.f.cat.has_entity(n) for n in (FLYER, PORT)) or not (
                "robots" in self.allow or not self.state.hands):
            return
        kinds[FLYER] = Kind(FLYER, FLYER, frozenset(("fly",)), 1.0, 0, 0)
        kinds[PORT] = Kind(PORT, PORT, frozenset(("charge",)), 1.0, *self.f.cat.size(PORT),
                           beside=((self.small["pole"], 1),))
        recipes["fly"] = self.f._rec("fly", {"charge": 1.0, PORT: 1.0}, {"laid": 1.0}, {}, 1.0, ("fly",))
        if not self.state.hands:
            recipes["fell"] = self.f._rec("fell", {"charge": 1.0}, {"wood": TREE}, {}, 1.0, ("fly",))
        recipes["charge"] = self.f._rec("charge", {"elec": PORT_MW}, {"charge": PORT_MW}, {}, 1.0, ("charge",))

    # -- numbers --

    def flying(self, techs) -> float:
        """What research adds to the speed of robots."""
        return sum(self.f.techs[t].effects.get("worker-robot-speed", 0.0) for t in techs)

    def bonus(self, kind, techs) -> float:
        """What research adds to a kind of machine: a lab's speed, a drill's productivity."""
        cats = self.kinds[kind].cats
        word = "laboratory-speed" if "lab" in cats else "mining-drill-productivity-bonus" \
            if any(c.startswith(("dig ", "pump ")) for c in cats) else None
        return sum(self.f.techs[t].effects.get(word, 0.0) for t in techs) if word else 0.0

    def digging(self, techs) -> float:
        """Ore a second the player digs by hand, for a mining time of 1."""
        return self.f.f["character"]["mining_speed"] * (
            1 + sum(self.f.techs[t].effects.get("character-mining-speed", 0.0) for t in techs))

    def takes_module(self, recipe, kind, m) -> bool:
        name = real(kind)
        r = recipe if recipe in self.f.f["recipes"] else None
        with_, plain = machine_work(name, r, modules=[m]), machine_work(name, r)
        return (with_.speed, with_.productivity, with_.consumption) != (
            plain.speed, plain.productivity, plain.consumption)

    def fills(self, recipe, kind) -> tuple:
        """Every fill of modules and layout of beacons for a machine on a recipe, plain first: its
        slots full, of one module or two of different sorts, and one module in the beacons."""
        k = self.kinds[kind]
        if not k.slots or not self.modules:
            return (Fill(),)
        mods = tuple(m for m in self.modules if self.takes_module(recipe, kind, m))
        key = k.slots, k.width, k.height, mods
        if key not in self._fills:
            rows = self.f.f["modules"]
            own = [()] + [((m, k.slots),) for m in mods]
            own += [((a, i), (b, k.slots - i)) for x, a in enumerate(mods) for b in mods[x + 1:]
                    if rows[a]["category"] != rows[b]["category"] for i in range(1, k.slots)]
            near = [("none", 0.0, 0.0, "", ())]
            for b in self.beacons:
                row = self.f.f["entities"][b]
                ok = set(row.get("allowed_effects") or ())
                for m in self.modules:
                    if all(v <= 0 or e in ok for e, v in module_effects(m).items()):
                        near += [(lay, reach, share, b, ((m, int(row["module_slots"])),))
                                 for lay, reach, share in layouts(k.width, k.height, b)[1:]]
            out = []
            for o in own:
                for lay, reach, share, b, inside in near:
                    s = {"speed": 0.0, "productivity": 0.0, "consumption": 0.0, "pollution": 0.0}
                    for ms, f in ((o, 1.0), (inside, together(reach, b) if b else 0.0)):
                        for m, n in ms:
                            for e, v in module_effects(m).items():
                                if e in s:
                                    s[e] += n * f * v
                    out.append(Fill(s["speed"], s["productivity"], s["consumption"], s["pollution"], o, lay,
                                    reach, share, b, inside))
            self._fills[key] = tuple(out)
        return self._fills[key]

    def power(self, kind) -> tuple:
        """(MW drawn at work, MW drain, MW burnt) of one plain machine."""
        row = self.f.f["entities"].get(real(kind)) or {}
        use = float(row.get("energy_w") or 0.0) / 1e6
        if kind == PORT:                                # what it gives to robots is a flow of its own
            return use, 0.0, 0.0
        if row.get("burner"):
            return 0.0, 0.0, use / float(row.get("effectivity") or 1.0)
        if row.get("energy_source") != "electric" or row.get("type") in ("generator", "solar-panel"):
            return 0.0, 0.0, 0.0
        return use, float(row.get("drain_w") or 0.0) / 1e6, 0.0

    def smoke(self, kind) -> float:
        """Pollution a second of one plain machine at work; 0 where the plan has no enemies."""
        return A.enemies()["machines"].get(real(kind), 0.0) / 60 if self.attacks else 0.0

    def beacon_power(self, beacon) -> float:
        return float(self.f.f["entities"][beacon]["energy_w"]) / 1e6 if beacon else 0.0

    def own_hands(self, kind) -> float:
        """Items a second the inserters that go down with a machine move."""
        hand = self.small["inserter"]
        if hand not in self.kinds:
            return 0.0
        return dict(self.kinds[kind].beside).get(hand, 0) * self.f.cat.inserter_throughput(hand)

    def most_moved(self, kind, fast=True) -> float:
        """Items a second a machine can be fed and emptied of at the most: an inserter of the best kind
        (``fast``: fast inserters are to be had) on every tile of two sides."""
        k = self.kinds[kind]
        if k.fed or not k.cats or any(c.startswith(("dig ", "pump ")) for c in k.cats) \
                or k.moves or k.cats & {"steam power", "sun", "water", "fly", "charge"}:
            return float("inf")
        best = self.small["fast" if fast and self.small["fast"] in self.kinds else "inserter"]
        return SIDES * k.width * self.f.cat.inserter_throughput(best) if best in self.kinds else float("inf")

    def counts_hands(self, kind) -> bool:
        return self.most_moved(kind) < float("inf")

    def yield_of(self, recipe) -> float:
        """How much more than one cycle's 10 a well gives (200%)."""
        return self.well / 100.0 if recipe.startswith("pump ") and recipe != "pump water" else 1.0


__all__ = ["World", "Kind", "Rec", "Fill", "facts", "needed", "needs_first", "packs", "units",
           "trigger_item", "real", "FLOWS", "FED", "TEND", "ALLOW", "PLACE", "WOOD_PER_S", "qualities"]

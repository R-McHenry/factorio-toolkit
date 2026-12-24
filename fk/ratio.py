"""The ratio calculator (K24, A2, M11).

It answers, for an item and a rate, the machines and raw inputs it takes, with every machine at
full speed. A make script may call it to fill a parameter (``elaborate(source,
params={"columns": ratio(...).machines["iron-gear-wheel"]})``); the toolkit itself never picks
a value (M11).

The model is the hand calc's: every machine at full speed (A2), mining productivity the drills'
only bonus (+10% a level). ``modules`` puts modules in every crafter that has slots and ``beacons``
puts beacons round them, as the game applies them (``fk.facts.work``): productivity modules only
where the recipe and the machine take them, a machine's own productivity (a foundry's +50%) always,
the whole capped at the recipe's maximum, speed never below 20%. Each item has one recipe, chosen by:

1. ``recipes`` ({item: recipe}),
2. the recipe named after the item,
3. petroleum gas from basic oil processing, heavy and light oil from advanced oil processing,
4. else the first recipe in the catalog a machine of the catalog makes (a finding names the
   others).

Ore a drill mines, ``raw`` items, steam, crude oil, water and what no recipe makes are raw
inputs. Every figure comes from ``fk.facts``: where the data has none (what an offshore pump or
a pumpjack on a well gives), the raw input is listed with its rate and no machine count, and a
``no-rate`` finding says so (F2).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from .facts import catalog as _catalog
from .facts import facts as _facts
from .facts import quality as _quality
from .facts import work as _work
from .report import Finding, Misuse, Result

__all__ = ["RatioRow", "Ratio", "ratio", "material_cost"]

DRILL = "electric-mining-drill"
FUEL = "coal"
#: raw inputs no recipe makes and no drill mines into items
FLUIDS_RAW = ("crude-oil", "water", "steam")
#: the recipes oil products come from when no recipe is named after them (rule 3)
OIL = {"petroleum-gas": "basic-oil-processing", "heavy-oil": "advanced-oil-processing",
       "light-oil": "advanced-oil-processing"}
#: the machine each recipe category prefers where several make it (the plain, early one)
PREFER = ("assembling-machine-2", "stone-furnace", "chemical-plant", "oil-refinery", "centrifuge")
_EPS = 1e-9


@dataclass(frozen=True)
class RatioRow:
    item: str
    recipe: str
    machine: str
    count: float                    # machines at full speed; a script rounds it (M10)
    rate: float                     # items per second made
    also: tuple = ()                # other items the same machines make (counted once, here)


@dataclass(frozen=True)
class Ratio(Result):
    item: str = ""
    rate: float = 0.0
    rows: tuple = ()                # (RatioRow, ...), the item first
    raw: tuple = ()                 # ((raw item, items per second), ...)

    @property
    def machines(self) -> dict:
        out = {}
        for r in self.rows:
            for x in (r.item, *r.also):
                out[x] = r.count
        return out


@dataclass
class _Step:
    recipe: str
    machine: str
    makes: dict
    needs: dict
    fuel: float = 0.0
    items: list = field(default_factory=list)
    count: float = 0.0
    depth: int = 0


def _net(needs, makes):
    """A recipe's rates without what it makes for itself (kovarex's uranium-235)."""
    for x in set(needs) & set(makes):
        left = makes.pop(x) - needs.pop(x)
        if left > _EPS:
            makes[x] = left
        elif left < -_EPS:
            needs[x] = -left
    return needs, makes


def _modules(mods):
    out = []
    known = _facts.load().get("modules") or {}
    for w in ([mods] if isinstance(mods, str) else list(mods or ())):
        name, q = _quality.split(w)
        if name not in known:
            raise Misuse(f"{w}: not a module")
        if _quality.module_effects(w).get("quality", 0) > 0:
            raise Misuse(f"{w}: a quality module makes the item at several qualities; the "
                         "ratio calculator does not plan quality")
        out.append(w)
    return out


def _beacons(spec):
    """``beacons`` for one machine as written -> the beacons as ``fk.facts.work`` takes them:
    ``(count, modules)`` or ``(count, modules, beacon)``, one module name filling every slot."""
    if not spec:
        return ()
    try:
        count, mods, *kind = spec
        count, kind = int(count), (kind or ["beacon"])[0]
    except (TypeError, ValueError):
        raise Misuse(f"beacons are (count, modules) or (count, modules, beacon), got {spec!r}") \
            from None
    row = _facts.entity(_quality.base(kind))
    if row.get("type") != "beacon":
        raise Misuse(f"{kind}: not a beacon")
    mods = _modules(mods)
    for m in mods:
        if not _work.takes_module(m, row):
            raise Misuse(f"{m} goes in no {_quality.base(kind)}")
    slots = int(row.get("module_slots") or 0)
    mods = mods * slots if len(mods) == 1 else mods[:slots]
    return ((kind, tuple(mods)),) * max(0, count)


def _apply_modules(machine, recipe, mods, beacons, findings):
    """(speed factor, productivity) of ``machine`` on ``recipe`` with ``mods`` in its slots and
    ``beacons`` reaching it."""
    row = _facts.entity(_quality.base(machine))
    if not row.get("crafting_speed"):
        return 1.0, 0.0
    slots = int(row.get("module_slots") or 0)
    if (mods or beacons) and not slots:
        findings.append(Finding("no-slots", machine, f"{machine} has no module slots: planned "
                                f"without modules for {recipe}", warning=True))
        mods = beacons = ()
    rrow = _facts.load()["recipes"].get(recipe) or {}
    want = mods * slots if len(mods) == 1 else mods[:slots]
    refused = [_quality.base(m) for m in want if not _work.takes_module(m, row, rrow)]
    if refused:                                     # once for the machine, not once a slot
        findings.append(Finding("no-productivity", recipe, f"{recipe} in a {machine} takes "
                                f"no productivity, so it gets no {', '.join(dict.fromkeys(refused))}",
                                warning=True))
    plain = _quality.machine_speed(machine, row["crafting_speed"])
    w = _work.machine_work(machine, recipe, modules=want, beacons=beacons)
    return w.speed / plain, w.productivity


def material_cost(basket, **options):
    """Continuous batch equivalents, sharing coproducts. Raw inputs and machine-seconds."""
    return _expand(dict(sorted(basket.items())), "", 0, **options)


def ratio(item: str, rate: float, *, machines=None, modules=None, beacons=None, recipes=None,
          raw=(), mining_productivity: int = 0, catalog=None) -> Ratio:
    """The machines and raw inputs ``rate`` items per second of ``item`` takes.

    ``machines``: {recipe category or recipe: machine name}; ``modules``: {machine or recipe:
    (module names)}, or one module name or a tuple for every crafter; ``beacons``: {machine or
    recipe: (count, modules)}, or one such pair for every crafter with slots: how many beacons
    reach each machine and what each holds, ``(8, "speed-module-3")``, a third entry naming the
    beacon (``"beacon@rare"``); ``recipes``: {item: recipe} where an item has several; ``raw``: items to treat as raw inputs;
    ``mining_productivity``: the research level (+10% a level) of drills.
    """
    return _expand({item: rate}, item, rate, machines=machines, modules=modules,
                   beacons=beacons, recipes=recipes, raw=raw, mining_productivity=mining_productivity, catalog=catalog)


def _expand(targets, item, rate, *, machines=None, modules=None, beacons=None, recipes=None,
            raw=(), mining_productivity=0, catalog=None):
    for amount in targets.values():
        if not 0 < amount < math.inf:
            raise Misuse(f"a rate is above 0, got {amount!r}")
    if mining_productivity < 0:
        raise Misuse(f"mining_productivity is a research level, 0 or more, got "
                     f"{mining_productivity}")
    cat = catalog or _catalog.Catalog.load()
    machines, recipes, raw = dict(machines or {}), dict(recipes or {}), set(raw)
    for key, spec in (beacons.items() if isinstance(beacons, dict) else ((None, beacons),)):
        if key is not None and not cat.has_recipe(key) and not cat.has_entity(key):
            raise Misuse(f"beacons for {key}: no machine or recipe of that name")
        _beacons(spec)
    findings: list = []
    all_recipes = list(cat.recipes())
    known = {"crude-oil", "water", "steam", *_facts.solid_resources()}
    for rec in all_recipes:
        for row in list(rec.get("ingredients") or ()) + list(rec.get("products") or ()):
            known.add(row["name"])
    for x in [*targets, *recipes, *sorted(raw)]:
        if x not in known:
            raise Misuse(f"no item {x}")
    for x, r in recipes.items():
        if not cat.has_recipe(r) or x not in _net(*cat.recipe_rates(r, 1.0))[1]:
            raise Misuse(f"recipe {r} does not make {x}")

    # the crafters, read once a call: what facts.crafts reads for each (name, recipe) pair
    crafters = [(n, frozenset(r["crafting_categories"]))
                for n, r in _facts.load()["entities"].items()
                if r.get("crafting_categories") and cat.has_entity(n)]

    def machine_for(rec):
        name, category = rec["name"], rec.get("category")
        if name in machines:
            return machines[name]
        if category in machines:
            return machines[category]
        want = set(_facts.recipe_categories(name)) | ({category} if category else set())
        cands = [n for n, cats in crafters if want & cats]
        if not cands:
            return None
        for p in PREFER:
            if p in cands:
                return p
        return sorted(cands)[0]

    makers: dict = {}
    for rec in all_recipes:
        n = rec["name"]
        if (n.startswith("empty-") and n.endswith("-barrel")) or \
                str(rec.get("category", "")).startswith("recycling"):
            continue
        if machine_for(rec) is None:
            continue
        for x in _net(*cat.recipe_rates(n, 1.0))[1]:
            makers.setdefault(x, []).append(n)

    solid = _facts.solid_resources()
    drill_mines = {x for x in solid if _facts.mines(DRILL, x)}

    def choose(x):
        if x in raw:
            return None
        if x in recipes:
            return recipes[x]
        if x in drill_mines or x in FLUIDS_RAW:
            return None
        found = makers.get(x, [])
        if x in found:
            return x
        if OIL.get(x) in found:
            return OIL[x]
        if len(found) > 1:
            findings.append(Finding("several-recipes", x, f"{x} is planned with {found[0]}; "
                                    f"{', '.join(found[1:])} make it too", warning=True,
                                    advice=f"recipes={{'{x}': NAME}}"))
        return found[0] if found else None

    fuel_w, fuel_j = _catalog.FUEL_USE_W, _catalog.FUEL_VALUE_J

    def step_of(recipe):
        rec = cat.recipe(recipe)
        machine = machine_for(rec)
        fluid = any(r.get("type") == "fluid" for r in
                    list(rec.get("ingredients") or ()) + list(rec.get("products") or ()))
        if fluid and not cat.has_fluid_boxes(machine):
            fix = next((p for p in PREFER if _facts.crafts(p, recipe, rec.get("category"))
                        and cat.has_fluid_boxes(p)), None)
            if fix and fix != machine:
                findings.append(Finding("fluid-machine", recipe, f"{machine} takes no fluid, so "
                                        f"{recipe} is planned on {fix}", warning=True))
                machine = fix
        spd = _quality.machine_speed(machine, cat.entity(machine).get("crafting_speed"))
        needs, makes = cat.recipe_rates(recipe, spd)
        mods, near = (x.get(recipe) or x.get(machine) if isinstance(x, dict) else x
                      for x in (modules, beacons))
        if near and not isinstance(beacons, dict) \
                and not _facts.entity(_quality.base(machine)).get("module_slots"):
            near = None                             # beacons for every machine that has slots
        sp, prod = _apply_modules(machine, recipe, _modules(mods), _beacons(near), findings)
        more = cat.bonus_rates(recipe, spd)
        needs = {k: v * sp for k, v in needs.items()}
        makes = {k: sp * (v + prod * more.get(k, 0.0)) for k, v in makes.items()}
        needs, makes = _net(needs, makes)
        fuel = fuel_w[machine] / fuel_j[FUEL] if machine in fuel_w else 0.0
        return _Step(recipe, machine, makes, needs, fuel)

    choice, steps, seen = {}, {}, []

    def visit(x, path):
        if x in path:
            raise Misuse("the recipes loop: " + " -> ".join(path[path.index(x):] + [x])
                         + " (name one of them in raw)")
        if x in choice:
            return
        seen.append(x)
        r = choice[x] = choose(x)
        if r is None:
            return
        if r not in steps:
            steps[r] = step_of(r)
        steps[r].items.append(x)
        for y in list(steps[r].needs) + ([FUEL] if steps[r].fuel else []):
            visit(y, path + [x])

    for target in targets:
        visit(target, [])

    # consumers before producers: the longest path from the target's recipe
    order: list = []
    if steps:
        supply = {r: [] for r in steps}
        for r, st in steps.items():
            for y in list(st.needs) + ([FUEL] if st.fuel else []):
                s = choice.get(y)
                if s is not None and s not in supply[r]:
                    supply[r].append(s)
        post, done = [], set()

        def walk(r):
            done.add(r)
            for s in supply[r]:
                if s not in done:
                    walk(s)
            post.append(r)
        for top in steps:
            if top not in done:
                walk(top)
        for r in reversed(post):
            for s in supply[r]:
                steps[s].depth = max(steps[s].depth, steps[r].depth + 1)
        first = {}
        for i, x in enumerate(seen):
            if choice[x] is not None:
                first.setdefault(choice[x], i)
        order = sorted(steps.values(), key=lambda st: (st.depth, first[st.recipe]))

    demand = {x: float(n) for x, n in targets.items()}
    for st in order:
        st.count = max(demand[x] / st.makes[x] for x in st.items)
        for y, each in st.needs.items():
            demand[y] = demand.get(y, 0.0) + st.count * each
        if st.fuel:
            demand[FUEL] = demand.get(FUEL, 0.0) + st.count * st.fuel

    rows = []
    for st in order:
        bind = sorted(st.items, key=lambda x: -demand[x] / st.makes[x])
        rows.append(RatioRow(bind[0], st.recipe, st.machine, st.count, demand[bind[0]],
                             tuple(bind[1:])))

    raws, drills = [], []
    mining = 1.0 + 0.1 * mining_productivity
    for x in seen:
        if choice[x] is not None:
            continue
        raws.append((x, demand.get(x, 0.0)))
        if x in raw:
            continue
        if x in drill_mines:
            each = float(cat.entity(DRILL)["mining_speed"]) / solid[x] * mining
            drills.append(RatioRow(x, "", DRILL, demand[x] / each, demand[x]))
        elif x == "steam":
            per = _catalog.STEAM_PER_S.get("boiler")
            if per:
                drills.append(RatioRow(x, "", "boiler", demand[x] / per, demand[x]))
        elif x in FLUIDS_RAW:
            findings.append(Finding(
                "no-rate", x, f"{x}: the game's data here has no rate for what one "
                f"{'pumpjack' if x == 'crude-oil' else 'offshore pump'} gives, so the input is "
                "listed with its rate and no machine count", warning=True))
        else:
            findings.append(Finding("raw", x, f"{x}: no recipe or drill makes it here; it is a "
                                    "raw input", warning=True))
    lines = tuple(
        f"{r.item}: {r.rate:.3f}/s, {r.count:.2f} x {r.machine}"
        + (f" ({r.recipe})" if r.recipe else "") for r in (*rows, *drills))
    return Ratio(item=item, rate=float(rate), rows=tuple(rows) + tuple(drills),
                 raw=tuple(raws), findings=tuple(findings), lines=lines)


# TEST: K24 every machine is counted at full speed (A2)

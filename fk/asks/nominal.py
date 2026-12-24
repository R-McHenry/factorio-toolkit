"""What a machine needs and makes at nominal speed (A2, M20).

Nominal speed is the machine's full speed with its modules and beacons, times ``duty=`` where
the player wrote one. The machine is an entity of a Literal: its recipe, its modules and the
beacons that reach it are read from the design's layout and the game's data.

The attributes read off an entity (plain strings, as the layout text has them):

- ``recipe``: the recipe, ``name`` or ``name@quality`` (a crafter, a furnace, a silo);
- ``quality``: the entity's own quality (its crafting or mining speed);
- ``modules``: the modules in its slots, ``a|b|c`` (a comma or a space parts them too), each
  ``name`` or ``name@quality``; the blueprint form ``items`` (a JSON list of module requests) is
  read where ``modules`` is absent;
- ``fuel``: what a burner (a furnace, a drill, a boiler, a reactor) burns: one fuel, or a set
  name or a list for a burner on mixed fuel (N12), which owes no fuel rate (N10);
- ``resource``: what a mining drill mines (the toolkit hands the ground over as data, so the
  drill does not read it, Z1); ``yield`` (percent) or ``rate`` (per second) for a fluid well.
"""
from __future__ import annotations

import json
import math
import re

from ..facts import facts as _facts
from ..facts import quality as _quality
from ..facts import rates as _rates
from ..facts import sets as _sets
from ..facts.catalog import REACTOR_FUEL_S, STEAM_PER_S, HEAT_W

__all__ = ["machine_rates", "machine_sides", "beacon_effect", "port_rate", "is_machine", "fuel_entries",
           "fuel_items", "burner_fuels"]

#: the entity types that have a rate of their own
_MACHINE_KINDS = frozenset({"assembling-machine", "furnace", "lab", "boiler", "generator",
                            "offshore-pump", "mining-drill", "rocket-silo", "reactor"})
_FLOOR = 0.2            # the game's lowest speed and consumption factor
_EPS = 1e-9


# -- what an entity is ---------------------------------------------------------------------------

def _kind(catalog, name) -> str:
    name = _quality.base(name)
    return catalog.kind(name) if catalog.has_entity(name) else ""


def is_machine(name: str, catalog) -> bool:
    """A prototype that has a rate of its own: it crafts, smelts, mines, pumps, boils or burns
    (A2). Belts, inserters, chests, poles, pipes and beacons do not."""
    return _kind(catalog, name) in _MACHINE_KINDS


def _words(text) -> list:
    return [w for w in re.split(r"[|,\s]+", str(text or "")) if w]


def _modules(entity) -> list:
    """The modules an entity holds, in slot order: its ``modules`` attribute, else the module
    requests of its blueprint ``items``."""
    text = entity.attr("modules")
    if text is not None:
        return _words(text)
    raw = entity.attr("items")
    if not raw:
        return []
    try:
        got = json.loads(raw)
    except (TypeError, ValueError):
        return []
    out = []
    for req in got if isinstance(got, list) else ():
        if not isinstance(req, dict):
            continue
        ident = req.get("id")
        name = ident.get("name") if isinstance(ident, dict) else ident
        if not name:
            continue
        q = ident.get("quality") if isinstance(ident, dict) else None
        slots = ((req.get("items") or {}).get("in_inventory")) or ()
        out.extend([_quality.key(name, q)] * max(1, len(slots)))
    return out


def _fits(effects, allowed) -> bool:
    """A module goes in where every effect it raises (above 0) is one the thing takes."""
    if allowed is None:
        return True
    return all(v <= 0 or k in allowed for k, v in effects.items())


def _slotted(mods, row, recipe_effects=None) -> list:
    """The effects of the modules that go into a machine's slots, in order: as many as it has
    slots, each one the machine (and its recipe) takes."""
    slots = int(row.get("module_slots") or 0)
    allowed = row.get("allowed_effects")
    allowed = None if allowed is None else set(allowed)
    if allowed is not None and recipe_effects is not None:
        allowed &= set(recipe_effects)
    out = []
    for m in mods:
        if len(out) >= slots:
            break
        eff = _quality.module_effects(m)
        if eff and _fits(eff, allowed):
            out.append(eff)
    return out


# -- beacons -------------------------------------------------------------------------------------

def _profile(n: int) -> float:
    """What n beacons on one machine share: the game's 1/sqrt(n)."""
    return 1.0 / math.sqrt(n) if n > 0 else 0.0


def beacon_effect(layout, entity, catalog) -> dict:
    """The speed, productivity, consumption and quality the layout's beacons give an entity
    (Q4, Q9): every beacon whose effect area reaches one of its cells, each at its distribution
    effectivity times the effects of the modules it holds, the sum shared as 1/sqrt(count)."""
    from ..covers import areas as _areas
    total: dict = {}
    n = 0
    for b in layout.entities.values():
        if b is entity or not _areas.is_beacon(catalog, _quality.base(b.name)):
            continue
        if not _areas.in_effect(layout, entity, b, catalog):
            continue
        n += 1
        row = _facts.entity(_quality.base(b.name)) or {}
        eff = float(row.get("distribution_effectivity") or 1.0)
        for e in _slotted(_modules(b), row):
            for k, v in e.items():
                total[k] = total.get(k, 0.0) + eff * v
    p = _profile(n)
    return {k: v * p for k, v in total.items()}
    # TEST: Q4 a machine in two beacons' areas gets the sum of their modules over sqrt(2)


# -- rates ---------------------------------------------------------------------------------------

def _scaled(d: dict, f: float) -> dict:
    return {k: v * f for k, v in d.items()}


def _add(out: dict, k, v):
    if v:
        out[k] = out.get(k, 0.0) + v


def _fuel_use(name, row, fuel, factor) -> float:
    """Items per second of ``fuel`` a burner ``name`` burns at full power, times ``factor``:
    its energy use over its burner's effectivity and the fuel's value. A thing that is no fuel,
    or a fuel of a category the burner does not take, is an error and never a silent zero."""
    # TEST: A2 a stone furnace on coal burns 0.0225/s; a fuel of the wrong category raises
    fuels = _facts.load()["fuels"]
    takes = tuple(row.get("fuel_categories") or ())
    if not fuel:
        # which fuel a burner burns is the player's choice in the game: never picked silently
        fits = sorted(n for n, r in fuels.items() if not takes or r.get("category") in takes)
        raise ValueError(f"{name} burns fuel and none is given: write fuel= one of "
                         + ", ".join(fits))
    f = fuels.get(fuel)
    if f is None:
        raise ValueError(f"{name} fuel={fuel}: {fuel} is not a fuel")
    if takes and f.get("category") not in takes:
        raise ValueError(f"{name} fuel={fuel}: {name} burns {', '.join(takes)} fuel, "
                         f"{fuel} is {f.get('category')}")
    eff = float(row.get("effectivity") or 1.0)
    return float(_facts.energy_w(name)) * factor / (eff * float(f["fuel_value_j"]))


def fuel_entries(fuel) -> tuple:
    """An entity's ``fuel`` as written -> its entries: () for none, one item, a set name
    (``fuel``, ``fuel chemical``, N12), or a list (``[coal, wood]``) of those."""
    text = str(fuel or "").strip()
    if text in ("", "[]", "None"):
        return ()
    if text[:1] == "[":
        parts = [p.strip().strip("'\"") for p in text.strip("[]").split(",")]
        return tuple(p for p in parts if p)
    return (text,)


def _check_fuels(name, row, entries):
    """Every entry of a mixed fuel is a fuel the burner takes, or a set name that includes one."""
    takes = tuple(row.get("fuel_categories") or ())
    for e in entries:
        if _sets.is_set(e):
            try:
                _sets.parse(e)
            except ValueError as err:
                raise ValueError(f"{name} fuel={e}: {err}") from None
            if not any(_sets.covers(e, f) for f in burner_fuels(name, row)):
                raise ValueError(f"{name} fuel={e}: it includes no fuel {name} burns "
                                 f"({', '.join(takes)})")
        else:
            _fuel_use(name, row, e, 1.0)                # raises for a thing that is no fuel


def burner_fuels(name, row=None) -> tuple:
    """The fuels a burner ``name`` takes, by its fuel categories (from the facts)."""
    row = row if row is not None else (_facts.entity(_quality.base(name)) or {})
    takes = tuple(row.get("fuel_categories") or ())
    return tuple(sorted(f for f, c in _sets.fuels_of().items() if not takes or c in takes))


def fuel_items(entity, catalog) -> tuple:
    """What a burner on mixed fuel takes as fuel, as written for its port (N12, N13): each
    entry of its ``fuel``, a bare ``fuel`` narrowed to ``fuel CATEGORY`` where the burner
    takes one category. () for a burner on one fuel (its rate names it) and for no burner."""
    name = _quality.base(entity.name)
    row = _facts.entity(name) or {}
    if not row.get("burner") or _kind(catalog, name) == "reactor":
        return ()
    entries = fuel_entries(entity.attr("fuel"))
    if len(entries) == 1 and not _sets.is_set(entries[0]):
        return ()
    takes = tuple(row.get("fuel_categories") or ())
    out = []
    for e in entries:
        if _sets.is_set(e) and len(takes) == 1:
            word, cat, quals = _sets.parse(e)
            if word == "fuel" and cat is None:
                q = "" if quals is None else "@" + (quals[0] if len(quals) == 1
                                                    else f"{quals[0]}..{quals[-1]}")
                e = f"fuel {takes[0]}{q}"
        out.append(e)
    return tuple(out)


def _roll(makes: dict, effect: float, catalog) -> dict:
    """``makes`` with each item rolled up by a quality ``effect`` (fluids stay)."""
    if effect <= 0:
        return makes
    out = {}
    for k, r in makes.items():
        name, q = _quality.split(k)
        if catalog.is_fluid(name):
            _add(out, k, r)
            continue
        for q2, p in _quality.roll(q, effect).items():
            _add(out, _quality.key(name, q2), r * p)
    return out


def machine_rates(layout, entity, catalog, duty: float | None = None) -> dict:
    """{item: items per second}, negative for what the machine takes and positive for what it
    makes, at nominal speed (A2); an item it both takes and makes is the difference
    (``machine_sides`` has each). A machine with no recipe gives {}."""
    takes, makes = machine_sides(layout, entity, catalog, duty)
    out = {k: -v for k, v in takes.items()}
    for k, v in makes.items():
        _add(out, k, v)
    return {k: v for k, v in out.items() if abs(v) > _EPS}


def machine_sides(layout, entity, catalog, duty: float | None = None) -> tuple:
    """({item: what the machine takes a second}, {item: what it makes a second}) at nominal speed
    (A2). An item on both sides (the uranium-235 of kovarex enrichment) has its whole figure on
    each: that is what the hands and pipes there carry. A machine with no recipe gives ({}, {})."""
    # TEST: A2 tests/test_asks_both_sides.py an item taken and made has each side's figure
    name = _quality.base(entity.name)
    kind = _kind(catalog, name)
    if kind not in _MACHINE_KINDS or not catalog.has_entity(name):
        return {}, {}
    row = _facts.entity(name) or {}
    cat_row = catalog.entity(name)
    key = _quality.key(name, entity.attr("quality"))
    recipe = entity.attr("recipe")
    fuel = entity.attr("fuel")
    if fuel in ("", "[]"):                          # a parameter left empty: not given
        fuel = None

    # what is made and taken at full speed, before modules
    if kind in ("assembling-machine", "furnace", "rocket-silo"):
        if not recipe:
            return {}, {}
        rname, rq = _quality.split(recipe)
        if not catalog.has_recipe(rname):
            return {}, {}
        speed = _quality.machine_speed(key, cat_row.get("crafting_speed"))
        if speed is None:
            return {}, {}
        takes, makes = catalog.recipe_rates(recipe, speed)
        rrow = _facts.load()["recipes"].get(rname) or {}
        recipe_effects = rrow.get("effects")
        productive = recipe_effects is None or "productivity" in recipe_effects
        cap = rrow.get("max_productivity")
        wet = {}
        mining = False
    elif kind == "mining-drill":
        resource = entity.attr("resource")
        speed = _quality.machine_speed(key, cat_row.get("mining_speed"))
        takes, makes, wet = {}, {}, {}
        recipe_effects, productive, cap, mining = None, True, None, True
        if speed is None:
            return {}, {}
        if resource:
            t = _facts.mining_time(resource)
            if t:
                per = speed / t
                if resource == "crude-oil" or (_facts.load()["resources"].get(resource) or {}
                                              ).get("fluid_results"):
                    # a well gives 10 a cycle at 100% yield
                    rate = entity.attr("rate")
                    if rate is not None:
                        makes[resource] = float(rate)
                        per = None
                    else:
                        y = entity.attr("yield")
                        makes[resource] = per * 10.0 * (float(y) / 100.0) if y else 0.0
                else:
                    makes[resource] = per
                acid = _facts.required_fluid(resource)
                if acid is not None and per is not None:
                    takes[acid[0]] = per * acid[1]
    elif kind == "offshore-pump":
        rate = entity.attr("rate")
        if rate is None:
            try:
                rate = _rates.pump_rate(name)
            except NotImplementedError:
                return {}, {}
        takes, makes = {}, {"water": float(rate)}
        recipe_effects, productive, cap, mining, speed, wet = None, False, None, False, 1.0, {}
    elif kind == "boiler":
        if cat_row.get("energy_source") == "heat" or name == "heat-exchanger":
            steam = STEAM_PER_S.get(name, 0.0)
            takes, makes = {"heat": HEAT_W.get(name, 0.0) / 1e6, "water": steam}, {"steam": steam}
        else:
            steam = STEAM_PER_S.get(name, STEAM_PER_S.get("boiler", 0.0))
            takes, makes = {"water": steam}, {"steam": steam}
        recipe_effects, productive, cap, mining, speed, wet = None, False, None, False, 1.0, {}
    elif kind == "generator":
        steam = STEAM_PER_S.get(name) or float(row.get("fluid_per_s") or 0.0)
        takes, makes = {"steam": steam}, {}
        recipe_effects, productive, cap, mining, speed, wet = None, False, None, False, 1.0, {}
    elif kind == "reactor":
        heat = float(HEAT_W.get(name) or _facts.energy_w(name)) / 1e6
        takes, makes = {}, {"heat": heat}
        if fuel in REACTOR_FUEL_S:
            takes[fuel] = 1.0 / REACTOR_FUEL_S[fuel]
            burnt = (_facts.load()["fuels"].get(fuel) or {}).get("burnt_result")
            if burnt:
                makes[burnt] = 1.0 / REACTOR_FUEL_S[fuel]
            fuel = None                                 # counted
        recipe_effects, productive, cap, mining, speed, wet = None, False, None, False, 1.0, {}
    else:                                               # a lab: its packs depend on the research
        return {}, {}

    # modules and beacons (A2)
    effects = _slotted(_modules(entity), row, recipe_effects)
    beacons = beacon_effect(layout, entity, catalog) if row.get("module_slots") else {}
    mod = {}
    for e in effects:
        for k, v in e.items():
            mod[k] = mod.get(k, 0.0) + v
    spd = max(_FLOOR, 1.0 + mod.get("speed", 0.0) + beacons.get("speed", 0.0))
    prod = mod.get("productivity", 0.0) + beacons.get("productivity", 0.0)
    prod += float((row.get("base_effect") or {}).get("productivity") or 0.0)
    if not productive:
        prod = 0.0
    elif cap is not None:
        prod = min(prod, float(cap))
    prod = max(0.0, prod)
    cons = max(_FLOOR, 1.0 + mod.get("consumption", 0.0) + beacons.get("consumption", 0.0))
    qeff = mod.get("quality", 0.0) + beacons.get("quality", 0.0)
    if "quality" not in (row.get("allowed_effects") or ("quality",)) or (
            recipe_effects is not None and "quality" not in recipe_effects):
        qeff = 0.0

    scalable = kind in ("assembling-machine", "furnace", "rocket-silo", "mining-drill")
    takes = _scaled(takes, spd) if scalable else takes
    makes = _scaled(makes, spd * (1.0 + prod)) if scalable else makes
    if qeff > 0 and scalable and not mining:
        makes = _roll(makes, qeff, catalog)

    # what a burner burns
    if row.get("burner") and kind != "reactor":
        # one fuel: energy use over its fuel value. A set name or a list (`fuel=fuel`,
        # `fuel=[coal, wood]`) is a burner on mixed fuel: a consumer of those items on a sushi
        # net, which owes joining only (N10, N12), so no fuel rate is asked of it
        # TEST: N10 a stone furnace on `fuel` asks its ore and no fuel rate; on `coal` 0.0225/s
        entries = fuel_entries(fuel)
        if len(entries) == 1 and not _sets.is_set(entries[0]):
            takes = dict(takes)
            _add(takes, entries[0], _fuel_use(name, row, entries[0], cons))
        elif not entries:
            _fuel_use(name, row, None, cons)            # raises, listing the options
        else:
            _check_fuels(name, row, entries)

    if duty is not None:
        takes, makes = _scaled(takes, float(duty)), _scaled(makes, float(duty))
    return ({k: v for k, v in takes.items() if abs(v) > _EPS},
            {k: v for k, v in makes.items() if abs(v) > _EPS})
    # TEST: A2 full speed with modules and beacons, times duty


def port_rate(design, port, catalog) -> float | None:
    """A port's own figure where it stands on a machine (M20): the machine's rate of the port's
    items. None where it stands on no machine."""
    if not port.machine:
        return None
    entity = design.layout.entities.get(port.machine)
    if entity is None:
        return None
    takes, makes = machine_sides(design.layout, entity, catalog)
    rates = takes if port.way == "in" else makes
    names = [i for lane in port.items
             for i in (lane if isinstance(lane, (tuple, list, set, frozenset)) else (lane,))]
    total = 0.0
    for k, v in rates.items():
        if _sets.covers_any(names, k, catalog):         # M35: by name and quality (N13)
            total += abs(v)
    return total
    # TEST: M20 a port on a machine carries the machine's rate of its items
    # TEST: M35 a port listing iron-plate does not count a machine's iron-plate@rare

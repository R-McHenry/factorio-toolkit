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
- ``fuel``: what a burner (a furnace, a drill, a boiler, a reactor) burns;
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
from ..facts.catalog import REACTOR_FUEL_S, STEAM_PER_S, HEAT_W

__all__ = ["machine_rates", "beacon_effect", "port_rate", "is_machine"]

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
    makes, at nominal speed (A2). A machine with no recipe gives {}."""
    name = _quality.base(entity.name)
    kind = _kind(catalog, name)
    if kind not in _MACHINE_KINDS or not catalog.has_entity(name):
        return {}
    row = _facts.entity(name) or {}
    cat_row = catalog.entity(name)
    key = _quality.key(name, entity.attr("quality"))
    recipe = entity.attr("recipe")
    fuel = entity.attr("fuel")
    if fuel in ("", "[]"):                          # a parameter left empty: not given
        fuel = None
    out: dict = {}

    # what is made and taken at full speed, before modules
    if kind in ("assembling-machine", "furnace", "rocket-silo"):
        if not recipe:
            return {}
        rname, rq = _quality.split(recipe)
        if not catalog.has_recipe(rname):
            return {}
        speed = _quality.machine_speed(key, cat_row.get("crafting_speed"))
        if speed is None:
            return {}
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
            return {}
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
                return {}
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
        return {}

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

    for k, v in takes.items():
        _add(out, k, -v)
    for k, v in makes.items():
        _add(out, k, v)
    # what a burner burns
    if row.get("burner") and kind != "reactor":
        # ``fuel`` is one item or a list ([coal,wood]): the burner takes whichever arrives, so
        # its one energy need is shared evenly among the listed fuels (each asked at its own
        # full rate over the count). NOTES.md, proposal 12.
        # TEST: A2 a stone furnace on [coal,wood] asks 0.01125 coal/s and 0.0225 wood/s
        many = [f for f in str(fuel or "").strip("[]").split(",") if f.strip()]
        for f in many or [None]:
            _add(out, f and f.strip(), -_fuel_use(name, row, f and f.strip(), cons) / max(1, len(many)))

    if duty is not None:
        out = _scaled(out, float(duty))
    return {k: v for k, v in out.items() if abs(v) > _EPS}
    # TEST: A2 full speed with modules and beacons, times duty


def port_rate(design, port, catalog) -> float | None:
    """A port's own figure where it stands on a machine (M20): the machine's rate of the port's
    items. None where it stands on no machine."""
    if not port.machine:
        return None
    entity = design.layout.entities.get(port.machine)
    if entity is None:
        return None
    rates = machine_rates(design.layout, entity, catalog)
    names = {_quality.base(i) for lane in port.items
             for i in (lane if isinstance(lane, (tuple, list, set, frozenset)) else (lane,))}
    total = 0.0
    for k, v in rates.items():
        if k in names or _quality.base(k) in names:
            total += abs(v)
    return total
    # TEST: M20 a port on a machine carries the machine's rate of its items

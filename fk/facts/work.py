"""What modules and beacons make of a machine (A2): the one place that adds them up.

``machine_work`` gives the speed, productivity, energy use and quality chance of one machine on
one recipe with the modules in its slots and the beacons that reach it. The asks, the ratio
calculator, the power budget and a script all take these figures from here.

The rules, measured on 2.1.28 (``tools/measure_work.py`` builds random machines with random
qualities, modules and beacons in a game and keeps what the game says of them; the tests hold
this file to that record):

- A bonus is the sum of the machine's own (``base_effect``: a foundry's +50% productivity), its
  modules' and its beacons'. Nothing is rounded.
- A beacon gives its modules' effects times its strength: ``distribution_effectivity``, and
  ``effectivity_per_quality_level`` more for each level of its own quality (1.5 to 2.5).
- The sum over the beacons is shared: with n beacons in reach each keeps ``profile[n]`` (about
  1/sqrt(n), the game's own table). A beacon with no module in it counts among the n; so does one
  of another quality. Where ``beacon_counter`` says ``same_type``, kinds of beacon are shared
  apart from each other.
- Beacons pass on a speed module's quality penalty, though a quality module goes in none.
- Speed and energy use never fall below a fifth.
- A machine's own productivity counts on every recipe, also on one that takes no productivity
  module. The whole of it stops at the recipe's ``max_productivity`` (+300%).
- Productivity adds nothing to what a recipe gives back of its own ingredients
  (``ignored_by_productivity``: 40 of kovarex's 41 U-235).
- A better machine crafts faster and draws no more. A better mining drill mines no faster (it
  uses up less ore), and quality modules work in it.
"""
from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass

from . import facts as _facts
from . import quality as _quality

__all__ = ["Work", "machine_work", "beacon_strength", "beacon_share", "beacon_sum", "takes_module",
           "slotted", "FLOOR"]

FLOOR = 0.2             # the game's lowest speed and consumption factor
KEYS = ("speed", "productivity", "consumption", "quality")


@dataclass(frozen=True)
class Work:
    """One machine at full work (``machine_work``)."""
    machine: str                    # its key: the name, ``@quality`` where it is not normal
    recipe: str | None
    speed: float                    # crafting speed (a drill's mining speed, a lab's research speed)
    productivity: float             # 0.5 is half as much again for the same ingredients
    consumption: float              # the factor on its energy use, 0.2 at least
    quality: float                  # the chance that a product comes out better
    power_w: float                  # W it draws from the grid at work, its drain in; 0 for a burner
    fuel_w: float                   # W it burns; 0 for an electric machine
    crafts: float | None = None     # crafts a second (None without a recipe)


# -- which modules go in ----------------------------------------------------------------------------

def takes_module(module, *rows) -> bool:
    """Whether a module goes into a thing: every effect it raises is one each of ``rows`` (the
    facts of the machine, the recipe or the beacon) allows, and its category is one they take. A
    row that says nothing allows all."""
    effects = _quality.module_effects(module)
    if not effects:
        return False
    category = ((_facts.load().get("modules") or {}).get(_quality.base(module)) or {}).get("category")
    for row in rows:
        allowed = row.get("allowed_effects", row.get("effects"))
        if allowed is not None and any(v > 0 and k not in allowed for k, v in effects.items()):
            return False
        kinds = row.get("allowed_module_categories")
        if kinds and category not in kinds:
            return False
    return True


def slotted(modules, row, recipe_row=None) -> list:
    """The effects of the modules that go into a machine's slots, in order: as many as it has
    slots, each one the machine and its recipe take."""
    slots = int(row.get("module_slots") or 0)
    rows = (row,) if recipe_row is None else (row, recipe_row)
    out = []
    for m in modules:
        if len(out) >= slots:
            break
        if takes_module(m, *rows):
            out.append(_quality.module_effects(m))
    return out


# -- beacons ----------------------------------------------------------------------------------------

def beacon_strength(beacon="beacon") -> float:
    """What a beacon multiplies its modules' effects by, at its quality (``beacon@rare``)."""
    name, q = _quality.split(beacon)
    row = _facts.entity(name)
    return (float(row.get("distribution_effectivity") or 1.0)
            + float(row.get("effectivity_per_quality_level") or 0.0) * _quality.level(q))


def beacon_share(n: int, beacon="beacon") -> float:
    """What each of ``n`` beacons on one machine keeps of its strength: the game's own table,
    about 1/sqrt(n)."""
    if n <= 0:
        return 0.0
    table = _facts.entity(_quality.base(beacon)).get("profile")
    if not table:                           # a data set read before the table was
        return 1.0 / math.sqrt(n)
    return float(table[min(int(n), len(table)) - 1])


def beacon_sum(beacons) -> dict:
    """{effect: value} of the beacons that reach one machine: ``beacons`` is ``(beacon, modules)``
    for each, the beacon as a key with its quality, the modules in its slots."""
    beacons = [(b, tuple(mods or ())) for b, mods in beacons]
    kinds = Counter(_quality.base(b) for b, _ in beacons)
    total: dict = {}
    for b, mods in beacons:
        row = _facts.entity(_quality.base(b))
        n = kinds[_quality.base(b)] if row.get("beacon_counter", "same_type") == "same_type" \
            else len(beacons)
        f = beacon_strength(b) * beacon_share(n, b)
        for e in slotted(mods, row):
            for k, v in e.items():
                total[k] = total.get(k, 0.0) + f * v
    return total


# -- the machine ------------------------------------------------------------------------------------

def machine_work(machine, recipe=None, *, modules=(), beacons=(), research=0.0, reach=None,
                 catalog=None) -> Work:
    """What ``machine`` (a key: ``foundry``, ``assembling-machine-3@rare``) works at on ``recipe``.

    ``modules``: the modules in its slots, each a key (``speed-module-3@epic``); those past its
    slots or that it or the recipe does not take count for nothing. ``beacons``: ``(beacon,
    modules)`` for every beacon that reaches it, ``("beacon@rare", ["speed-module", "speed-module"])``.
    ``research``: the productivity research adds (0.1 a level: a recipe's own, or the drills').
    ``reach``: what the beacons give, already summed (``beacon_sum``), in the place of ``beacons``."""
    from .catalog import Catalog                        # it imports the facts too
    name, q = _quality.split(machine)
    row = _facts.entity(name)
    cat = catalog or Catalog.shared()
    if not row and not cat.has_entity(name):
        raise KeyError(f"no machine {name} in the data set")
    rname = _quality.base(recipe) if recipe else None
    rrow = (_facts.load()["recipes"].get(rname) or {}) if rname else None
    add = {k: 0.0 for k in KEYS}
    for part in (row.get("base_effect") or {}, *slotted(modules, row, rrow)):
        for k, v in part.items():
            add[k] = add.get(k, 0.0) + float(v)
    if row.get("module_slots"):                     # the beacons' effect reaches a machine with slots
        for k, v in (reach if reach is not None else beacon_sum(beacons)).items():
            add[k] = add.get(k, 0.0) + v

    base = row.get("crafting_speed") or row.get("mining_speed") or row.get("researching_speed")
    if base is None:
        base = cat.entity(name).get("crafting_speed") or cat.entity(name).get("mining_speed") or 0.0
    speed = _quality.machine_speed(machine, base) * max(FLOOR, 1.0 + add["speed"])
    prod = add["productivity"] + float(research)
    cap = (rrow or {}).get("max_productivity")
    if cap is not None:
        prod = min(prod, float(cap))
    chance = max(0.0, add["quality"])
    if any("quality" not in (allowed or ("quality",)) for allowed in
           (row.get("allowed_effects"), (rrow or {}).get("effects"))):
        chance = 0.0
    use = max(FLOOR, 1.0 + add["consumption"])
    watts = float(row.get("energy_w") or 0.0) * use
    burner = bool(row.get("burner"))
    electric = row.get("energy_source") == "electric"
    seconds = float(cat.recipe(rname)["energy"]) if rname and cat.has_recipe(rname) else None
    return Work(machine=_quality.key(name, q), recipe=recipe, speed=speed,
                productivity=max(0.0, prod), consumption=use, quality=chance,
                power_w=watts + float(row.get("drain_w") or 0.0) if electric else 0.0,
                fuel_w=watts / float(row.get("effectivity") or 1.0) if burner else 0.0,
                crafts=speed / seconds if seconds else None)

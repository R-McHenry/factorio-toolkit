"""fkcore.quality: quality is part of an item's identity (4.1).

An item at another quality is another item: a rare iron plate is not an iron plate. The toolkit's
item key says so. ``iron-plate`` is the normal plate, ``iron-plate@rare`` the rare one, and
``iron-plate@normal`` is written ``iron-plate`` (``canon``). Every dict, set and net in the model
is keyed this way, so a chest that takes ``iron-plate`` takes no ``iron-plate@rare``, a machine
on ``iron-gear-wheel@rare`` needs ``iron-plate@rare``, and a filter on ``iron-plate`` passes the
normal plate only. Only the code that talks to the game splits a key (``split``): a blueprint
filter, a request, a recipe and an entity carry the name and the quality as two fields.

A recipe and an entity take a quality the same way: ``recipe=iron-gear-wheel@rare`` crafts with
rare plates and makes rare gears (before modules roll), ``entity=assembling-machine-3@legendary``
is a legendary assembler (2.5x the crafting speed), ``modules=quality-module-3@epic`` an epic
module (its effect at epic). Fluids have no quality.

The game's rules, read from 2.1.25 (``tools/read_facts.py``, ``facts.json`` ``qualities``):

- **A roll.** A machine whose modules (and beacons) give a quality effect q crafts at the
  recipe's quality i, and each product (one that rolls: ``affected_by_quality``) comes out at
  i with probability 1 - q x next_probability(i); else one tier up, and from there one more
  with the reached tier's chain_probability (0.1), up to the top (legendary takes what is
  left). ``roll`` gives the distribution; it matches the game's ``get_roll_chances`` to the
  last digit (tests).
- **Up only.** Vanilla quality never goes down (``previous_probability`` is 0 on every tier:
  only an entity whose ``quality_limits`` allow a negative effect rolls down), and the total
  effect is never below 0 (a speed module's -2.5% only cancels quality). So the (item, quality)
  graph is a DAG in tier order: the only loops are within one tier (recycling).
- **A roll stops at the force's highest unlocked quality** (measured: with none unlocked,
  ``get_roll_chances`` keeps everything at the input's quality). ``roll(top=)`` caps it.
- **Machine quality** multiplies a crafter's speed (1.3, 1.6, 1.9, 2.5); a mining drill of any
  quality mines at one speed (measured on 2.1.28: a legendary electric drill dug as much in a
  minute as a normal one) and uses up less ore. A module's
  quality multiplies its good effects only (``effects_by_quality``: a legendary quality module 3
  gives 6.25%, its speed penalty stays -5%).
"""
from __future__ import annotations

from . import facts as _facts

__all__ = ["SEP", "NORMAL", "QualityError", "names", "level", "is_quality", "key", "split",
           "base", "quality_of", "canon", "roll", "machine_speed", "module_effects",
           "requalify", "every"]

SEP = "@"
NORMAL = "normal"
#: the tiers when the facts hold none (a pack read before 4.1)
_VANILLA = (("normal", 0), ("uncommon", 1), ("rare", 2), ("epic", 3), ("legendary", 5))


class QualityError(ValueError):
    """Not a quality, or a quality where the game takes none (a fluid)."""


def _table() -> dict:
    rows = _facts.load().get("qualities") or {}
    if rows:
        return rows
    out, names = {}, [n for n, _ in _VANILLA]
    for k, (n, lv) in enumerate(_VANILLA):
        out[n] = {"level": lv, "next": names[k + 1] if k + 1 < len(names) else None,
                  "next_probability": 1 if k + 1 < len(names) else 0,
                  "chain_probability": 0.1 if k + 1 < len(names) else 0,
                  "crafting_machine_speed_multiplier": 1 + 0.3 * lv}
    return out


def names() -> list:
    """The qualities, lowest first (normal, uncommon, rare, epic, legendary)."""
    t = _table()
    return sorted(t, key=lambda n: t[n].get("level", 0))


def level(q) -> int:
    return int(_table()[q or NORMAL].get("level", 0))


def is_quality(word) -> bool:
    return word in _table()


def split(k) -> tuple:
    """``iron-plate@rare`` -> (``iron-plate``, ``rare``); ``iron-plate`` -> (``iron-plate``,
    ``normal``). A key with no quality is normal."""
    name, sep, q = str(k).rpartition(SEP)
    if not sep:
        return str(k), NORMAL
    return name, q


def base(k) -> str:
    """The prototype's name: ``iron-plate@rare`` -> ``iron-plate``."""
    return split(k)[0]


def quality_of(k) -> str:
    return split(k)[1]


def key(name, quality=None) -> str:
    """The item key of ``name`` at ``quality``: normal is the bare name."""
    name = base(name) if SEP in str(name) else str(name)
    if quality in (None, "", NORMAL):
        return name
    if not is_quality(quality):
        raise QualityError(f"{quality} is no quality ({', '.join(names())})")
    return f"{name}{SEP}{quality}"


def canon(k, fluid=None) -> str:
    """``k`` as the model keys it: ``x@normal`` -> ``x``; an unknown quality, or a quality on a
    fluid (``fluid(name)`` says which names are fluids), raises QualityError."""
    name, q = split(k)
    if q != NORMAL and SEP in str(k):
        if not is_quality(q):
            raise QualityError(f"{k}: {q} is no quality ({', '.join(names())})")
        if fluid is not None and fluid(name):
            raise QualityError(f"{k}: a fluid has no quality")
    return key(name, q)


def every(name) -> list:
    """``name`` at every quality, lowest first: what takes any quality of it (a lab's packs)."""
    return [key(base(name), q) for q in names()]


def roll(quality, effect, top=None) -> dict:
    """{quality: probability} of a product crafted at ``quality`` with quality effect ``effect``
    (0.1 is 10%), at most ``top`` (the highest quality the force has unlocked; None: all)."""
    t = _table()
    q = quality or NORMAL
    effect = max(0.0, float(effect or 0.0))
    cap = level(top) if top else None
    out = {}
    nxt = t[q].get("next")
    if effect <= 0 or not nxt or (cap is not None and level(nxt) > cap):
        return {q: 1.0}
    up = min(1.0, effect * float(t[q].get("next_probability", 1)))
    if up < 1.0:
        out[q] = 1.0 - up
    p, cur = up, nxt
    while True:
        after = t[cur].get("next")
        chain = float(t[cur].get("chain_probability") or 0.0)
        if not after or chain <= 0 or (cap is not None and level(after) > cap):
            out[cur] = out.get(cur, 0.0) + p
            break
        out[cur] = out.get(cur, 0.0) + p * (1.0 - chain)
        p *= chain
        cur = after
    return out


def machine_speed(entity, speed=None) -> float | None:
    """The crafting speed of ``entity`` (a key: ``assembling-machine-3@legendary``) as the game
    gives it at its quality (``speed_by_quality``), else ``speed`` (its normal speed, the
    catalog's for a machine the facts lack) x the quality's multiplier. A mining drill's speed is
    the same at every quality."""
    name, q = split(entity)
    row = _facts.entity(name) or {}
    if speed is None:
        speed = row.get("crafting_speed")
    if q == NORMAL or row.get("type") == "mining-drill":
        return None if speed is None else float(speed)
    by = row.get("speed_by_quality") or {}
    if q in by:
        return float(by[q])
    if speed is None:
        return None
    return float(speed) * float(_table()[q].get("crafting_machine_speed_multiplier", 1.0))


def module_effects(module) -> dict:
    """{effect: value} of a module key at its quality (``quality-module-3@legendary``), or {}
    for no module."""
    name, q = split(module)
    row = (_facts.load().get("modules") or {}).get(name)
    if row is None:
        return {}
    by = row.get("effects_by_quality") or {}
    return dict(by.get(q) or row.get("effects") or {})


def requalify(rates, quality, fluid) -> dict:
    """``{name: rate}`` of a recipe at ``quality``: every item keyed at that quality, fluids as
    they are (``fluid(name)``)."""
    out = {}
    for name, r in rates.items():
        k = name if fluid(name) else key(name, quality)
        out[k] = out.get(k, 0.0) + r
    return out

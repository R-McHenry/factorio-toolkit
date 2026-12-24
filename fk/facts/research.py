"""The game's technologies as data (F4) (``research.json`` of the chosen data set, read from the game
by ``tools/read_research.py``): what each needs before it, what it costs, what it unlocks.

A technology is researched one of two ways in 2.1: in labs, ``count`` units each taking
``time`` seconds and one of each ``packs`` amount; or by a trigger (crafting an item, mining an
entity, building one, creating a platform...), which costs no science. :func:`cost` gives either,
as the game states it, for one technology and one level. Adding costs over a technology's
prerequisites, or choosing an order, is a make script's work over :func:`technologies` and
:func:`prerequisites` (V1 of the owner's rule: what a script can do stays in the script).
"""
from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass, field

from . import pack as _pack

__all__ = ["Cost", "Technology", "technologies", "technology", "prerequisites", "cost",
           "unlocked_by"]

_CACHE = {}


@dataclass(frozen=True)
class Cost:
    """What one level of a technology takes. Labs: ``count`` units, ``time`` seconds each,
    ``packs`` {science pack: amount per unit}. A trigger technology: ``trigger`` (the game's
    ``research_trigger``: ``type`` and its item, entity or count), with no count and no packs."""
    technology: str
    level: int = 1
    count: int | None = None
    time: float | None = None
    packs: dict = field(default_factory=dict)
    trigger: dict | None = None

    @property
    def by_trigger(self) -> bool:
        return self.trigger is not None

    def total(self) -> dict:
        """{science pack: amount} for the whole level (``count`` x each pack); {} for a trigger."""
        return {p: a * self.count for p, a in self.packs.items()} if self.count else {}


@dataclass(frozen=True)
class Technology:
    """One technology as the game gives it."""
    name: str
    prerequisites: tuple = ()
    effects: dict = field(default_factory=dict)     # every bonus it gives, by kind (F2)
    unlocks: tuple = ()                             # recipes it enables
    qualities: tuple = ()                           # qualities it unlocks
    recipe_productivity: dict = field(default_factory=dict)     # {recipe: productivity a level adds}
    unit: dict | None = None                        # count, count_formula, time, ingredients
    trigger: dict | None = None
    level: int = 1
    max_level: object = 1                           # an int, or "infinite"
    upgrade: bool = False


def _doc() -> dict:
    p = _pack.path("research.json")
    if p not in _CACHE:
        with open(p, encoding="utf-8") as f:
            _CACHE[p] = json.load(f)
    return _CACHE[p]


def technologies() -> dict:
    """{name: Technology} of every technology the data set holds."""
    out = {}
    for n, r in _doc()["technologies"].items():
        out[n] = Technology(n, tuple(r.get("prerequisites") or ()), dict(r.get("effects") or {}),
                            tuple(r.get("unlocks") or ()), tuple(r.get("qualities") or ()),
                            dict(r.get("recipe_productivity") or {}), r.get("unit"),
                            r.get("trigger"), r.get("level", 1),
                            r.get("max_level", r.get("level", 1)), bool(r.get("upgrade")))
    return out


def technology(name: str) -> Technology:
    """One technology; KeyError naming it when the data set has none of that name."""
    t = technologies().get(name)
    if t is None:
        raise KeyError(f"no technology {name} in the data set")
    return t


def prerequisites(name: str) -> tuple:
    """The technologies ``name`` names directly as prerequisites (not their own)."""
    return technology(name).prerequisites


_FORMULA_OK = re.compile(r"^[0-9L+\-*/^(). ]+$")


def _formula(text: str, level: int) -> int:
    """The game's unit-count formula at a level: numbers, ``L``, + - * / ^ and brackets."""
    if not _FORMULA_OK.match(text):
        raise ValueError(f"a count formula the reader does not know: {text}")
    expr = text.replace("^", "**").replace("L", f"({int(level)})")
    return int(math.floor(eval(expr, {"__builtins__": {}}, {})))   # checked to arithmetic above


def cost(name: str, level: int | None = None) -> Cost:
    """What researching ``name`` takes, at ``level`` (default: its own first level; an
    infinite technology's count is its formula at that level)."""
    t = technology(name)
    lv = int(level) if level is not None else int(t.level)
    if t.trigger is not None:
        return Cost(name, lv, trigger=dict(t.trigger))
    u = t.unit or {}
    count = u.get("count")
    if count is None and u.get("count_formula"):
        count = _formula(u["count_formula"], lv)
    return Cost(name, lv, count, u.get("time"), dict(u.get("ingredients") or {}))
    # TEST: F4 automation costs 10 units of 1 automation-science-pack, 10 s each; steam-power is
    #       a craft-item trigger of 50 iron-plate; mining-productivity-3 at level 4 counts 2000


def unlocked_by(recipe: str) -> tuple:
    """The technologies whose effects enable ``recipe`` (none: it is enabled from the start or
    never by research)."""
    return tuple(sorted(n for n, t in technologies().items() if recipe in t.unlocks))

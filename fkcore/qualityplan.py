"""fkcore.qualityplan: the quality calculator, ``fk quality ITEM RATE`` (4.1).

How many crafters and recyclers, at which quality, and how much input, a rate of an item at a
target quality takes. The loop it plans is the usual one: crafters with quality modules make the
item from its ingredients at one quality; what comes out at the target or above is kept; what
comes out below is recycled (a recycler with quality modules gives back a quarter of the
ingredients, at the product's quality or, rolled, above); those ingredients are crafted again at
their own quality, and so on up. Ingredients that reach the target are crafted with the top
modules (productivity, where the recipe takes it): what they make is kept.

**Solved by tiers, not as one system.** Quality only goes up (``fkcore.quality``: no tier rolls
down in vanilla), so the (item, quality) graph is a DAG in tier order and the only loop is
within one tier (a product recycled at its own quality comes back as ingredients at that
quality). The sweep goes normal -> legendary once: at tier k the crafts are the ingredients that
arrive there over (1 - s), s the share of a craft that comes back at k (a geometric series), and
what they make above k (crafted or recycled) is added to the tiers above. Five passes, exact:
not a system five times the item graph.

The unit is one craft's worth of item ingredients at the input quality; the answer is scaled to
``rate``. Rates are /s. Pure, stdlib only.

Not planned (the report says what it assumed): the ingredients' own quality chains (they come in
at ``--from``), a recipe's byproducts, fluids (they have no quality: each craft takes them fresh),
beacons, power, and the force's research (every quality up to ``--top`` is taken as unlocked: a
roll stops at the highest unlocked one).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from . import facts as _facts
from . import quality as Q
from .catalog import expected

__all__ = ["QualityPlanError", "Config", "QualityPlan", "plan_quality", "report"]

_EPS = 1e-12


class QualityPlanError(ValueError):
    """No plan: an unknown item, recipe, machine or module, or a target the loop can't reach."""


@dataclass
class Config:
    """A machine and its modules: ``speed`` (crafts/s factor), ``productivity`` (the bonus, 0.5
    is +50%), ``quality`` (the effect, 0.1 is 10%)."""
    machine: str
    modules: list
    speed: float
    productivity: float
    quality: float
    notes: list = field(default_factory=list)

    def text(self):
        mods = "no modules" if not self.modules else _count_text(self.modules)
        bits = [f"speed x{self.speed:.3g}"]
        if self.productivity:
            bits.append(f"productivity +{self.productivity * 100:.4g}%")
        bits.append(f"quality {self.quality * 100:.4g}%")
        return f"{self.machine}, {mods} ({', '.join(bits)})"


@dataclass
class Tier:
    quality: str
    ingredients: float = 0.0       # crafts' worth of item ingredients that arrive here (per unit)
    crafts: float = 0.0            # crafts at this quality, the loop's included
    made: float = 0.0              # items made at this quality (by the crafts of every tier)
    kept: float = 0.0              # of those, kept (at the target or above)
    recycled: float = 0.0          # of those, recycled
    crafters: float = 0.0          # machines, at the plan's rate
    recyclers: float = 0.0


@dataclass
class QualityPlan:
    item: str
    recipe: str
    rate: float                    # /s of the item at the target or above
    source: str                    # the ingredients' quality
    target: str
    top: str
    craft: Config                  # below the target
    final: Config                  # at the target and above
    recycler: Config
    per_unit: float                # items kept per craft's worth of input
    scale: float                   # crafts' worth of input /s
    tiers: list                    # [Tier], normal first
    inputs: dict                   # item or fluid -> /s
    kept: dict                     # item key -> /s kept
    notes: list


def _count_text(mods):
    out = []
    for m in mods:
        if out and out[-1][0] == m:
            out[-1][1] += 1
        else:
            out.append([m, 1])
    return " + ".join(f"{n} {m}" for m, n in out)


def _machine_for(cat, recipe):
    """The crafter a recipe is planned on: an assembling-machine-3 where it can, else the first
    of the game's machines with module slots that crafts it (a foundry, an electromagnetic
    plant)."""
    category = cat.recipe(recipe).get("category")
    if _facts.crafts("assembling-machine-3", recipe, category):
        return "assembling-machine-3"
    for name, row in _facts.load()["entities"].items():
        if row.get("module_slots") and _facts.crafts(name, recipe, category):
            return name
    raise QualityPlanError(f"no machine with module slots crafts {recipe} "
                           f"({' or '.join(_facts.recipe_categories(recipe, category))})")


def _modules(text, slots):
    """``quality-module-3`` (every slot) or ``a|b|c`` (slot by slot) -> [module key]."""
    if text in (None, "", "none"):
        return []
    words = [w.strip() for w in str(text).split("|") if w.strip()]
    mods = (words * slots) if len(words) == 1 else words
    if len(mods) > slots:
        raise QualityPlanError(f"{len(mods)} modules for {slots} slots")
    known = _facts.load().get("modules") or {}
    for m in mods:
        name, q = Q.split(m)
        if name not in known or not Q.is_quality(q):
            raise QualityPlanError(f"{m}: not a module at a quality (quality-module-3, "
                                   "productivity-module-2@rare, ...)")
    return mods


def _config(machine, modules, recipe, item_recipe=True):
    """The machine with ``modules``, as the game applies them to ``recipe``: productivity only
    where the machine and the recipe take it (capped at the recipe's maximum), quality the same,
    speed at least 20%; a machine's own base effect (+50% productivity) added."""
    name = Q.base(machine)
    row = _facts.entity(name)
    if not row:
        raise QualityPlanError(f"no machine {name}")
    slots = int(row.get("module_slots") or 0)
    mods = _modules(modules, slots)
    allowed = set(row.get("allowed_effects") or ())
    rrow = (_facts.load()["recipes"].get(recipe) or {})
    rallowed = set(rrow.get("effects") or ())
    notes, kept = [], []
    for m in mods:
        eff = Q.module_effects(m)
        bad = [e for e in ("productivity", "quality") if eff.get(e, 0) > 0
               and (e not in allowed or e not in rallowed)]
        if bad:
            notes.append(f"{m} left out of {name} on {recipe}: the game takes no {bad[0]} there")
        else:
            kept.append(m)
    effects = [Q.module_effects(m) for m in kept]
    speed = max(0.2, 1 + sum(e.get("speed", 0.0) for e in effects))
    prod = sum(e.get("productivity", 0.0) for e in effects)
    prod += float((row.get("base_effect") or {}).get("productivity") or 0.0) \
        if "productivity" in rallowed else 0.0
    cap = rrow.get("max_productivity")
    if cap is not None and prod > float(cap):
        notes.append(f"{recipe}: productivity capped at +{float(cap) * 100:.0f}%")
        prod = float(cap)
    qeff = max(0.0, sum(e.get("quality", 0.0) for e in effects))
    return Config(machine, kept, speed, prod, qeff, notes)


def plan_quality(cat, item, rate, target="legendary", source="normal", top=None,
                 machine=None, modules="quality-module-3", final_modules=None,
                 recycler="recycler", recycler_modules="quality-module-3", recipe=None,
                 once=False) -> QualityPlan:
    """The plan for ``rate`` /s of ``item`` at ``target`` quality or above, from its
    ingredients at ``source`` quality (see the module's docstring)."""
    for q in (target, source) + ((top,) if top else ()):
        if not Q.is_quality(q):
            raise QualityPlanError(f"{q} is no quality ({', '.join(Q.names())})")
    names = Q.names()
    top = top or names[-1]
    if Q.level(target) <= Q.level(source):
        raise QualityPlanError(f"the target ({target}) is not above the ingredients' quality "
                               f"({source}): nothing to roll")
    if Q.level(target) > Q.level(top):
        raise QualityPlanError(f"{target} is above the highest unlocked quality ({top})")
    if not 0 < rate < math.inf:
        raise QualityPlanError(f"a rate is above 0, got {rate}")
    item = Q.base(item)
    recipe = recipe or item
    if not cat.has_recipe(recipe):
        raise QualityPlanError(f"no recipe {recipe} (--recipe NAME)")
    rec = cat.recipe(recipe)
    prods = [p for p in rec.get("products") or () if p["name"] == item and p.get("type") != "fluid"]
    if not prods:
        raise QualityPlanError(f"{recipe} does not make the item {item}")
    amount = sum(expected(p) for p in prods)
    machine = machine or _machine_for(cat, recipe)
    if not Q.is_quality(Q.quality_of(machine)):
        raise QualityPlanError(f"{machine}: {Q.quality_of(machine)} is no quality")
    if _facts.crafts(machine, recipe, rec.get("category")) is False:
        raise QualityPlanError(f"{Q.base(machine)} doesn't craft {recipe} ("
                               f"{' or '.join(_facts.recipe_categories(recipe, rec.get('category')))})")
    notes = []
    if (_facts.load()["recipes"].get(recipe) or {}).get("can_set_quality") is False:
        raise QualityPlanError(f"{recipe} is crafted at normal quality only (its ingredients are "
                               "fluids): its products roll up, but nothing recycled goes back in")
    craft = _config(machine, modules, recipe)
    if final_modules is None:
        final_modules = ("productivity-module-3" + (f"@{Q.quality_of(craft.modules[0])}"
                         if craft.modules and Q.quality_of(craft.modules[0]) != Q.NORMAL else "")
                         if "productivity" in (_facts.load()["recipes"].get(recipe) or {}).get(
                             "effects", ()) else "none")
    final = _config(machine, final_modules, recipe)
    rec_recipe = f"{item}-recycling"
    if not cat.has_recipe(rec_recipe) and not once:
        raise QualityPlanError(f"no {rec_recipe}: the game has no recycling for {item}")
    recyc = _config(recycler, recycler_modules, rec_recipe) if not once else \
        Config(recycler, [], 1.0, 0.0, 0.0)
    notes += craft.notes + [n for n in final.notes if n not in craft.notes] + recyc.notes
    # ingredients: items carry the quality, fluids come fresh to every craft
    item_ings = {i["name"]: float(i["amount"]) for i in rec.get("ingredients") or ()
                 if i.get("type") != "fluid"}
    fluid_ings = {i["name"]: float(i["amount"]) for i in rec.get("ingredients") or ()
                  if i.get("type") == "fluid"}
    if not item_ings:
        raise QualityPlanError(f"{recipe} takes no items: nothing to carry a quality")
    # what one recycled item gives back, in crafts' worth (0.25 / amount in vanilla)
    rho = 0.0
    if not once:
        need, back = cat.recipe_rates(rec_recipe, 1.0)
        per = need.get(item) or 1.0
        shares = [back.get(n, 0.0) / per / a for n, a in item_ings.items()]
        rho = min(shares)
        if max(shares) - rho > 1e-9:
            notes.append(f"{rec_recipe} gives the ingredients back unevenly ({', '.join(f'{s:.3f}' for s in shares)} "
                         "crafts' worth): the plan counts the smallest")
        other = sorted(set(back) - set(item_ings))
        if other:
            notes.append(f"{rec_recipe} also gives {', '.join(other)}: not planned")
    by = [p for p in rec.get("products") or () if p["name"] != item]
    if by:
        notes.append(f"{recipe} also makes {', '.join(p['name'] for p in by)}: not planned")

    lo, hi, cap = Q.level(source), Q.level(target), Q.level(top)
    tiers = [Tier(q) for q in names if Q.level(q) <= cap]
    idx = {t.quality: k for k, t in enumerate(tiers)}
    at = lambda q: tiers[idx[q]]           # noqa: E731
    at(source).ingredients = 1.0
    for t in tiers:
        a = t.ingredients
        if a <= _EPS:
            continue
        lv = Q.level(t.quality)
        if lv < lo:
            continue
        conf = final if lv >= hi else craft
        made_each = amount * (1.0 + conf.productivity)
        dc = Q.roll(t.quality, conf.quality, top)
        if lv >= hi or once:
            t.crafts += a
            for q, p in dc.items():
                at(q).made += a * made_each * p
            continue
        dr = Q.roll(t.quality, recyc.quality, top)
        stay = made_each * dc.get(t.quality, 0.0) * rho * dr.get(t.quality, 0.0)
        if stay >= 1.0 - 1e-12:
            raise QualityPlanError(f"at {t.quality} the loop gives back as much as it takes "
                                   "(productivity and recycling at or above 100%)")
        crafts = a / (1.0 - stay)
        t.crafts += crafts
        for q, p in dc.items():
            units = crafts * made_each * p
            at(q).made += units
            if Q.level(q) >= hi:
                continue
            for q2, p2 in Q.roll(q, recyc.quality, top).items():
                if q == t.quality and q2 == t.quality:
                    continue                    # the loop, counted in crafts
                at(q2).ingredients += units * rho * p2
    for t in tiers:
        if Q.level(t.quality) >= hi:
            t.kept = t.made
        elif once:
            t.kept = 0.0
        else:
            t.recycled = t.made
    per_unit = sum(t.kept for t in tiers)
    if per_unit <= _EPS:
        raise QualityPlanError(f"nothing reaches {target}: give the crafters or the recyclers a "
                               "quality effect (--modules quality-module-3)")
    scale = rate / per_unit
    craft_each = Q.machine_speed(machine) * craft.speed / float(rec["energy"])
    final_each = Q.machine_speed(machine) * final.speed / float(rec["energy"])
    rec_each = 0.0
    if not once:
        rspeed = Q.machine_speed(recycler) * recyc.speed
        rec_each = cat.recipe_rates(rec_recipe, rspeed)[0].get(item, 0.0)
    for t in tiers:
        each = final_each if Q.level(t.quality) >= hi else craft_each
        t.crafters = t.crafts * scale / each if t.crafts else 0.0
        t.recyclers = t.recycled * scale / rec_each if t.recycled and rec_each else 0.0
    inputs = {Q.key(n, source): a * scale for n, a in item_ings.items()}
    crafts_total = sum(t.crafts for t in tiers) * scale
    for n, a in fluid_ings.items():
        inputs[n] = a * crafts_total
    kept = {Q.key(item, t.quality): t.kept * scale for t in tiers if t.kept > _EPS}
    if once:
        notes.append("--once: one pass, nothing recycled; what comes out below the target is "
                     "left over: " + ", ".join(f"{Q.key(item, t.quality)} {t.made * scale:.4g}/s"
                                               for t in tiers if t.made > _EPS
                                               and Q.level(t.quality) < hi))
    return QualityPlan(item, recipe, rate, source, target, top, craft, final, recyc, per_unit,
                       scale, tiers, inputs, kept, notes)


def _build(n):
    return math.ceil(n - 1e-9) if n > 1e-9 else 0


def report(p) -> str:
    """The plan as text: the target, the machines, one line per quality, then the inputs."""
    head = (f"quality {Q.key(p.item, p.target)} {p.rate:.4g}/s ({p.rate * 60:.4g}/min) and above, "
            f"from {p.source} ingredients")
    lines = [head,
             f"  below {p.target}: {p.craft.text()}",
             f"  at {p.target} and above: {p.final.text()}",
             (f"  recycling below {p.target}: {p.recycler.text()}" if p.recycler.modules or
              p.recycler.quality else "  nothing recycled (--once)"),
             f"  rolls stop at {p.top} (the highest quality the force has unlocked: --top)",
             f"  one {p.item} at {p.target} or above takes {1 / p.per_unit:.4g} crafts' worth of "
             f"{p.source} ingredients ({p.per_unit:.4g} per craft's worth)", ""]
    cols = "{:<10} {:>13} {:>11} {:>9} {:>6} {:>11} {:>10} {:>6}"
    lines.append("  " + cols.format("quality", "ingredients/s", "crafts/s", "crafters", "build",
                                    "made/s", "recyclers", "build"))
    for t in p.tiers:
        if t.ingredients <= _EPS and t.made <= _EPS:
            continue
        lines.append("  " + cols.format(
            t.quality, f"{t.ingredients * p.scale:.4g}", f"{t.crafts * p.scale:.4g}",
            f"{t.crafters:.3g}" if t.crafters else "", str(_build(t.crafters)) if t.crafters else "",
            f"{t.made * p.scale:.4g}", f"{t.recyclers:.3g}" if t.recyclers else "",
            str(_build(t.recyclers)) if t.recyclers else "").rstrip())
    lines += ["", "  ingredients/s: crafts' worth of item ingredients arriving at that quality "
                  "(the input, plus what recycling gives back)", "",
              "  in   " + ", ".join(f"{k} {v:.4g}/s" for k, v in p.inputs.items()),
              "  out  " + ", ".join(f"{k} {v:.4g}/s" for k, v in p.kept.items())]
    lines += ["", "  not planned: the ingredients' own quality, byproducts, beacons, power"]
    if p.notes:
        lines += ["", "  notes"] + [f"  {n}" for n in p.notes]
    return "\n".join(lines).rstrip()

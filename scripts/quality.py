"""The quality calculator (the prototype's ``fk quality``, ``qualityplan.py``). Uses only
``fk.api`` (B18).

Given a recipe, a machine and its modules: the expected output per quality tier of one craft;
and for a recycling loop (craft, keep the target tier and above, recycle the rest, craft again
from what comes back) the ingredients one target-tier item takes, and the steady flows per tier
for a rate. The loop is the prototype's one-pass sweep in tier order, exact with no iteration:
at each tier below the target, ``crafts = arriving / (1 - stay)`` where ``stay`` is what a
craft returns to its own tier through the recycler; each product above its tier is recycled
(below the target) and arrives at the tiers the recycler's roll gives.

**The quality facts are not in the api.** The roll (a craft at tier t with quality effect q
goes up with probability q; then each further tier with the chain probability, 10% in the
game, the top tier taking the rest), the tier names, and each module's effects by its quality
live in ``fk.facts.quality`` and ``fk.facts.data/facts.json``, which a script may not import
(B18). So ``roll`` and ``module_effects`` are parameters: the default ones raise
``NotImplementedError`` naming the call the api lacks (``README`` lists the gap). The recipe
data (amounts, energy) and the recycler's return come from the api's ``Catalog``.

    from scripts.quality import one_craft, recycling_loop
    loop = recycling_loop("iron-gear-wheel", "legendary", quality=0.1, recycler_quality=0.1,
                          roll=my_roll, tiers=TIERS)
    print(loop.per_target)                 # crafts' worth of normal ingredients per legendary
"""
from __future__ import annotations

import dataclasses
import os
import sys

if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fk.api import Catalog, Misuse


# -- the facts the api lacks ---------------------------------------------------------------------

def api_roll(quality, effect, top=None) -> dict:
    """{tier: probability} of a product crafted at ``quality`` with quality effect ``effect``."""
    # STUB: the api has no quality roll. Wanted: fk.api.quality_roll(quality, effect, top=None)
    #       -> {quality: probability}, the toolkit's fk.facts.quality.roll as it is.
    raise NotImplementedError("fk.api has no quality_roll(quality, effect, top=None): pass "
                              "roll= or add the call to the api")


def api_tiers() -> tuple:
    """The quality tiers, lowest first."""
    # STUB: the api has no list of qualities. Wanted: fk.api.qualities() -> ("normal", ...,
    #       "legendary"), with each tier's level, next tier and chain probability.
    raise NotImplementedError("fk.api has no qualities(): pass tiers= or add the call")


def api_module_effects(module, quality="normal") -> dict:
    """{"speed", "productivity", "quality"} of one module at a quality."""
    # STUB: the api has no module effects. Wanted: fk.api.module_effects(module,
    #       quality="normal") -> {"speed": s, "productivity": p, "quality": q, ...}, from the
    #       facts' effects_by_quality (fk.facts.quality.module_effects).
    raise NotImplementedError("fk.api has no module_effects(module, quality): pass the effects")


# -- recipe facts from the catalog ----------------------------------------------------------------

def _expected(p) -> float:
    """The expected amount of one product row: amount (or the mean of a range), times its
    probability, plus its extra fraction."""
    if "amount" in p:
        a = float(p["amount"])
    else:
        a = (float(p.get("amount_min", 0)) + float(p.get("amount_max", 0))) / 2
    return (a + float(p.get("extra_count_fraction", 0))) * float(p.get("probability", 1))


def made_per_craft(recipe, item, catalog=None) -> float:
    cat = catalog or Catalog.load()
    return sum(_expected(p) for p in cat.recipe(recipe).get("products") or ()
               if p.get("name") == item)


def recycler_return(recipe, item, catalog=None) -> float:
    """``rho``: one recycled ``item`` gives back this share of one craft's item ingredients (the
    least over them), from the catalog's ``<item>-recycling`` recipe. 0.25 in the game."""
    cat = catalog or Catalog.load()
    rec = f"{item}-recycling"
    if not cat.has_recipe(rec):
        raise Misuse(f"no recycling recipe for {item}")
    back = {p["name"]: _expected(p) for p in cat.recipe(rec).get("products") or ()}
    per = {i["name"]: float(i.get("amount", 1)) for i in cat.recipe(recipe).get("ingredients") or ()
           if i.get("type", "item") == "item"}
    made = made_per_craft(recipe, item, cat) or 1.0
    shares = [back.get(n, 0.0) * made / a for n, a in per.items() if a]
    return min(shares) if shares else 0.0


# -- one craft --------------------------------------------------------------------------------------

def one_craft(recipe, item=None, *, at="normal", quality=0.0, productivity=0.0, top=None,
              roll=api_roll, catalog=None) -> dict:
    """{tier: expected items} one craft at tier ``at`` makes, with quality effect ``quality``
    (0.1 is 10%: four quality-module-3 at normal) and ``productivity``."""
    # TEST: K24 one craft of gears with quality 0.1 makes 0.9 normal, 0.09 uncommon, ...
    item = item or recipe
    made = made_per_craft(recipe, item, catalog) * (1 + productivity)
    return {q: made * p for q, p in roll(at, quality, top).items()}


# -- the recycling loop ------------------------------------------------------------------------------

@dataclasses.dataclass(frozen=True)
class Loop:
    recipe: str
    item: str
    target: str
    #: crafts' worth of ingredients at the lowest tier one target-or-better item takes
    per_target: float
    #: per tier: ingredients (crafts' worth arriving), crafts, made, kept, recycled, per one input
    tiers: dict
    rate: float | None = None
    lines: tuple = ()


def recycling_loop(recipe, target, *, item=None, source="normal", quality=0.0,
                   productivity=0.0, final_productivity=0.0, recycler_quality=0.0, top=None,
                   rate=None, tiers=None, roll=api_roll, catalog=None) -> Loop:
    """The prototype's loop: craft at each tier below ``target`` with ``quality`` (and
    ``productivity``), keep what reaches ``target`` or above, recycle the rest with
    ``recycler_quality`` and craft again from what comes back; at the target and above craft
    once with ``final_productivity`` and keep. Per one craft's worth of ``source``
    ingredients; ``rate`` (target items/s) scales the flows."""
    # TEST: K24 gears to legendary with quality 0.1 and recycler quality 0.1, no productivity,
    #       take 1211.72 crafts' worth of normal ingredients per legendary gear (the prototype's
    #       tests/test_quality.py)
    item = item or recipe
    tiers = tuple(tiers) if tiers is not None else api_tiers()
    if target not in tiers or source not in tiers:
        raise Misuse(f"quality {target!r} or {source!r} is not one of {tiers}")
    lvl = {q: k for k, q in enumerate(tiers)}
    rho = recycler_return(recipe, item, catalog)
    each = made_per_craft(recipe, item, catalog)
    ing = {q: 0.0 for q in tiers}
    ing[source] = 1.0
    rows = {q: {"ingredients": 0.0, "crafts": 0.0, "made": 0.0, "kept": 0.0, "recycled": 0.0}
            for q in tiers}
    for t in tiers[lvl[source]:]:
        a = ing[t]
        rows[t]["ingredients"] = a
        if a <= 0:
            continue
        final = lvl[t] >= lvl[target]
        made_each = each * (1 + (final_productivity if final else productivity))
        dc = roll(t, 0.0 if final else quality, top)
        if final:
            crafts = a
        else:
            dr = roll(t, recycler_quality, top)
            stay = made_each * dc.get(t, 0.0) * rho * dr.get(t, 0.0)
            if stay >= 1:
                raise Misuse(f"the loop gains at {t}: a craft returns {stay:.3f} of itself")
            crafts = a / (1 - stay)
        rows[t]["crafts"] = crafts
        for q, p in dc.items():
            units = crafts * made_each * p
            rows[q]["made"] += units
            if lvl[q] >= lvl[target]:
                rows[q]["kept"] += units
            elif not final:
                rows[q]["recycled"] += units
                for q2, p2 in roll(q, recycler_quality, top).items():
                    if q2 == t and q == t:
                        continue                    # already in `crafts`
                    ing[q2] += units * rho * p2
    kept = sum(r["kept"] for q, r in rows.items() if lvl[q] >= lvl[target])
    per_target = 1.0 / kept if kept else float("inf")
    lines = [f"{item}@{target} from {source} ingredients: {per_target:,.2f} crafts' worth each"]
    scale = (rate * per_target) if rate else 1.0
    lines.append(f"  {'quality':10} {'ingredients':>12} {'crafts':>10} {'made':>10} "
                 f"{'kept':>10} {'recycled':>10}" + ("   (per s at the rate)" if rate else
                                                     "   (per one craft's worth)"))
    for q in tiers:
        r = rows[q]
        if any(r.values()):
            lines.append(f"  {q:10} " + " ".join(f"{r[k] * scale:>10.4g}".rjust(
                12 if k == "ingredients" else 10) for k in
                ("ingredients", "crafts", "made", "kept", "recycled")))
    return Loop(recipe, item, target, per_target, rows, rate, tuple(lines))


# -- the example ----------------------------------------------------------------------------------

def _example():
    try:
        loop = recycling_loop("iron-gear-wheel", "legendary", quality=0.1, recycler_quality=0.1)
        for ln in loop.lines:
            print(ln)
    except NotImplementedError as gap:
        print("api gap:", gap)
    print("recycler return of gears (from the catalog):", recycler_return("iron-gear-wheel",
                                                                        "iron-gear-wheel"))


if __name__ == "__main__":
    _example()

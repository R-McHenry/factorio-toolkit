"""Read every technology from the game into ``research.json`` of a data set (F2; the facts a
make script asks a technology's cost from, ``fk.facts.research``).

    python tools/read_research.py [--set NAME | --out DIR] [factgame options]

Per technology (``prototypes.technology``), in a private planner game (``tools/factgame.py``),
one RCON call per batch of technologies, each well under five seconds, no handler registered:

- ``prerequisites``: the names, sorted;
- ``effects``: every bonus it gives (each effect with a modifier: hand and belt-stack bonuses,
  which ``fk.force`` adds up for a stated force, and robot speed and storage, mining
  productivity, lab speed ..., which capital uses to tell research in use), summed per kind;
- ``unlocks``: the recipes its ``unlock-recipe`` effects enable, sorted;
- ``qualities``: the qualities it unlocks (``unlock-quality``); ``recipe_productivity``: the
  productivity it adds to a recipe a level (``change-recipe-productivity``);
- ``unit``: a technology researched in labs: ``count`` (null for a count given by formula),
  ``count_formula`` (the game's formula over level ``L``, for infinite levels), ``time`` (seconds
  per unit: the prototype's ``research_unit_energy`` in ticks / 60), ``ingredients``
  ({science pack: amount per unit});
- ``trigger``: a technology researched by doing something instead (2.1's trigger technologies):
  the game's ``research_trigger`` as it gives it (``type``: craft-item, mine-entity,
  craft-fluid, send-item-to-orbit, capture-spawner, build-entity, create-space-platform, scripted;
  with its item, entity, fluid and count where it has them);
- ``level``, ``max_level`` (``"infinite"`` for an infinite technology), ``upgrade``, ``essential``
  where the game sets them.

Measured check kept from the first read: research none gives hands 1/1/1, research all 4/12/4.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import factgame  # noqa: E402

FILE = "research.json"
BONUS = ("inserter-stack-size-bonus", "bulk-inserter-capacity-bonus", "belt-stack-size-bonus")
BATCH = 80

NAMES = r"""
local t = {}
for n in pairs(prototypes.technology) do t[#t + 1] = n end
table.sort(t)
rcon.print(helpers.table_to_json(t))
"""

READ = r"""
local names = helpers.json_to_table(%s)
local out = {}
local function trig(r)
  if not r then return nil end
  -- the trigger as the game gives it; an id table ({name = ...}) becomes its name
  local o = {}
  for k, v in pairs(r) do
    if type(v) == "table" and v.name then v = v.name
    elseif type(v) == "table" then
      local l = {}
      for _, x in ipairs(v) do l[#l + 1] = type(x) == "table" and (x.name or x) or x end
      v = l
    end
    o[k] = v
  end
  return o
end
for _, n in ipairs(names) do
  local p = prototypes.technology[n]
  local pre = {}
  for k in pairs(p.prerequisites or {}) do pre[#pre + 1] = k end
  local row = {prerequisites = pre, level = p.level, max_level = p.max_level, upgrade = p.upgrade,
               essential = p.essential, effects = {}}
  for _, e in ipairs(p.effects or {}) do
    row.effects[#row.effects + 1] = {type = e.type, recipe = e.recipe, modifier = e.modifier,
                                   quality = type(e.quality) == "table" and e.quality.name or e.quality, change = e.change}
  end
  local tr = p.research_trigger
  if tr then
    row.trigger = trig(tr)
  else
    local ing = {}
    for _, i in ipairs(p.research_unit_ingredients or {}) do ing[i.name] = i.amount end
    local ok, c = pcall(function() return p.research_unit_count end)
    row.unit = {count = ok and c or nil, count_formula = p.research_unit_count_formula,
                energy = p.research_unit_energy, ingredients = ing}
  end
  out[n] = row
end
rcon.print(helpers.table_to_json(out))
"""


def read(g) -> dict:
    names = json.loads(g.lua(NAMES).strip())
    rows = {}
    for i in range(0, len(names), BATCH):
        part = names[i:i + BATCH]
        rows.update(json.loads(g.lua(READ % json.dumps(json.dumps(part))).strip()))
    return rows


def row_of(raw) -> dict:
    """One technology's row in the facts' form."""
    out = {"prerequisites": sorted(raw.get("prerequisites") or ())}
    bonus, unlocks, quals, more = {}, [], [], {}
    for e in raw.get("effects") or ():
        if e.get("type") == "unlock-recipe":
            if e.get("recipe"):
                unlocks.append(e["recipe"])
        elif e.get("type") == "unlock-quality" and e.get("quality"):
            quals.append(e["quality"])
        elif e.get("type") == "change-recipe-productivity" and e.get("recipe"):
            more[e["recipe"]] = round(more.get(e["recipe"], 0) + float(e.get("change") or 0), 6)
        elif e.get("modifier") is not None:
            m = e["modifier"]
            m = int(m) if float(m).is_integer() else round(float(m), 6)
            bonus[e["type"]] = bonus.get(e["type"], 0) + m
    if bonus:
        out["effects"] = bonus
    if unlocks:
        out["unlocks"] = sorted(unlocks)
    if quals:
        out["qualities"] = quals
    if more:
        out["recipe_productivity"] = dict(sorted(more.items()))
    if raw.get("trigger"):
        out["trigger"] = raw["trigger"]
    elif raw.get("unit") is not None:
        u = raw["unit"]
        formula = u.get("count_formula")
        out["unit"] = {"count": None if formula else u.get("count"),
                       "count_formula": formula,
                       "time": round(float(u.get("energy") or 0) / 60.0, 6),
                       "ingredients": dict(sorted((u.get("ingredients") or {}).items()))}
    if (raw.get("level") or 1) != 1:
        out["level"] = raw["level"]
    ml = raw.get("max_level")
    if ml is not None and ml != raw.get("level", 1):
        out["max_level"] = "infinite" if ml >= 4294967295 else ml
    if raw.get("upgrade"):
        out["upgrade"] = True
    if raw.get("essential"):
        out["essential"] = True
    return out
    # TEST: F4 a re-read keeps every technology's prerequisites and the three bonuses as stored
    #       (force none 1/1/1, all 4/12/4)


def table(rows, mods) -> dict:
    ver = mods.get("base")
    names = ", ".join(sorted(mods))
    return {
        "version": ver,
        "mods": f"{names} ({ver})",
        "source": f"read from Factorio {ver} ({names}) over RCON in a private planner game "
                  "(tools/read_research.py): prototypes.technology, every technology's "
                  "prerequisites, its bonus effects (every effect with a modifier), the recipes "
                  "and qualities it unlocks, the productivity it adds to recipes, its unit cost "
                  "(research_unit_count or _count_formula, research_unit_ingredients, "
                  "research_unit_energy / 60 s) or its research_trigger. Measured check: research "
                  "none gives hands 1/1/1, research all 4/12/4.",
        "technologies": {n: row_of(r) for n, r in sorted(rows.items())},
    }


def main(argv=None):
    ap = factgame.options(argparse.ArgumentParser(description=__doc__.split("\n")[0]))
    o = ap.parse_args(argv)
    with factgame.game(o, "research") as g:
        rows = read(g)
        mods = factgame.mods_of(g)
    doc = table(rows, mods)
    p = factgame.write_json(o, FILE, doc, indent=0)
    techs = doc["technologies"]
    print(f"{len(techs)} technologies: {sum('unit' in t for t in techs.values())} by labs, "
          f"{sum('trigger' in t for t in techs.values())} by trigger")
    print(f"wrote {p}")


if __name__ == "__main__":
    main()

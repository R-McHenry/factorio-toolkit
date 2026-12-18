"""``fk.facts.learn``: a machine read from a running game into an overlay over the catalog (C3).

``learn(game, ["foundry", "electromagnetic-plant"])`` (entity or item names; or ``mod=`` /
``all_mods=`` for every building a mod added) reads the game's prototypes of those buildings and
returns what the toolkit plans with, as the overlay :mod:`fk.facts.learned` takes (its format is
in that docstring); :func:`write` places it over the overlay file already there:

- the catalog row: type, size, collision box, crafting speed, the items that place it, energy,
  circuit wire reach, and per type a belt's speed, an underground's reach, a drill's mining speed
  and radius, a pole's supply and wire reach, an inserter's speeds, module slots;
- its fluid boxes, as ``fluidboxes.json`` holds them: each box's connections per direction (a
  recipe's live boxes come from the catalog's recipe rule, ``Catalog.fluid_boxes_at``);
- its facts (``facts.json``'s row): energy in W, drain, burner and fuel categories, crafting
  categories, module slots and allowed effects, a built-in effect (a foundry's +50%
  productivity), and where it puts its output down itself (``drop_vector``);
- the recipes it can craft (every recipe of its crafting categories, or only those named by
  ``recipes=``), with their allowed effects; the fluids they use; the resources a drill mines; the
  fuels a burner takes.

Reads prototypes only, never an entity or a surface; one game call per 40 buildings, each well
under the RCON limit. What only a built entity shows is taken from the base catalog's rows of the
same type: its circuit wire connector ids. ``game`` is any object with ``.lua(code) -> str``
(:class:`fk.game.game.Game`); no handler is registered.
"""
from __future__ import annotations

import json
import os
from collections import Counter

from ..game import link
from . import learned as learnedmod

__all__ = ["lua_select", "lua_entities", "lua_recipes", "rows", "learn", "summary", "write",
           "show", "forget"]

#: buildings read in one game call
BATCH = 40
#: J a tick -> W
W = 60

#: Lua shared by every call: a guarded read, a set's keys, the call's arguments as ``P``
_PRE = """
local function g(o, k) local ok, v = pcall(function() return o[k] end) if ok then return v end end
local function m(o, k, ...) local a = {...} local ok, v = pcall(function() return o[k](table.unpack(a)) end)
  if ok and not (type(v) == 'number' and (v ~= v or v == math.huge or v == -math.huge)) then return v end end
local function keys(t) local out = {} if type(t) == 'table' then for k, v in pairs(t) do
  if v then out[#out + 1] = type(k) == 'number' and v or k end end end table.sort(out) return out end
local P = helpers.json_to_table(%s)
"""


def _pre(obj) -> str:
    return _PRE % link.q(json.dumps(obj))


def lua_select(names, mod=None, all_mods=False) -> str:
    """Lua: the placeable buildings to learn (names, or what ``mod`` / any mod created); answers
    JSON {want: [name], unknown: [name], mods: [..], version}."""
    p = {"names": list(names), "mod": mod, "all": bool(all_mods)}
    return _pre(p) + """
local want, seen, unknown = {}, {}, {}
local function add(n) if not seen[n] then seen[n] = true want[#want + 1] = n end end
local function placeable(p) local it = g(p, 'items_to_place_this') return it and #it > 0 end
for _, n in pairs(P.names) do
  local p = prototypes.entity[n]
  if not p and prototypes.item[n] and prototypes.item[n].place_result then p = prototypes.item[n].place_result end
  if p and placeable(p) then add(p.name) else unknown[#unknown + 1] = n end
end
if P.mod or P.all then
  for name, p in pairs(prototypes.entity) do
    if placeable(p) then
      local h = m(prototypes, 'get_history', p.type, name)
      local by = h and h.created
      if (P.mod and by == P.mod) or (P.all and by and by ~= 'base' and by ~= 'core') then add(name) end
    end
  end
end
table.sort(want)
local mods = {}
for k, v in pairs(script.active_mods) do mods[#mods + 1] = k .. ' ' .. v end
table.sort(mods)
rcon.print(helpers.table_to_json({want = want, unknown = unknown, mods = mods, version = script.active_mods.base}))
"""


def lua_entities(names) -> str:
    """Lua: each named prototype's fields (energy, sizes, speeds, fluid boxes, effects); answers
    JSON {rows: [..]}. Prototypes only."""
    return _pre({"names": list(names)}) + """
local rows = {}
for _, name in pairs(P.names) do
  local p = prototypes.entity[name]
  local cb = p.collision_box
  local r = {name = name, type = p.type, w = p.tile_width, h = p.tile_height,
    box = {cb.left_top.x, cb.left_top.y, cb.right_bottom.x, cb.right_bottom.y}, placed_by = {}}
  for _, it in pairs(g(p, 'items_to_place_this') or {}) do r.placed_by[#r.placed_by + 1] = it.name end
  local e = {}
  local es = g(p, 'electric_energy_source_prototype')
  local bp = g(p, 'burner_prototype')
  if es and not bp then e.source = 'electric' e.priority = g(es, 'usage_priority') e.drain = g(es, 'drain')
    e.buffer = g(es, 'buffer_capacity')
  elseif bp then e.source = 'burner' e.fuel_categories = keys(g(bp, 'fuel_categories')) e.effectivity = g(bp, 'effectivity')
  elseif g(p, 'heat_energy_source_prototype') then e.source = 'heat'
  elseif g(p, 'fluid_energy_source_prototype') then e.source = 'fluid'
  elseif g(p, 'void_energy_source_prototype') then e.source = 'void' end
  e.usage = g(p, 'energy_usage') e.max_usage = m(p, 'get_max_energy_usage')
  e.max_production = m(p, 'get_max_energy_production') e.power_output = m(p, 'get_max_power_output')
  r.energy = e
  r.wire_reach = m(p, 'get_max_circuit_wire_distance')
  r.crafting_speed = m(p, 'get_crafting_speed')
  if g(p, 'crafting_categories') then r.crafting_categories = keys(p.crafting_categories) end
  r.mining_speed = g(p, 'mining_speed')
  r.mining_radius = m(p, 'get_mining_drill_radius') or g(p, 'mining_drill_radius')
  if p.type == 'mining-drill' then r.filter_count = g(p, 'filter_count') end
  if g(p, 'resource_categories') then r.resource_categories = keys(p.resource_categories) end
  local dv = g(p, 'vector_to_place_result') if dv then r.drop_vector = {dv.x or dv[1], dv.y or dv[2]} end
  r.belt_speed = g(p, 'belt_speed') r.max_distance = g(p, 'max_underground_distance')
  if p.type == 'electric-pole' then r.supply = m(p, 'get_supply_area_distance') or g(p, 'supply_area_distance')
    r.wire = m(p, 'get_max_wire_distance') or g(p, 'max_wire_distance') end
  if p.type == 'inserter' then r.rotation_speed = m(p, 'get_inserter_rotation_speed') or g(p, 'inserter_rotation_speed')
    r.extension_speed = m(p, 'get_inserter_extension_speed') or g(p, 'inserter_extension_speed')
    r.bulk = g(p, 'bulk') r.stack_size_bonus = g(p, 'inserter_stack_size_bonus') r.filter_count = g(p, 'filter_count') end
  if p.type == 'roboport' then r.logistic_radius = g(p, 'logistic_radius') r.construction_radius = g(p, 'construction_radius') end
  r.module_slots = g(p, 'module_inventory_size')
  if g(p, 'allowed_effects') then r.allowed_effects = keys(p.allowed_effects) end
  local er = g(p, 'effect_receiver')
  if er and er.base_effect and next(er.base_effect) then r.base_effect = er.base_effect end
  r.target_temperature = g(p, 'target_temperature') r.fluid_usage_per_tick = g(p, 'fluid_usage_per_tick')
  r.neighbour_bonus = g(p, 'neighbour_bonus')
  r.researching_speed = g(p, 'researching_speed')
  r.boxes_off = g(p, 'fluid_boxes_off_when_no_fluid_recipe')
  local fbs = g(p, 'fluidbox_prototypes') or {}
  if #fbs > 0 then
    local boxes = {}
    for _, fb in pairs(fbs) do
      local b = {index = fb.index, production = fb.production_type, connections = {}}
      if fb.filter then b.filter = fb.filter.name end
      for _, c in pairs(fb.pipe_connections) do
        local at = {}
        for k = 1, 4 do local pos = c.positions and c.positions[k] at[k] = pos and {pos.x, pos.y} or {0, 0} end
        local cats = g(c, 'connection_category')
        if type(cats) == 'string' then cats = {cats} end
        if cats and #cats == 1 and cats[1] == 'default' then cats = nil end
        b.connections[#b.connections + 1] = {at = at, dir = c.direction or 0, flow = c.flow_direction,
          type = c.connection_type, max_distance = (c.max_underground_distance or 0) ~= 0 and c.max_underground_distance or nil,
          categories = cats}
      end
      boxes[#boxes + 1] = b
    end
    table.sort(boxes, function(a, b) return a.index < b.index end)
    r.boxes = boxes
    for _, rule in pairs(g(p, 'tile_buildability_rules') or {}) do
      local req = rule.required_tiles and rule.required_tiles.layers
      if req and req.water_tile then local a = rule.area
        r.water_area = {a.left_top.x, a.left_top.y, a.right_bottom.x, a.right_bottom.y} end
    end
  end
  rows[#rows + 1] = r
end
rcon.print(helpers.table_to_json({rows = rows}))
"""


def lua_recipes(categories, products=(), mod=None, all_mods=False, resource_cats=(),
                fuel_cats=(), only=None) -> str:
    """Lua: the recipes of ``categories`` (and those making ``products``, and those ``mod`` / any
    mod created; with ``only``, just those named), the fluids they use, the resources of
    ``resource_cats`` and the fuels of ``fuel_cats``; answers JSON."""
    p = {"cats": list(categories), "products": list(products), "mod": mod, "all": bool(all_mods),
         "res": list(resource_cats), "fuel": list(fuel_cats),
         "only": None if only is None else list(only)}
    return _pre(p) + """
local function set(t) local s = {} for _, v in pairs(t or {}) do s[v] = true end return s end
local cats, makes, rc, fc = set(P.cats), set(P.products), set(P.res), set(P.fuel)
local only = P.only and set(P.only)
local function stack(list)
  local out = {}
  for _, x in pairs(list or {}) do
    local row = {name = x.name, type = x.type, amount = x.amount}
    if x.amount_min then row.amount_min = x.amount_min row.amount_max = x.amount_max end
    -- 2.1 names a product's chance independent_probability (2.0: probability)
    local pr = g(x, 'probability') or g(x, 'independent_probability')
    -- a shared roll's share of the chance (2.1: shared_probability {min, max})
    local sh = g(x, 'shared_probability')
    if sh and g(x, 'probability') == nil then pr = (pr or 1) * (sh.max - sh.min) end
    if pr and pr ~= 1 then row.probability = pr end
    if x.extra_count_fraction and x.extra_count_fraction ~= 0 then row.extra_count_fraction = x.extra_count_fraction end
    if x.fluidbox_index and x.fluidbox_index ~= 0 then row.fluidbox_index = x.fluidbox_index end
    if x.temperature then row.temperature = x.temperature end
    out[#out + 1] = row
  end
  return out
end
local recipes, fluids = {}, {}
local force = game.forces.lab or game.forces.player
for name, r in pairs(prototypes.recipe) do
  if not g(r, 'parameter') then
    -- 2.1: a recipe has categories (a list, its own first) and no category
    local rcs = g(r, 'category') and {r.category} or g(r, 'categories') or {}
    local take = false
    for _, c in pairs(rcs) do if cats[c] then take = true end end
    if not take then for _, x in pairs(r.products or {}) do if makes[x.name] then take = true end end end
    if not take and (P.mod or P.all) then
      local h = m(prototypes, 'get_history', 'recipe', name)
      local by = h and h.created
      take = (P.mod and by == P.mod) or (P.all and by and by ~= 'base' and by ~= 'core')
    end
    if take and only and not only[name] then take = false end
    if take then
      local row = {name = name, category = rcs[1], categories = rcs, energy = r.energy,
        enabled = r.enabled or false, hidden = r.hidden or nil,
        ingredients = stack(r.ingredients), products = stack(r.products),
        effects = keys(g(r, 'allowed_effects')), max_productivity = g(r, 'maximum_productivity')}
      recipes[#recipes + 1] = row
      for _, x in pairs(row.ingredients) do if x.type == 'fluid' then fluids[x.name] = true end end
      for _, x in pairs(row.products) do if x.type == 'fluid' then fluids[x.name] = true end end
    end
  end
end
table.sort(recipes, function(a, b) return a.name < b.name end)
local fl = {}
for n in pairs(fluids) do local p = prototypes.fluid[n]
  if p then fl[n] = {heat_capacity = p.heat_capacity, default_temperature = p.default_temperature,
    max_temperature = p.max_temperature, fuel_value = p.fuel_value} end end
local res = {}
for name, p in pairs(prototypes.get_entity_filtered{{filter = 'type', type = 'resource'}}) do
  if rc[g(p, 'resource_category') or 'basic-solid'] then
    local mp = p.mineable_properties
    local out = {}
    for _, x in pairs(mp.products or {}) do out[#out + 1] = {name = x.name, type = x.type} end
    res[name] = {mining_time = mp.mining_time, category = g(p, 'resource_category'), infinite = g(p, 'infinite_resource'),
      required_fluid = mp.required_fluid, fluid_amount = mp.fluid_amount, results = out}
  end
end
local fuels = {}
for name, p in pairs(prototypes.item) do
  local fv = g(p, 'fuel_value')
  if fv and fv > 0 and fc[g(p, 'fuel_category') or ''] then
    fuels[name] = {fuel_value = fv, category = p.fuel_category, burnt_result = g(p, 'burnt_result') and p.burnt_result.name or nil}
  end
end
rcon.print(helpers.table_to_json({recipes = recipes, fluids = fl, resources = res, fuels = fuels}))
"""


# -- the game's answers as the toolkit's rows -------------------------------------------------------
def _clean(v):
    if isinstance(v, float):
        short = float(f"{v:.9g}")                  # an exact short value (-1.19921875) stays whole;
        v = short if short == v else float(f"{v:.8g}")   # a float32's noise (0.1000000015) is trimmed
        return int(v) if v.is_integer() else v
    return v


def _list(v):
    """Lua's JSON writes an empty table as {}."""
    if isinstance(v, dict):
        return [] if not v else [v[k] for k in sorted(v, key=lambda k: int(k) if str(k).isdigit()
                                                         else k)]
    return list(v or ())


def _connectors(base, kind):
    """The circuit wire connector ids a building of ``kind`` has: the base catalog's most common
    for that type (prototypes don't say; only a built entity does)."""
    seen = Counter(tuple((r.get("circuit") or {}).get("connectors") or ())
                   for r in base._entities.values() if r.get("type") == kind)
    return list(seen.most_common(1)[0][0]) if seen else []


def rows(raw, base):
    """One read building -> (catalog row, fluid-box row or None, facts row)."""
    en = raw.get("energy") or {}
    use = en.get("usage") if en.get("usage") else en.get("max_usage")
    cat = {"name": raw["name"], "type": raw["type"], "tile_width": raw["w"],
           "tile_height": raw["h"], "collision_box": [_clean(v) for v in _list(raw["box"])],
           "placed_by": _list(raw.get("placed_by"))}
    facts = {"type": raw["type"]}
    energy = {}
    if en.get("source"):
        energy["source"] = facts["energy_source"] = en["source"]
    if use:
        energy["usage_w"] = facts["energy_w"] = _clean(use * W)
    if en.get("source") == "electric":
        energy["drain_w"] = facts["drain_w"] = _clean((en.get("drain") or 0) * W)
        energy["priority"] = facts["priority"] = en.get("priority")
        if en.get("buffer"):
            facts["buffer_j"] = _clean(en["buffer"])
    if en.get("source") == "burner":
        facts["burner"] = True
        energy["fuel_categories"] = facts["fuel_categories"] = _list(en.get("fuel_categories"))
        facts["effectivity"] = _clean(en.get("effectivity"))
    out_w = en.get("power_output") or en.get("max_production")
    if out_w:
        energy["output_w"] = facts["power_output_w"] = _clean(out_w * W)
    cat["energy"] = energy
    reach = raw.get("wire_reach")
    cat["circuit"] = {"connectors": _connectors(base, raw["type"])}
    if reach:
        cat["circuit"]["wire_reach"] = _clean(reach)
    for k_raw, k_cat in (("crafting_speed", "crafting_speed"), ("belt_speed", "belt_speed"),
                         ("mining_speed", "mining_speed"), ("rotation_speed", "rotation_speed"),
                         ("extension_speed", "extension_speed"), ("supply", "supply_area_distance"),
                         ("wire", "max_wire_distance"), ("logistic_radius", "logistic_radius"),
                         ("construction_radius", "construction_radius"),
                         ("module_slots", "module_slots")):
        if raw.get(k_raw) is not None and not (k_raw == "module_slots" and not raw[k_raw]):
            cat[k_cat] = _clean(raw[k_raw])
    if raw["type"] == "inserter":
        cat["bulk"] = bool(raw.get("bulk"))
        cat["stack_size_bonus"] = raw.get("stack_size_bonus") or 0
        cat["filter_count"] = raw.get("filter_count") or 0
    if raw.get("max_distance"):
        # a pipe-to-ground's measured pair span is one less than the prototype's
        cat["max_distance"] = raw["max_distance"] - (1 if raw["type"] == "pipe-to-ground" else 0)
    if raw.get("resource_categories") is not None:
        cat["resource_categories"] = facts["resource_categories"] = _list(raw["resource_categories"])
    for k in ("crafting_speed", "mining_speed", "researching_speed", "target_temperature",
              "neighbour_bonus"):
        if raw.get(k) is not None:
            facts[k] = _clean(raw[k])
    if raw.get("mining_radius") is not None:
        facts["mining_drill_radius"] = _clean(raw["mining_radius"])
    if raw["type"] == "mining-drill" and raw.get("filter_count"):
        facts["filter_count"] = int(raw["filter_count"])     # resource filter slots
    if raw.get("crafting_categories") is not None:
        facts["crafting_categories"] = _list(raw["crafting_categories"])
    if raw.get("module_slots"):
        facts["module_slots"] = raw["module_slots"]
        facts["allowed_effects"] = _list(raw.get("allowed_effects"))
    if raw.get("base_effect"):
        facts["base_effect"] = {k: _clean(v) for k, v in sorted(raw["base_effect"].items())}
    if raw.get("fluid_usage_per_tick"):
        facts["fluid_per_s"] = _clean(raw["fluid_usage_per_tick"] * 60)
    if raw.get("drop_vector"):
        dv = [_clean(v) for v in _list(raw["drop_vector"])]
        if any(dv):
            facts["drop_vector"] = dv
    fb = None
    if raw.get("boxes"):
        boxes = []
        for b in _list(raw["boxes"]):
            conns = []
            for c in _list(b.get("connections")):
                row = {"at": [[_clean(v) for v in _list(a)] for a in _list(c["at"])],
                       "dir": c.get("dir") or 0, "flow": c.get("flow"), "type": c.get("type")}
                if c.get("max_distance"):
                    row["max_distance"] = c["max_distance"] - (
                        1 if raw["type"] == "pipe-to-ground" else 0)
                if c.get("categories"):
                    row["categories"] = _list(c["categories"])
                conns.append(row)
            box = {"index": b["index"], "production": b.get("production"), "connections": conns}
            if b.get("filter"):
                box["filter"] = b["filter"]
            boxes.append(box)
        fb = {"type": raw["type"], "size": [raw["w"], raw["h"]], "boxes": boxes}
        if raw.get("boxes_off") and raw.get("crafting_categories") is not None:
            fb["boxes_need_fluid_recipe"] = True
        if raw.get("water_area"):
            fb["water_area"] = [_clean(v) for v in _list(raw["water_area"])]
    return cat, fb, facts


def _stack(x):
    out = {k: _clean(v) for k, v in x.items()}
    out.setdefault("type", "item")
    return out


def _recipe_rows(got):
    """The recipes read -> (catalog rows, facts rows)."""
    cat, facts = [], {}
    for r in _list(got.get("recipes")):
        row = {"name": r["name"], "category": r["category"], "energy": _clean(r["energy"]),
               "categories": _list(r.get("categories")) or [r["category"]],
               "enabled": bool(r.get("enabled")),
               "ingredients": [_stack(x) for x in _list(r.get("ingredients"))],
               "products": [_stack(x) for x in _list(r.get("products"))]}
        if r.get("hidden"):
            row["hidden"] = True
        cat.append(row)
        facts[r["name"]] = {"effects": _list(r.get("effects"))}
        if r.get("max_productivity") is not None:
            facts[r["name"]]["max_productivity"] = _clean(r["max_productivity"])
    return cat, facts


def _things(got):
    """The fluids, resources and fuels read -> facts sections."""
    fluids = {n: {"heat_capacity_j": _clean(f.get("heat_capacity")),
                  "default_temperature": _clean(f.get("default_temperature")),
                  "max_temperature": _clean(f.get("max_temperature"))}
              for n, f in sorted((got.get("fluids") or {}).items())}
    for n, f in (got.get("fluids") or {}).items():
        if f.get("fuel_value"):
            fluids[n]["fuel_value_j"] = _clean(f["fuel_value"])
    res = {}
    for n, r in sorted((got.get("resources") or {}).items()):
        results = _list(r.get("results"))
        row = {"mining_time": _clean(r["mining_time"]), "category": r.get("category"),
               "results": [x["name"] for x in results],
               "fluid_results": any(x.get("type") == "fluid" for x in results)}
        if r.get("infinite"):
            row["infinite"] = True
        if r.get("required_fluid"):
            row["required_fluid"] = r["required_fluid"]
            row["fluid_amount"] = _clean(r.get("fluid_amount"))
        res[n] = row
    fuels = {}
    for n, f in sorted((got.get("fuels") or {}).items()):
        fuels[n] = {"fuel_value_j": _clean(f["fuel_value"]), "category": f.get("category")}
        if f.get("burnt_result"):
            fuels[n]["burnt_result"] = f["burnt_result"]
    return fluids, res, fuels


def _ask(game, code: str, what: str):
    try:
        text = game.lua(code).strip()
    except Exception as e:
        raise RuntimeError(f"learn: {what}: {e}") from e
    try:
        return json.loads(text) if text else {}
    except ValueError:
        raise RuntimeError(f"learn: {what}: the game answered {text[:200]!r}") from None


def _base_path():
    from .catalog import DEFAULT_PATH
    return DEFAULT_PATH


# -- the reading ------------------------------------------------------------------------------------
def learn(game, names=(), *, recipes=None, mod=None, all_mods=False, base=None, how=None) -> dict:
    """Read the buildings ``names`` (entity or item names) from ``game`` -> the overlay dict
    (``learned``, ``entities``, ``recipes``, ``fluidboxes``, ``facts``; see :mod:`.learned`).

    ``recipes``: None takes every recipe of the buildings' crafting categories; an iterable of
    recipe names takes only those of them. ``mod`` / ``all_mods`` add every building a mod made.
    ``base``: the catalog without the overlay (what it already knows; default the base file).
    A name the game does not place as a building is listed in the overlay's ``unknown`` (which
    :func:`write` leaves out); nothing to learn -> an overlay with no rows."""
    from .catalog import Catalog
    base = base or Catalog.load(_base_path())
    sel = _ask(game, lua_select(names, mod, all_mods), "select")
    want, unknown = _list(sel.get("want")), _list(sel.get("unknown"))
    ov = {"version": sel.get("version"), "mods": _list(sel.get("mods")),
          "source": "fk catalog learn: the game's prototypes over RCON (fk.facts.learn)",
          "learned": {}, "entities": [], "recipes": [],
          "fluidboxes": {"entities": {}, "recipes": {}},
          "facts": {"entities": {}, "resources": {}, "fuels": {}, "fluids": {}, "recipes": {}},
          "unknown": unknown}
    raw = []
    for i in range(0, len(want), BATCH):
        raw += _list(_ask(game, lua_entities(want[i:i + BATCH]), "buildings").get("rows"))
    cats, products, rcats, fcats = set(), set(), set(), set()
    for x in raw:
        crow, fb, frow = rows(x, base)
        ov["entities"].append(crow)
        ov["facts"]["entities"][x["name"]] = frow
        if fb:
            ov["fluidboxes"]["entities"][x["name"]] = fb
        ov["learned"][x["name"]] = how or "fk catalog learn"
        cats.update(frow.get("crafting_categories") or ())
        products.update(crow.get("placed_by") or ())
        rcats.update(frow.get("resource_categories") or ())
        fcats.update(frow.get("fuel_categories") or ())
    if raw:
        only = None if recipes is None else sorted(recipes)
        got = _ask(game, lua_recipes(sorted(cats), sorted(products), mod, all_mods,
                                     sorted(rcats), sorted(fcats), only), "recipes")
        ov["recipes"], ov["facts"]["recipes"] = _recipe_rows(got)
        fl, res, fuels = _things(got)
        ov["facts"]["fluids"], ov["facts"]["resources"], ov["facts"]["fuels"] = fl, res, fuels
    return ov


def summary(ov, base=None) -> list:
    """What an overlay holds, one line a building, and what was new to the catalog."""
    from .catalog import Catalog
    base = base or Catalog.load(_base_path())
    out = []
    fbs = (ov.get("fluidboxes") or {}).get("entities") or {}
    fx = (ov.get("facts") or {}).get("entities") or {}
    for row in ov.get("entities") or ():
        n = row["name"]
        f = fx.get(n) or {}
        bits = [row["type"], f"{row['tile_width']}x{row['tile_height']}"]
        if row.get("crafting_speed") is not None:
            bits.append(f"speed {row['crafting_speed']:g}")
        if f.get("energy_w"):
            bits.append(f"{f['energy_w'] / 1000:g} kW {f.get('energy_source', '')}".rstrip())
        if n in fbs:
            bits.append(f"{len(fbs[n]['boxes'])} fluid boxes")
        if f.get("drop_vector"):
            bits.append(f"drops at {f['drop_vector'][0]:g},{f['drop_vector'][1]:g}")
        if f.get("base_effect"):
            bits.append("built-in " + ", ".join(f"{k} +{v:.0%}" for k, v in
                                                f["base_effect"].items()))
        if f.get("burner"):
            bits.append("burns " + "/".join(f.get("fuel_categories") or ()))
        new = "new" if not base.has_entity(n) else "updated"
        out.append(f"  {n}: {', '.join(bits)} ({new})")
    recs = ov.get("recipes") or ()
    new_r = sum(1 for r in recs if not base.has_recipe(r["name"]))
    out.insert(0, f"learned {len(ov.get('entities') or ())} building(s), {len(recs)} recipes "
                  f"({new_r} new), {len((ov.get('facts') or {}).get('resources') or {})} "
                  f"resources, {len((ov.get('facts') or {}).get('fuels') or {})} fuels")
    if ov.get("unknown"):
        out.append("not a building the game places: " + ", ".join(ov["unknown"]))
    return out


def _dump(path, data):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(data, fh, indent=1, sort_keys=True)
        fh.write("\n")


def write(path, ov) -> str:
    """Merge ``ov`` into the overlay file at ``path`` (made if missing; what is there stays,
    ``ov`` wins) -> the path."""
    path = os.path.abspath(path)
    old = learnedmod.load(path)
    new = {k: v for k, v in ov.items() if k != "unknown"}
    data = learnedmod.merge(old, new)
    data["entities"] = sorted(data.get("entities") or (), key=lambda r: r["name"])
    data["recipes"] = sorted(data.get("recipes") or (), key=lambda r: r["name"])
    _dump(path, data)
    return path


def show(path=None, name=None) -> list:
    """What the overlay at ``path`` (default :func:`learned.path`) holds; with ``name``, what the
    catalog knows of that entity and where from. -> lines."""
    from .catalog import Catalog
    from . import facts as factsmod
    path = path or learnedmod.path()
    ov = learnedmod.load(path) if path else None
    base = Catalog.load(_base_path())
    if not name:
        if not ov:
            return ["no overlay: the catalog is the base game's; "
                    "python tools/learn.py NAME reads a building from the game"]
        return [f"{path}: {', '.join(ov.get('mods') or ())}"] + summary(ov, base)
    cat = Catalog.load()
    if not cat.has_entity(name):
        return [f"{name}: not in the catalog; python tools/learn.py {name} reads it from the game"]
    row, f = cat.entity(name), factsmod.entity(name)
    where = "learned" if ov and name in (ov.get("learned") or {}) else "the base catalog"
    out = [f"{name}: {row['type']} {row['tile_width']}x{row['tile_height']} ({where})"]
    if row.get("crafting_speed") is not None:
        cats = f.get("crafting_categories") or ()
        n = sum(1 for r in cat.recipes() if r.get("category") in cats)
        out.append(f"  crafts at {row['crafting_speed']:g}: {', '.join(cats) or '?'} ({n} recipes)")
    out.append(f"  energy: {f.get('energy_source', '?')} {(f.get('energy_w') or 0) / 1000:g} kW"
               + (", burns " + "/".join(f.get("fuel_categories") or ()) if f.get("burner") else ""))
    out.append(f"  fluid boxes: {len(cat.fluid_boxes(name))}")
    if f.get("drop_vector"):
        out.append(f"  drops its output at {f['drop_vector'][0]:g},{f['drop_vector'][1]:g}")
    if f.get("base_effect"):
        out.append("  built-in effect: " + ", ".join(f"{k} +{v:.0%}" for k, v in
                                                     f["base_effect"].items()))
    return out


def forget(path, name) -> list:
    """NAME out of the overlay at ``path`` (its recipes stay) -> lines."""
    ov = learnedmod.load(path) if path else None
    if not ov or name not in (ov.get("learned") or {}):
        return [f"{name}: not learned here"]
    ov = json.loads(json.dumps(ov))
    ov["learned"].pop(name)
    ov["entities"] = [r for r in ov.get("entities") or () if r["name"] != name]
    for sec in (ov.get("fluidboxes") or {}, ov.get("facts") or {}):
        (sec.get("entities") or {}).pop(name, None)
    _dump(path, ov)
    return [f"{name}: forgotten (its recipes stay in {os.path.basename(path)})"]


# TEST: C3 a learned machine's row equals the catalog's own row for the same entity

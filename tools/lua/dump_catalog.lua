-- Read the running game's prototypes as the toolkit's catalog (catalog.json and fluidboxes.json),
-- for any mod set. tools/read_catalog.py sends this file over RCON in short calls, each with a
-- MODE (the @MODE@ below) and, for "entities", a slice FROM..TO of the sorted placeable names:
--   count     how many placeable entities there are (printed)
--   prepare   generates the lab chunks the live reads stand on
--   entities  rows and fluid boxes for names FROM..TO, written to script-output/fk/read-catalog-ents.json
--   recipes   every recipe, written to script-output/fk/read-catalog-recipes.json
-- Entities: every placeable prototype (an item places it) and the robots. Each is also built once
-- on the lab surface to read what only a live entity shows: its circuit connectors and whether its
-- fluid boxes stay off until it has a fluid recipe. Recipes: all of them, products with their
-- probabilities. Fluid boxes: the static ones per entity (a recipe's live boxes are the
-- catalog's recipe rule, or measured and carried by the tool).
local MODE, FROM, TO = '@MODE@', @FROM@, @TO@
local W = 60 -- J/tick to W

local function try(f, ...)
  local ok, v = pcall(f, ...)
  -- JSON has no inf or nan (the energy interface draws without limit)
  if ok and not (type(v) == "number" and (v ~= v or v == math.huge or v == -math.huge)) then return v end
end

local function box(p)
  local b = p.collision_box
  return { b.left_top.x, b.left_top.y, b.right_bottom.x, b.right_bottom.y }
end

local function energy(p)
  local e = {}
  local el = p.electric_energy_source_prototype
  -- a burner generator has both: it is a burner that makes electricity
  if el and not p.burner_prototype then
    e.source = "electric"
    e.usage_w = try(function() return p.get_max_energy_usage() * W end)
    e.drain_w = (el.drain or 0) * W
    e.priority = el.usage_priority
    local out = try(function() return p.get_max_energy_production() end)
    if out and out > 0 then e.output_w = out * W end
  elseif p.burner_prototype then
    e.source = "burner"
    e.usage_w = try(function() return p.get_max_energy_usage() * W end)
    local out = try(function() return p.get_max_energy_production() end)
    if out and out > 0 then e.output_w = out * W end
    e.fuel_categories = try(function() local t = {} for k in pairs(p.burner_prototype.fuel_categories) do t[#t + 1] = k end return t end)
  elseif p.heat_energy_source_prototype then
    e.source = "heat"
    e.usage_w = try(function() return p.get_max_energy_usage() * W end)
  elseif p.fluid_energy_source_prototype then
    e.source = "fluid"
    e.usage_w = try(function() return p.get_max_energy_usage() * W end)
  elseif p.void_energy_source_prototype then
    e.source = "void"
  end
  return e
end

local function keys(t)
  local out = {}
  for k in pairs(t or {}) do out[#out + 1] = k end
  table.sort(out)
  return out
end


local function placeable_names()
  local names = {}
  for name, p in pairs(prototypes.entity) do
    local placed = p.items_to_place_this
    if (placed and #placed > 0) or p.type == "construction-robot" or p.type == "logistic-robot" then
      names[#names + 1] = name
    end
  end
  table.sort(names)
  return names
end

local surface = game.get_surface("lab")
local force = game.forces["lab"]
local SX, SY, GRID = -98, 600, 14   -- where live entities stand: one per 14 x 14 cell

if MODE == "count" then
  rcon.print(#placeable_names())
  return
end

if MODE == "prepare" then
  surface.request_to_generate_chunks({ 0, SY }, 5)
  surface.force_generate_chunk_requests()
  rcon.print("ok")
  return
end

-- what only a live entity shows
local function live(p, k)
  local out = {}
  local e = try(function()
    return surface.create_entity({ name = p.name, position = { SX + GRID * (k % 14) + 0.5, SY + GRID * math.floor(k / 14) + 0.5 },
                                   force = force, raise_built = false })
  end)
  if not e then return out end
  out.connectors = try(function()
    local c = {}
    for id in pairs(e.get_wire_connectors(true)) do c[#c + 1] = id end
    table.sort(c)
    return c
  end)
  e.destroy()
  return out
end

if MODE == "entities" then
local names = placeable_names()
local entities, fluid_entities = {}, {}
for i = FROM, math.min(TO, #names) do
  local name = names[i]
  local p = prototypes.entity[name]
  local placed = p.items_to_place_this
    local row = {
      name = name, type = p.type, tile_width = p.tile_width, tile_height = p.tile_height,
      collision_box = box(p), energy = energy(p),
      placed_by = {},
    }
    for _, it in pairs(placed or {}) do row.placed_by[#row.placed_by + 1] = it.name end
    if p.crafting_categories then
      row.crafting_speed = try(function() return p.get_crafting_speed() end) or p.crafting_speed
      row.crafting_categories = keys(p.crafting_categories)
    end
    if p.belt_speed then row.belt_speed = p.belt_speed end
    if p.max_underground_distance then row.max_distance = p.max_underground_distance end
    if p.mining_speed then
      row.mining_speed = p.mining_speed
      row.resource_categories = keys(p.resource_categories)
      row.mining_radius = try(function() return p.get_mining_drill_radius() end) or p.mining_drill_radius
    end
    if p.type == "electric-pole" then
      row.supply_area_distance = try(function() return p.get_supply_area_distance() end) or p.supply_area_distance
      row.max_wire_distance = try(function() return p.get_max_wire_distance() end) or p.max_wire_distance
    end
    if p.type == "roboport" then
      row.logistic_radius = p.logistic_radius
      row.construction_radius = p.construction_radius
    end
    if p.type == "inserter" then
      row.rotation_speed = try(function() return p.get_inserter_rotation_speed() end) or p.inserter_rotation_speed
      row.extension_speed = try(function() return p.get_inserter_extension_speed() end) or p.inserter_extension_speed
      row.bulk = p.bulk or false
      row.stack_size_bonus = p.inserter_stack_size_bonus or 0
      row.filter_count = p.filter_count or 0
    end
    if (p.module_inventory_size or 0) > 0 then row.module_slots = p.module_inventory_size end
    local l = live(p, i - FROM)
    row.circuit = { connectors = l.connectors, wire_reach = try(function() return p.get_max_circuit_wire_distance() end) }
    if row.circuit.wire_reach == 0 then row.circuit.wire_reach = nil end
    entities[#entities + 1] = row

    if #p.fluidbox_prototypes > 0 then
      local boxes = {}
      for _, fb in pairs(p.fluidbox_prototypes) do
        local b = { index = fb.index, production = fb.production_type, connections = {} }
        if fb.filter then b.filter = fb.filter.name end
        for _, c in pairs(fb.pipe_connections) do
          local at = {}
          for k = 1, 4 do
            local pos = c.positions and c.positions[k]
            at[k] = pos and { pos.x, pos.y } or { 0, 0 }
          end
          local cats = try(function() return c.connection_category end)
          if type(cats) == "string" then cats = { cats } end
          if cats and #cats == 1 and cats[1] == "default" then cats = nil end
          b.connections[#b.connections + 1] = {
            at = at, dir = c.direction or 0, flow = c.flow_direction, type = c.connection_type,
            max_distance = c.max_underground_distance ~= 0 and c.max_underground_distance or nil,
            categories = cats,
          }
        end
        boxes[#boxes + 1] = b
      end
      table.sort(boxes, function(a, b) return a.index < b.index end)
      local frow = { type = p.type, size = { p.tile_width, p.tile_height }, boxes = boxes }
      -- 2.1 has no LuaEntity.fluidbox: the prototype says whether the boxes stay off (and agrees
      -- with 2.0's live read)
      local off = try(function() return p.fluid_boxes_off_when_no_fluid_recipe end)
      if off and p.crafting_categories then frow.boxes_need_fluid_recipe = true end
      -- a drill whose boxes are all inputs (the electric mining drill's: sulfuric acid, for uranium ore)
      -- has them live only on a resource that needs a fluid
      if p.type == "mining-drill" then
        local none_out = #boxes > 0
        for _, b in ipairs(boxes) do if b.production == "output" then none_out = false end end
        if none_out then frow.boxes_need_fluid_resource = true end
      end
      -- an offshore pump's area that must be water (its tile_buildability_rules), for it facing N
      for _, rule in pairs(try(function() return p.tile_buildability_rules end) or {}) do
        local req = rule.required_tiles and rule.required_tiles.layers
        if req and req.water_tile then
          local a = rule.area
          frow.water_area = { a.left_top.x, a.left_top.y, a.right_bottom.x, a.right_bottom.y }
        end
      end
      fluid_entities[name] = frow
    end
end
helpers.write_file("fk/read-catalog-ents.json", helpers.table_to_json({ entities = entities, fluids = fluid_entities }), false)
rcon.print(#entities)
return
end

if MODE == "recipes" then
local function stack(list)
  local out = {}
  for _, r in pairs(list or {}) do
    local row = { name = r.name, type = r.type, amount = r.amount }
    if r.amount_min then row.amount_min = r.amount_min; row.amount_max = r.amount_max end
    -- 2.1 gives a product's chance as independent_probability and a shared roll's share of it,
    -- shared_probability {min, max} (2.0: probability): the chance is their product
    local pr = r.probability
    if pr == nil and (r.independent_probability or r.shared_probability) then
      local sh = r.shared_probability
      pr = (r.independent_probability or 1) * (sh and (sh.max - sh.min) or 1)
      pr = math.floor(pr * 1e9 + 0.5) / 1e9
    end
    if pr and pr ~= 1 then row.probability = pr end
    if r.fluidbox_index and r.fluidbox_index ~= 0 then row.fluidbox_index = r.fluidbox_index end
    if r.temperature then row.temperature = r.temperature end
    out[#out + 1] = row
  end
  return out
end

local recipes = {}
for name, r in pairs(prototypes.recipe) do
  if not r.parameter then
    recipes[#recipes + 1] = {
      name = name, category = try(function() return r.category end) or (try(function() return r.categories end) or {})[1], energy = r.energy,
      categories = try(function() return r.categories end),
      enabled = r.enabled or false,   -- the prototype's: enabled from the start of a game
      hidden = r.hidden or nil,
      ingredients = stack(r.ingredients), products = stack(r.products),
    }
  end
end
-- recipes stay in the game's own order (prototypes.recipe): where several recipes make one item,
-- a reader that takes the first takes the game's first


helpers.write_file("fk/read-catalog-recipes.json", helpers.table_to_json(recipes), false)
rcon.print(#recipes)
return
end

rcon.print("unknown mode " .. MODE)

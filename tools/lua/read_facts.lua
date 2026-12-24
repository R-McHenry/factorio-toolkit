-- What tools/read_facts.py asks of the game, one MODE per RCON call (the @MODE@ below); each
-- answer is a file in script-output/fk (an RCON reply is one packet). Nothing is registered.
--   entities       every placeable entity: size, box, energy, crafting, mining, belts, poles, inserters ...
--   things         resources, fuels, modules, qualities, fluids, recipes (allowed effects ...), mods
--   products       every recipe's products, for their probability
--   spoils         every item that spoils: its spoil time in ticks and what it becomes
--   types          every entity prototype: its type, placeable?, electric?
--   groups         every entity prototype's fast_replaceable_group and collision box
--   create         the entities named in @NAMES@ are created one at a time on the lab surface (at
--                  SX, SY) and destroyed: their wire connectors and whether a condition can enable them
--   signals_set    every candidate signal into one constant combinator, wired to a pole
--   signals_read   what that combinator puts on its wire, some ticks later
--   clean          destroys the combinator and the pole
--   prepare        generates the lab chunks the live reads stand on
local MODE, NAMES, SX, SY = '@MODE@', @NAMES@, 0, 900

local function g(o, k) local ok, v = pcall(function() return o[k] end) if ok then return v end end
local function m(o, k, ...) local a = {...} local ok, v = pcall(function() return o[k](table.unpack(a)) end) if ok then return v end end
local function keys(t) local out = {} if type(t) == 'table' then for k, v in pairs(t) do if v then out[#out + 1] = k end end end table.sort(out) return out end
local function save(name, t) helpers.write_file('fk/read-facts-' .. name .. '.json', helpers.table_to_json(t), false) end
local s = game.get_surface('lab')

if MODE == 'prepare' then
  s.request_to_generate_chunks({SX, SY}, 5)
  s.force_generate_chunk_requests()
  rcon.print('ok')
  return
end

if MODE == 'entities' then
  local rows = {}
  for name, p in pairs(prototypes.entity) do
    local items = g(p, 'items_to_place_this')
    if items and #items > 0 then
      local cb = p.collision_box
      local r = {name = name, type = p.type, tile_width = p.tile_width, tile_height = p.tile_height,
        collision_box = {cb.left_top.x, cb.left_top.y, cb.right_bottom.x, cb.right_bottom.y},
        order = p.order, hidden = p.hidden}
      local placed = {} for _, it in pairs(items) do placed[#placed + 1] = it.name end
      r.placed_by = placed
      local e = {}
      local es = g(p, 'electric_energy_source_prototype')
      if es then e.source = 'electric' e.priority = g(es, 'usage_priority') e.drain = g(es, 'drain')
        e.buffer = g(es, 'buffer_capacity') end
      local bp = g(p, 'burner_prototype')
      if bp then e.source = 'burner' e.fuel_categories = keys(g(bp, 'fuel_categories'))
        e.effectivity = g(bp, 'effectivity') end
      if g(p, 'heat_energy_source_prototype') then e.source = 'heat' end
      if g(p, 'fluid_energy_source_prototype') then e.source = 'fluid' end
      if g(p, 'void_energy_source_prototype') then e.source = 'void' end
      e.max_usage = m(p, 'get_max_energy_usage') e.usage = g(p, 'energy_usage')
      e.max_production = m(p, 'get_max_energy_production') e.power_output = m(p, 'get_max_power_output')
      r.energy = e
      r.circuit_reach = m(p, 'get_max_circuit_wire_distance')
      r.crafting_speed = m(p, 'get_crafting_speed')
      local rs = m(p, 'get_researching_speed') or g(p, 'researching_speed')
      if r.crafting_speed or rs then
        local by = {}
        for qn, _ in pairs(prototypes.quality) do
          if qn ~= 'quality-unknown' then
            by[qn] = r.crafting_speed and m(p, 'get_crafting_speed', qn) or m(p, 'get_researching_speed', qn)
          end
        end
        r.speed_by_quality = by
      end
      r.module_slots_quality_bonus = g(p, 'module_slots_quality_bonus')
      local er = g(p, 'effect_receiver')
      if er and er.base_effect and next(er.base_effect) then r.base_effect = er.base_effect end
      r.quality_affects_module_slots = g(p, 'quality_affects_module_slots')
      r.crafting_categories = g(p, 'crafting_categories') and keys(p.crafting_categories)
      r.mining_speed = g(p, 'mining_speed') r.mining_drill_radius = g(p, 'mining_drill_radius')
      if p.type == 'mining-drill' then r.filter_count = g(p, 'filter_count') end
      local dv = g(p, 'vector_to_place_result') if dv then r.drop_vector = {dv.x or dv[1], dv.y or dv[2]} end
      r.resource_categories = g(p, 'resource_categories') and keys(p.resource_categories)
      r.belt_speed = g(p, 'belt_speed') r.max_distance = g(p, 'max_underground_distance')
      if p.type == 'electric-pole' then r.supply_area_distance = m(p, 'get_supply_area_distance')
        r.max_wire_distance = m(p, 'get_max_wire_distance') end
      if p.type == 'inserter' then r.rotation_speed = m(p, 'get_inserter_rotation_speed')
        r.extension_speed = m(p, 'get_inserter_extension_speed') r.bulk = g(p, 'bulk')
        r.stack_size_bonus = g(p, 'inserter_stack_size_bonus') r.filter_count = g(p, 'filter_count')
        local pk = g(p, 'inserter_pickup_position') if pk then r.pickup = {pk.x or pk[1], pk.y or pk[2]} end end
      if p.type == 'beacon' then r.distribution_effectivity = g(p, 'distribution_effectivity')
        r.effectivity_per_quality_level = g(p, 'distribution_effectivity_bonus_per_quality_level')
        r.profile = g(p, 'profile') r.beacon_counter = g(p, 'beacon_counter')
        r.supply_area_distance = m(p, 'get_supply_area_distance') end
      if p.type == 'roboport' then r.logistic_radius = g(p, 'logistic_radius')
        r.construction_radius = g(p, 'construction_radius') end
      r.module_slots = g(p, 'module_inventory_size')
      r.allowed_effects = g(p, 'allowed_effects') and keys(p.allowed_effects)
      r.allowed_module_categories = g(p, 'allowed_module_categories') and keys(p.allowed_module_categories)
      r.target_temperature = g(p, 'target_temperature') r.maximum_temperature = g(p, 'maximum_temperature')
      r.fluid_usage_per_tick = g(p, 'fluid_usage_per_tick') or m(p, 'get_fluid_usage_per_tick')
      r.neighbour_bonus = g(p, 'neighbour_bonus')
      r.researching_speed = rs
      rows[#rows + 1] = r
    end
  end
  save('entities', rows)
  rcon.print(#rows)
  return
end

if MODE == 'things' then
  local res, fuels, mods, fluids, recipes = {}, {}, {}, {}, {}
  for name, p in pairs(prototypes.get_entity_filtered{{filter = 'type', type = 'resource'}}) do
    local mp = p.mineable_properties
    local out = {}
    for _, pr in pairs(mp.products or {}) do out[#out + 1] = {name = pr.name, type = pr.type} end
    res[name] = {mining_time = mp.mining_time, category = g(p, 'resource_category'),
      infinite = g(p, 'infinite_resource'), required_fluid = mp.required_fluid,
      fluid_amount = mp.fluid_amount, results = out, order = p.order}
  end
  for name, p in pairs(prototypes.item) do
    local fv = g(p, 'fuel_value')
    if fv and fv > 0 then
      -- 2.1 replaced fuel_category with fuel_categories (a set): the first by name, as before
      local fc = g(p, 'fuel_category')
      if not fc then
        local fl = {}
        for k, v in pairs(g(p, 'fuel_categories') or {}) do fl[#fl + 1] = type(k) == 'string' and k or v end
        table.sort(fl) fc = fl[1]
      end
      fuels[name] = {fuel_value = fv, category = fc,
        burnt_result = g(p, 'burnt_result') and p.burnt_result.name or nil, order = p.order}
    end
    if p.type == 'module' then
      local byq = {}
      for qn, _ in pairs(prototypes.quality) do
        if qn ~= 'quality-unknown' then byq[qn] = m(p, 'get_module_effects', qn) or {} end
      end
      mods[name] = {category = g(p, 'category'), tier = g(p, 'tier'), effects = g(p, 'module_effects') or {},
        effects_by_quality = byq, order = p.order}
    end
  end
  local quals = {}
  -- a roll stops at the highest quality the force has unlocked: the reader's own server unlocks them all
  for qn, _ in pairs(prototypes.quality) do pcall(function() game.forces.lab.unlock_quality(qn) end) end
  for name, q in pairs(prototypes.quality) do
    if name ~= 'quality-unknown' then
      local r = {level = q.level, order = q.order, hidden = q.hidden,
        next = g(q, 'next') and q.next.name or nil, previous = g(q, 'previous') and q.previous.name or nil}
      for _, k in pairs({'next_probability', 'chain_probability', 'previous_probability',
          'previous_chain_probability', 'default_multiplier', 'crafting_machine_speed_multiplier',
          'crafting_machine_energy_usage_multiplier', 'crafting_machine_module_slots_bonus',
          'mining_drill_module_slots_bonus', 'beacon_module_slots_bonus', 'lab_module_slots_bonus',
          'lab_research_speed_multiplier', 'inserter_speed_multiplier', 'mining_drill_resource_drain_multiplier',
          'beacon_power_usage_multiplier', 'science_pack_drain_multiplier', 'module_speed_multiplier',
          'module_productivity_multiplier', 'module_quality_multiplier', 'module_consumption_multiplier',
          'module_pollution_multiplier'}) do r[k] = g(q, k) end
      local rolls = {}
      for _, e in pairs({0.01, 0.1, 0.25, 1}) do
        local ok, v = pcall(function() return q.get_roll_chances(e, 'lab') end)
        if ok then rolls[#rolls + 1] = {effect = e, chances = v} end
      end
      r.rolls = rolls
      quals[name] = r
    end
  end
  for name, p in pairs(prototypes.fluid) do
    fluids[name] = {heat_capacity = p.heat_capacity, default_temperature = p.default_temperature,
      max_temperature = p.max_temperature, fuel_value = p.fuel_value, hidden = p.hidden}
  end
  for name, p in pairs(prototypes.recipe) do
    local qx = {}
    for i, ing in pairs(p.ingredients or {}) do
      if ing.type == 'item' then
        local iq = m(p, 'get_ingredient_quality', i, 'rare')
        if iq and iq.name ~= 'rare' then qx[#qx + 1] = {ingredient = ing.name, at_rare = iq.name} end
      end
    end
    for i, pr in pairs(p.products or {}) do
      if pr.type == 'item' then
        local pq = m(p, 'get_product_quality', i, 'rare')
        if pq and pq.name ~= 'rare' then qx[#qx + 1] = {product = pr.name, at_rare = pq.name} end
        if pr.affected_by_quality == false then qx[#qx + 1] = {product = pr.name, rolls = false} end
      end
    end
    local cl = {}
    for k, v in pairs(g(p, 'categories') or {}) do cl[#cl + 1] = type(k) == 'string' and k or v end
    if #cl == 0 and g(p, 'category') then cl[1] = p.category end
    table.sort(cl)
    recipes[name] = {effects = keys(g(p, 'allowed_effects')), max_productivity = g(p, 'maximum_productivity'),
      category = cl[1], categories = cl, hidden = p.hidden,
      can_set_quality = g(p, 'can_set_quality'), quality = qx,
      allowed_module_categories = g(p, 'allowed_module_categories') and keys(p.allowed_module_categories),
      hidden_from_player_crafting = g(p, 'hidden_from_player_crafting')}
  end
  local wire_ids = {}
  for k, v in pairs(defines.wire_connector_id) do wire_ids[k] = v end
  -- what the player's own hands do: the recipes they craft, how fast they mine
  local ch, character = prototypes.entity['character'], nil
  if ch then
    character = {crafting_categories = keys(g(ch, 'crafting_categories')), mining_speed = g(ch, 'mining_speed')}
  end
  save('things', {character = character, resources = res, fuels = fuels, modules = mods, fluids = fluids, recipes = recipes,
    qualities = quals, mods = script.active_mods, wire_ids = wire_ids})
  rcon.print('ok')
  return
end

if MODE == 'products' then
  local out = {}
  for name, p in pairs(prototypes.recipe) do
    local rows = {}
    for _, pr in pairs(p.products or {}) do
      rows[#rows + 1] = {name = pr.name, type = pr.type, amount = pr.amount, amount_min = pr.amount_min,
        amount_max = pr.amount_max, probability = pr.probability or ((pr.independent_probability or pr.shared_probability) and (pr.independent_probability or 1) * (pr.shared_probability and (pr.shared_probability.max - pr.shared_probability.min) or 1)) or nil,
        extra_count_fraction = pr.extra_count_fraction, ignored_by_productivity = pr.ignored_by_productivity}
    end
    out[name] = rows
  end
  save('products', out)
  rcon.print('ok')
  return
end

if MODE == 'spoils' then
  local out = {}
  for name, p in pairs(prototypes.item) do
    local ticks = m(p, 'get_spoil_ticks') or g(p, 'spoil_ticks')
    if ticks and ticks > 0 then
      local res = g(p, 'spoil_result')
      out[name] = {ticks = ticks, result = res and res.name or nil}
    end
  end
  save('spoils', out)
  rcon.print('ok')
  return
end

if MODE == 'types' then
  local out = {}
  for name, p in pairs(prototypes.entity) do
    local row = out[p.type]
    if not row then row = {placeable = {}, electric = {}, others = 0} out[p.type] = row end
    local items = g(p, 'items_to_place_this')
    if items and #items > 0 then
      row.placeable[#row.placeable + 1] = name
      if g(p, 'electric_energy_source_prototype') then row.electric[#row.electric + 1] = name end
    else
      row.others = row.others + 1
    end
  end
  for _, row in pairs(out) do table.sort(row.placeable) table.sort(row.electric) end
  save('types', out)
  rcon.print('ok')
  return
end

if MODE == 'groups' then
  local out = {}
  for name, p in pairs(prototypes.entity) do
    local grp = g(p, 'fast_replaceable_group')
    local cb = g(p, 'collision_box')
    if grp and cb then
      out[name] = {grp, string.format('%.3f,%.3f,%.3f,%.3f', cb.left_top.x, cb.left_top.y, cb.right_bottom.x, cb.right_bottom.y)}
    end
  end
  save('groups', out)
  rcon.print('ok')
  return
end

if MODE == 'create' then
  local out = {}
  for i, name in ipairs(NAMES) do
    local x, y = SX + 20 + (i - 1) % 16 * 20, SY + 40 + math.floor((i - 1) / 16) * 20
    local ok, e = pcall(function() return s.create_entity{name = name, position = {x, y}, force = 'lab'} end)
    local r = {name = name, created = ok and e ~= nil}
    if ok and e then
      local got = {}
      local cs = m(e, 'get_wire_connectors', true) or {}
      for id, _ in pairs(cs) do got[#got + 1] = id end
      table.sort(got)
      r.connectors = got
      local cb = m(e, 'get_or_create_control_behavior')
      r.enable = cb ~= nil and pcall(function() cb.circuit_enable_disable = true end)
      e.destroy()
    else r.error = tostring(e) end
    out[#out + 1] = r
  end
  save('conn', out)
  rcon.print(#out)
  return
end

if MODE == 'signals_set' then
  local cc = s.create_entity{name = 'constant-combinator', position = {SX + 0.5, SY + 0.5}, force = 'lab'}
  local pole = s.create_entity{name = 'small-electric-pole', position = {SX + 2.5, SY + 0.5}, force = 'lab'}
  cc.get_wire_connector(defines.wire_connector_id.circuit_red, true).connect_to(
    pole.get_wire_connector(defines.wire_connector_id.circuit_red, true))
  local cb = cc.get_or_create_control_behavior()
  local sec = cb.get_section(1) or cb.add_section()
  local slot, n = 0, 0
  local took, refused = {}, {}
  local function try(t, name)
    if slot >= 1000 then sec = cb.add_section() slot = 0 end
    local ok = pcall(function() sec.set_slot(slot + 1, {value = {type = t, name = name, quality = 'normal'}, min = 1}) end)
    if ok then slot = slot + 1 n = n + 1 took[#took + 1] = {t, name} else refused[#refused + 1] = {t, name} end
  end
  local sets = {item = prototypes.item, fluid = prototypes.fluid, virtual = prototypes.virtual_signal,
    recipe = prototypes.recipe, entity = prototypes.entity, quality = prototypes.quality,
    ['space-location'] = prototypes.space_location, ['asteroid-chunk'] = prototypes.asteroid_chunk}
  local special = {}
  for t, set in pairs(sets) do
    for name, p in pairs(set) do try(t, name) end
  end
  for name, p in pairs(prototypes.virtual_signal) do if p.special then special[#special + 1] = name end end
  save('signals-set', {took = took, refused = refused, special = special, tick = game.tick})
  rcon.print(n)
  return
end

if MODE == 'signals_read' then
  local cc = s.find_entity('constant-combinator', {SX + 0.5, SY + 0.5})
  local net = cc.get_circuit_network(defines.wire_connector_id.circuit_red)
  local seen = {}
  for _, sg in pairs(net and net.signals or {}) do
    seen[#seen + 1] = {sg.signal.type or 'item', sg.signal.name, sg.signal.quality or 'normal', sg.count}
  end
  save('signals-read', {seen = seen, tick = game.tick})
  rcon.print(#seen)
  return
end

if MODE == 'clean' then
  for _, n in ipairs({'constant-combinator', 'small-electric-pole'}) do
    for _, e in pairs(s.find_entities_filtered{name = n, area = {{SX - 2, SY - 2}, {SX + 6, SY + 2}}}) do e.destroy() end
  end
  rcon.print('ok')
  return
end
rcon.print('unknown mode ' .. MODE)

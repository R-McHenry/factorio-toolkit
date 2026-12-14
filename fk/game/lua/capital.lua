-- fk-capital: the capital read (pass 51): raw counts of what the force owns, over its whole
-- surface. Reads only: nothing is written to the world and nothing is registered (X15).
-- Replies JSON {tick, crafters, groups, units, infra, items, air, ports, research}, or 'file'
-- after writing that JSON to script-output @FILE@ when it is not nil.
local f = game.forces[@FORCE@]
local s = game.get_surface(@SURFACE@)
if not f or not s then rcon.print('no force or surface') return end
local D = defines.inventory
local SN = {}
for k, v in pairs(defines.entity_status) do SN[v] = k end
local function set(...)
  local t = {}
  for i = 1, select('#', ...) do local v = select(i, ...) if v ~= nil then t[v] = true end end
  return t
end
local CRAFT = set('assembling-machine', 'furnace', 'rocket-silo')
local UNIT = set('mining-drill', 'lab', 'beacon')
local CHEST = set('container', 'logistic-container', 'infinity-container', 'linked-container')
local BELT = set('transport-belt', 'underground-belt', 'splitter', 'loader', 'loader-1x1',
  'linked-belt', 'lane-splitter')
local SKIP = set('entity-ghost', 'tile-ghost', 'item-request-proxy', 'construction-robot',
  'logistic-robot', 'item-entity', 'character-corpse', 'corpse', 'resource',
  'deconstructible-tile-proxy', 'highlight-box', 'flying-text', 'smoke-with-trigger',
  'projectile', 'explosion', 'fire', 'sticker', 'stream', 'particle-source', 'speech-bubble')
local CIN = set(D.crafter_input, D.assembling_machine_input, D.furnace_source)
local COUT = set(D.crafter_output, D.assembling_machine_output, D.furnace_result,
  D.rocket_silo_result)
local LIN = set(D.lab_input)
local ROBOTS = D.roboport_robot
local items = {chests = {}, belts = {}, inputs = {}, outputs = {}, hands = {}, cargo = {},
  ground = {}, other = {}}
local crafters, groups, gindex, units, uindex, infra, air, ports = {}, {}, {}, {}, {}, {}, {}, {}
local function key(name, quality)
  if quality and type(quality) ~= 'string' then quality = quality.name end
  if quality and quality ~= 'normal' then return name .. '@' .. quality end
  return name
end
local function add(into, k, n) into[k] = (into[k] or 0) + n end
local function contents(into, inv)
  for _, it in pairs(inv.get_contents()) do add(into, key(it.name, it.quality), it.count) end
end
local function stack(into, st)
  if st and st.valid_for_read then add(into, key(st.name, st.quality), st.count) end
end
local function status(into, e)
  local n = e.status and (SN[e.status] or tostring(e.status)) or 'none'
  add(into, n, 1)
end
for _, e in pairs(s.find_entities_filtered{force = f}) do
  local t = e.type
  if not SKIP[t] then
    local craft, unit = CRAFT[t], UNIT[t]
    local mi = (craft or unit) and e.get_module_inventory() or nil
    local mx = mi and mi.index or -1
    local chest = CHEST[t] and items.chests[e.name]
    if CHEST[t] and not chest then chest = {} items.chests[e.name] = chest end
    for i = 1, e.get_max_inventory_index() do
      if i ~= mx then
        local inv = e.get_inventory(i)
        if inv and inv.valid and not inv.is_empty() then
          local into = items.other
          if chest then into = chest
          elseif t == 'roboport' and i == ROBOTS then into = ports
          elseif craft and CIN[i] then into = items.inputs
          elseif craft and COUT[i] then into = items.outputs
          elseif t == 'lab' and LIN[i] then into = items.inputs end
          contents(into, inv)
        end
      end
    end
    if BELT[t] then
      for l = 1, e.get_max_transport_line_index() do
        for _, it in pairs(e.get_transport_line(l).get_contents()) do
          add(items.belts, key(it.name, it.quality), it.count)
        end
      end
    end
    if t == 'inserter' then stack(items.hands, e.held_stack) end
    if craft then
      local rc, en
      local ok, r = pcall(e.get_recipe)
      if ok and r then rc, en = r.name, r.energy
      elseif t == 'furnace' and e.previous_recipe then
        local n = e.previous_recipe.name
        if type(n) ~= 'string' then n = n.name end
        local p = prototypes.recipe[n]
        rc, en = n, p and p.energy
      end
      local gk = e.name .. '|' .. (rc or '')
      local g = gindex[gk]
      if not g then
        g = {name = e.name, recipe = rc, energy = en, count = 0, status = {}, modules = {}}
        groups[#groups + 1] = g
        g.i = #groups
        gindex[gk] = g
      end
      g.count = g.count + 1
      status(g.status, e)
      if mi and mi.valid then contents(g.modules, mi) end
      crafters[#crafters + 1] = {g.i, e.unit_number, e.products_finished, e.crafting_speed}
    elseif unit then
      local u = uindex[e.name]
      if not u then
        u = {name = e.name, type = t, count = 0, status = {}, modules = {}}
        units[#units + 1] = u
        uindex[e.name] = u
      end
      u.count = u.count + 1
      status(u.status, e)
      if mi and mi.valid then contents(u.modules, mi) end
    elseif t ~= 'character' then
      add(infra, e.name, 1)
    end
  end
end
for _, e in pairs(s.find_entities_filtered{force = f, type = {'construction-robot', 'logistic-robot'}}) do
  add(air, e.name, 1)
  local inv = e.get_inventory(D.robot_cargo)
  if inv and inv.valid then contents(items.cargo, inv) end
end
for _, e in pairs(s.find_entities_filtered{type = 'item-entity'}) do stack(items.ground, e.stack) end
local done = {}
for name, t in pairs(f.technologies) do if t.researched then done[#done + 1] = name end end
table.sort(done)
local cur = f.current_research
local out = {tick = game.tick, crafters = crafters, groups = groups, units = units, infra = infra,
  items = items, air = air, ports = ports,
  research = {researched = done, current = cur and cur.name or '', progress = f.research_progress or 0}}
local text = helpers.table_to_json(out)
if @FILE@ then
  helpers.write_file(@FILE@, text, false)
  rcon.print('file')
else
  rcon.print(text)
end

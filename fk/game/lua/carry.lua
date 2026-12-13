-- Robots carry items into or out of an entity (X18): the game's own item request on it. @ITEM@,
-- @N@ of it, @WAY@ 'in' or 'out', on whatever of the force stands on tile (@X@, @Y@) (named
-- @NAME@ when given; nil: any), into or out of inventory @INV@ (a defines.inventory name, nil:
-- the entity's kind picks it), from slot @SLOT@ on (0-based, as an insert plan counts; nil: any
-- slot). 'in' with only a ghost standing goes on the ghost's insert plan. Only asks: robots take
-- the items from the network or to it, and the request waits. Replies JSON {ok, name, x, y, d,
-- inventory, asked, room, stock, reach, ghost, had} or {ok = false, why}.
local s, f = game.get_surface(@SURFACE@), game.forces[@FORCE@]
local function out(t) rcon.print(helpers.table_to_json(t)) end
if not s or not f then out{ok = false, why = 'no surface or force'} return end
local item, n, want, invname, way, slot = @ITEM@, @N@, @NAME@, @INV@, @WAY@, @SLOT@
local ip = prototypes.item[item]
if not ip then out{ok = false, why = 'no item ' .. item} return end
local at = {@X@ + 0.5, @Y@ + 0.5}
local SKIP = {['entity-ghost'] = true, ['item-request-proxy'] = true, ['tile-ghost'] = true,
  resource = true, ['item-entity'] = true, character = true, ['construction-robot'] = true,
  ['logistic-robot'] = true}
local e, ghost
for _, c in pairs(s.find_entities_filtered{position = at, force = f}) do
  if not SKIP[c.type] and (not want or c.name == want) then e = c break end
end
if not e then
  for _, c in pairs(s.find_entities_filtered{position = at, force = f, type = 'entity-ghost'}) do
    if not want or c.ghost_name == want then ghost = c break end
  end
end
if not e and not ghost then
  out{ok = false, why = 'nothing of the force stands at ' .. @X@ .. ',' .. @Y@ .. (want and (' named ' .. want) or '') .. ', not even a ghost'} return
end
if way == 'out' and not e then out{ok = false, why = 'only a ghost stands there: it holds nothing to take out'} return end
local t = e and e.type or ghost.ghost_type
local proto = e and e.prototype or ghost.ghost_prototype
local I = defines.inventory
local CRAFT = {['assembling-machine'] = true, furnace = true, ['rocket-silo'] = true}
local id
if invname then
  id = I[invname]
  if not id then out{ok = false, why = 'no inventory named ' .. invname} return end
elseif t == 'roboport' then id = (ip.type == 'repair-tool') and I.roboport_material or I.roboport_robot
elseif t == 'ammo-turret' then id = I.turret_ammo
elseif t == 'artillery-turret' then id = I.artillery_turret_ammo
elseif ip.type == 'module' and CRAFT[t] then id = I.crafter_modules or I.assembling_machine_modules
elseif ip.type == 'module' and t == 'mining-drill' then id = I.mining_drill_modules
elseif ip.type == 'module' and t == 'lab' then id = I.lab_modules
elseif ip.type == 'module' and t == 'beacon' then id = I.beacon_modules
elseif (ip.fuel_value or 0) > 0 and proto.burner_prototype then id = I.fuel
elseif CRAFT[t] then id = (way == 'out' and (I.crafter_output or I.assembling_machine_output)) or I.crafter_input or I.assembling_machine_input
elseif t == 'lab' then id = I.lab_input
elseif t == 'reactor' or t == 'boiler' or t == 'burner-generator' then id = I.fuel
else id = I.chest end
local function stock_reach(pos)
  local stock = 0
  for _, net in pairs((f.logistic_networks or {})[s.name] or {}) do stock = stock + net.get_item_count(item) end
  local reach = false
  for _, r in pairs(s.find_entities_filtered{type = 'roboport', force = f}) do
    local c = r.logistic_cell
    if c and c.transmitting then
      local d = c.construction_radius
      if math.abs(pos.x - r.position.x) <= d and math.abs(pos.y - r.position.y) <= d then reach = true break end
    end
  end
  return stock, reach
end
local size = ip.stack_size
local spots, left, room = {}, n, 0
if ghost then
  local i = slot or 0
  while left > 0 and i < 1000 do
    local k = math.min(size, left)
    spots[#spots + 1] = {inventory = id, stack = i, count = k}
    left = left - k
    if slot then break end
    i = i + 1
  end
  room = n - left
  local plans = ghost.insert_plan or {}
  local had = #plans
  plans[#plans + 1] = {id = {name = item, quality = 'normal'}, items = {in_inventory = spots}}
  local ok2, err = pcall(function() ghost.insert_plan = plans end)
  if not ok2 then out{ok = false, why = 'the ghost of ' .. ghost.ghost_name .. ' took no request: ' .. tostring(err)} return end
  local stock, reach = stock_reach(ghost.position)
  out{ok = true, ghost = true, name = ghost.ghost_name, x = ghost.position.x, y = ghost.position.y, d = ghost.direction,
      inventory = id, asked = n - left, room = room, stock = stock, reach = reach, had = had}
  return
end
local inv = id and e.get_inventory(id)
if not inv then out{ok = false, why = e.name .. ' has no inventory for ' .. item .. (invname and (' (' .. invname .. ')') or '')} return end
local first, last = 1, #inv
if slot then
  if slot < 0 or slot >= #inv then out{ok = false, why = 'slot ' .. slot .. ' is not in the inventory (0 to ' .. (#inv - 1) .. ')'} return end
  first, last = slot + 1, slot + 1
end
for i = first, last do
  local st = inv[i]
  local k = 0
  if way == 'in' then
    if not st.valid_for_read then
      if st.can_set_stack{name = item, count = 1} then k = size end
    elseif st.name == item then k = size - st.count end
  elseif st.valid_for_read and st.name == item then
    k = st.count
  end
  room = room + k
  if k > 0 and left > 0 then
    local c = math.min(k, left)
    spots[#spots + 1] = {inventory = id, stack = i - 1, count = c}
    left = left - c
  end
end
local asked = n - left
local stock, reach = stock_reach(e.position)
local had = 0
if asked > 0 then
  local plan = {id = {name = item, quality = 'normal'}, items = {in_inventory = spots}}
  local field = way == 'in' and 'insert_plan' or 'removal_plan'
  local p
  for _, c in pairs(s.find_entities_filtered{type = 'item-request-proxy', position = e.position, force = f}) do
    if c.proxy_target == e then p = c break end
  end
  local ok3, err = pcall(function()
    if p then
      local plans = p[field] or {}
      had = #plans
      plans[#plans + 1] = plan
      p[field] = plans
    elseif way == 'in' then
      s.create_entity{name = 'item-request-proxy', position = e.position, force = f, target = e, modules = {plan}}
    else
      s.create_entity{name = 'item-request-proxy', position = e.position, force = f, target = e, modules = {}, removal_plan = {plan}}
    end
  end)
  if not ok3 then out{ok = false, why = 'the game took no request: ' .. tostring(err)} return end
end
out{ok = true, name = e.name, x = e.position.x, y = e.position.y, d = e.direction, inventory = id,
    asked = asked, room = room, stock = stock, reach = reach, had = had}

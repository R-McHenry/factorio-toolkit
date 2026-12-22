-- The one read of an area (X1): every entity and ghost of the force in the area as a blueprint
-- would list it (the blueprint's own fields: recipe, filters, control behaviour ...) plus its live
-- state, and every player wire (circuit and copper). With no area (nil) it reads everything the
-- force has on the surface: the box that holds it all. Writes fk/@TAG@.json into script-output and
-- replies with the row count. Reads only; registers nothing; keeps nothing in storage (X15).
local s, f = game.get_surface(@SURFACE@), game.forces[@FORCE@]
if not s or not f then rcon.print('no surface or force') return end
local AREA = @AREA@
local SKIP = {}
for _, t in pairs({'resource', 'fish', 'character', 'corpse', 'character-corpse', 'item-entity',
    'item-request-proxy', 'construction-robot', 'logistic-robot', 'combat-robot', 'highlight-box',
    'speech-bubble', 'explosion', 'smoke-with-trigger', 'particle-source', 'projectile', 'beam',
    'stream', 'sticker', 'fire', 'deconstructible-tile-proxy', 'tile-ghost', 'tree', 'cliff'}) do
  SKIP[t] = true
end
if not AREA then
  local x0, y0, x1, y1
  for _, e in pairs(s.find_entities_filtered{force = f}) do
    if e.valid and not SKIP[e.type] then
      local b = e.bounding_box
      if not x0 or b.left_top.x < x0 then x0 = b.left_top.x end
      if not y0 or b.left_top.y < y0 then y0 = b.left_top.y end
      if not x1 or b.right_bottom.x > x1 then x1 = b.right_bottom.x end
      if not y1 or b.right_bottom.y > y1 then y1 = b.right_bottom.y end
    end
  end
  if x0 then
    AREA = {{math.floor(x0), math.floor(y0)}, {math.ceil(x1), math.ceil(y1)}}
  else
    AREA = {{0, 0}, {1, 1}}
  end
end
local BELT = {['transport-belt'] = true, ['underground-belt'] = true, splitter = true,
  ['lane-splitter'] = true, loader = true, ['loader-1x1'] = true, ['linked-belt'] = true}
local CRAFT = {['assembling-machine'] = true, furnace = true, ['rocket-silo'] = true, lab = true}
local status = {}
for k, v in pairs(defines.entity_status) do status[v] = k end
local connname = {}
for k, v in pairs(defines.wire_connector_id) do connname[v] = k end
-- a pole's copper connector and a power switch's left one are one id (2.1): the owner says which
local function cname(id, owner)
  local n = connname[id]
  if n == 'power_switch_left_copper' or n == 'pole_copper' then
    local t = owner.type == 'entity-ghost' and owner.ghost_type or owner.type
    return t == 'power-switch' and 'power_switch_left_copper' or 'pole_copper'
  end
  return n or id
end

local function pkey(n, x, y) return string.format('%s@%.2f,%.2f', n, x, y) end
-- an entity's own blueprint fields: by its unit number, else by name, place and whether it is a
-- ghost, so a ghost standing over an ordered-out entity of the same name keeps its own (X1)
local function ekey(e)
  local ghost = e.type == 'entity-ghost'
  if e.unit_number then return 'u' .. e.unit_number end
  return (ghost and 'g' or 'e') .. pkey(ghost and e.ghost_name or e.name, e.position.x, e.position.y)
end
local function itemname(x)
  if x.quality and x.quality ~= 'normal' then return x.name .. '@' .. x.quality end
  return x.name
end
local function add(list, label, inv)
  if not inv then return end
  for _, x in pairs(inv.get_contents()) do list[#list + 1] = {label, itemname(x), x.count} end
end

-- what a blueprint of the area lists, by name and position
local inv = game.create_inventory(1)
inv.insert{name = 'blueprint'}
local stack = inv[1]
local map = stack.create_blueprint{surface = s, force = f, area = AREA, include_trains = false,
  include_fuel = false} or {}
local listed = {}
if stack.is_blueprint_setup() then
  for _, b in pairs(stack.get_blueprint_entities() or {}) do listed[b.entity_number] = b end
end
local bpat = {}
for n, e in pairs(map) do
  if e.valid and listed[n] then
    local b = listed[n]
    local copy = {}
    for k, v in pairs(b) do
      if k ~= 'entity_number' and k ~= 'name' and k ~= 'position' and k ~= 'direction' then copy[k] = v end
    end
    bpat[ekey(e)] = copy
  end
end
inv.destroy()

local rows, wires, wseen = {}, {}, {}
for _, e in pairs(s.find_entities_filtered{area = AREA, force = f}) do
  if e.valid and not SKIP[e.type] then
    local ghost = e.type == 'entity-ghost'
    local n = ghost and e.ghost_name or e.name
    local t = ghost and e.ghost_type or e.type
    local row = {n = n, t = t, x = e.position.x, y = e.position.y, d = e.direction}
    if ghost then row.g = true end
    if e.to_be_deconstructed() then row.dec = true end
    row.bp = bpat[ekey(e)]
    if not ghost then
      local up = nil
      if e.to_be_upgraded() then
        local okt, tg = pcall(e.get_upgrade_target)
        up = okt and tg and tg.name or true
      end
      row.up = up
      local ok, v = pcall(function() return e.status end)
      if ok and v then row.st = status[v] end
      if CRAFT[t] then
        local okp, pr = pcall(function() return e.crafting_progress end)
        if okp then row.pg = pr end
      end
      if t == 'inserter' then
        local function target(a)
          if a and a.valid then return {a.name, a.position.x, a.position.y} end
        end
        row.pickup = target(e.pickup_target)
        row.drop = target(e.drop_target)
      end
      if t == 'logistic-container' or t == 'roboport' then
        local net = e.logistic_network
        if net then row.network = net.network_id end
      end
      if t == 'electric-pole' then row.grid = e.electric_network_id end
      local holds = {}
      if BELT[t] then
        for i = 1, e.get_max_transport_line_index() do
          add(holds, 'lane' .. i, e.get_transport_line(i))
        end
      else
        local okn, top = pcall(function() return e.get_max_inventory_index() end)
        for i = 1, (okn and top or 0) do
          local oki, iv = pcall(function() return e.get_inventory(i) end)
          -- an inventory's index means a different one on each kind: its own name, else the index
          if oki and iv then
            local okm, nm = pcall(function() return iv.name end)
            add(holds, (okm and nm) or tostring(i), iv)
          end
        end
      end
      local okf, fc = pcall(function() return e.get_fluid_contents() end)
      if okf and fc then
        for fname, amount in pairs(fc) do holds[#holds + 1] = {'fluid', fname, math.floor(amount * 10 + 0.5) / 10} end
      end
      if t == 'inserter' and e.held_stack and e.held_stack.valid_for_read then
        holds[#holds + 1] = {'hand', e.held_stack.name, e.held_stack.count}
      end
      if #holds > 0 then row.hold = holds end
      -- what it asks the logistic network for: a requester or buffer chest's requests (X1)
      local okq, pt = pcall(function() return e.get_requester_point() end)
      if okq and pt then
        local req = {}
        pcall(function()
          for _, fl in pairs(pt.filters or {}) do
            if fl.name and (fl.count or 0) > 0 then req[#req + 1] = {itemname(fl), fl.count} end
          end
        end)
        if #req > 0 then row.req = req end
      end
      -- what is ordered into it and has not arrived: the items robots are to bring (X1)
      local okx, px = pcall(function() return e.item_request_proxy end)
      if okx and px and px.valid then
        local aw = {}
        pcall(function()
          for _, it in pairs(px.item_requests) do
            if (it.count or 0) > 0 then aw[#aw + 1] = {itemname(it), it.count} end
          end
        end)
        if #aw > 0 then row.aw = aw end
      end
    end
    rows[#rows + 1] = row
    local okc, cs = pcall(e.get_wire_connectors, false)
    if okc and cs then
      for id, c in pairs(cs) do
        for _, w in pairs(c.connections) do
          local o = w.target.owner
          if w.origin == defines.wire_origin.player and o.valid then
            local on = o.type == 'entity-ghost' and o.ghost_name or o.name
            local a = {n, e.position.x, e.position.y, cname(id, e)}
            local b = {on, o.position.x, o.position.y, cname(w.target.wire_connector_id, o)}
            local ka, kb = table.concat(a, '|'), table.concat(b, '|')
            local wk = ka < kb and (ka .. '#' .. kb) or (kb .. '#' .. ka)
            if not wseen[wk] then
              wseen[wk] = true
              local nid = nil
              if cname(id, e) == 'pole_copper' and e.electric_network_id then nid = e.electric_network_id end
              wires[#wires + 1] = {a[1], a[2], a[3], a[4], b[1], b[2], b[3], b[4], nid or false}
            end
          end
        end
      end
    end
  end
end
helpers.write_file('fk/@TAG@.json', helpers.table_to_json({tick = game.tick, surface = s.name,
  area = {AREA[1][1], AREA[1][2], AREA[2][1], AREA[2][2]}, rows = rows, wires = wires}), false)
rcon.print(#rows)

-- What a reading from the game's memory (X23) asks the game to say itself, in the words
-- lua/read.lua has for it (X1): the settings of the entities of an area as a blueprint of it
-- writes them, those only that are not a kind's default; every player wire; and of the live state
-- what the game works out when asked (its status word, a pipe's share of its fluid) or what a kind
-- not read from memory holds. Each row carries its entity's unit number (a rare entity has none:
-- its name, place and whether it is a ghost). Writes fk/@TAG@.json into script-output and replies
-- with the row count. Reads only; registers nothing; keeps nothing in storage (X15).
local s, f = game.get_surface(@SURFACE@), game.forces[@FORCE@]
if not s or not f then rcon.print('no surface or force') return end
local AREA, WIRES, LIVE = @AREA@, @WIRES@, @LIVE@
local PLAIN, SKIP, KEPT, NAMES = helpers.json_to_table(@PLAIN@), helpers.json_to_table(@SKIP@),
  helpers.json_to_table(@KEPT@), helpers.json_to_table(@NAMES@)
local rows, wires, wseen, live, words = {}, {}, {}, {}, {}

local function who(row, e)
  if e.unit_number then row.u = e.unit_number return row end
  local ghost = e.type == 'entity-ghost'
  row.n, row.x, row.y, row.g = ghost and e.ghost_name or e.name, e.position.x, e.position.y, ghost
  return row
end

local function same(a, b)
  if type(a) ~= 'table' or type(b) ~= 'table' then return a == b end
  for k, v in pairs(a) do if not same(v, b[k]) then return false end end
  for k in pairs(b) do if a[k] == nil then return false end end
  return true
end

if @SETTINGS@ then
  local inv = game.create_inventory(1)
  inv.insert{name = 'blueprint'}
  local stack = inv[1]
  local map = stack.create_blueprint{surface = s, force = f, area = AREA, include_trains = false,
    include_fuel = false} or {}
  if stack.is_blueprint_setup() then
    for _, b in pairs(stack.get_blueprint_entities() or {}) do
      local e, bp = map[b.entity_number], nil
      if e and e.valid then
        for k, v in pairs(b) do
          if k == 'control_behavior' and type(v) == 'table' then
            local rest = nil
            for ck, cv in pairs(v) do
              if PLAIN[ck] == nil or not same(cv, PLAIN[ck]) then
                rest = rest or {}
                rest[ck] = cv
              end
            end
            v = rest
          end
          if v ~= nil and k ~= 'entity_number' and k ~= 'name' and k ~= 'position'
              and k ~= 'direction' and k ~= 'wires' then
            bp = bp or {}
            bp[k] = v
          end
        end
      end
      if bp then
        rows[#rows + 1] = who({b = bp}, e)
      end
    end
  end
  inv.destroy()
end

local around = (WIRES or LIVE) and s.find_entities_filtered{area = AREA, force = f} or {}
if LIVE then
  local BELT = {['transport-belt'] = true, ['underground-belt'] = true, splitter = true,
    ['lane-splitter'] = true, loader = true, ['loader-1x1'] = true, ['linked-belt'] = true}
  local CRAFT = {['assembling-machine'] = true, furnace = true, ['rocket-silo'] = true, lab = true}
  -- kinds with no logistic point and no fluid: not asked for either
  local DRY = {['transport-belt'] = true, ['underground-belt'] = true, splitter = true,
    inserter = true, ['electric-pole'] = true, ['solar-panel'] = true, accumulator = true,
    lab = true, beacon = true, container = true, wall = true, gate = true, lamp = true}
  local status = {}
  for k, v in pairs(defines.entity_status) do status[v] = k end
  local function itemname(x)
    if x.quality and x.quality ~= 'normal' then return x.name .. '@' .. x.quality end
    return x.name
  end
  local function add(list, label, inv)
    if not inv then return end
    for _, x in pairs(inv.get_contents()) do list[#list + 1] = {label, itemname(x), x.count} end
  end
  -- a proxy lies at what it brings items to: the few that wait for some are found by theirs
  local waits = {}
  for _, p in pairs(s.find_entities_filtered{type = 'item-request-proxy', area = {
      {AREA[1][1] - 16, AREA[1][2] - 16}, {AREA[2][1] + 16, AREA[2][2] + 16}}}) do
    local t = p.proxy_target
    if t and t.valid and t.unit_number then waits[t.unit_number] = true end
  end
  for _, e in pairs(around) do
    local t = e.type
    if t ~= 'entity-ghost' and not SKIP[t] and (next(NAMES) == nil or NAMES[e.name]) then
      local row, any = {}, false
      local ok, v = pcall(function() return e.status end)
      local word = ok and v and status[v]
      if word then
        if e.unit_number then
          words[word] = words[word] or {}
          words[word][#words[word] + 1] = e.unit_number
        else
          row.st, any = word, true
        end
      end
      if e.to_be_upgraded() then
        local okt, tg = pcall(e.get_upgrade_target)
        row.up, any = okt and tg and tg.name or true, true
      end
      if CRAFT[t] then
        local okp, pr = pcall(function() return e.crafting_progress end)
        if okp then row.pg, any = pr, true end
      end
      if t == 'logistic-container' or t == 'roboport' then
        local net = e.logistic_network
        if net then row.network, any = net.network_id, true end
      end
      if t == 'electric-pole' then row.grid, any = e.electric_network_id, true end
      local holds, fluids = {}, {}
      if not KEPT[t] then
        if BELT[t] then
          for i = 1, e.get_max_transport_line_index() do
            add(holds, 'lane' .. i, e.get_transport_line(i))
          end
        else
          local okn, top = pcall(function() return e.get_max_inventory_index() end)
          for i = 1, (okn and top or 0) do
            local oki, iv = pcall(function() return e.get_inventory(i) end)
            if oki and iv then
              local okm, nm = pcall(function() return iv.name end)
              add(holds, (okm and nm) or tostring(i), iv)
            end
          end
        end
        if #holds > 0 then row.hold, any = holds, true end
      end
      if not DRY[t] then
        local okf, fc = pcall(function() return e.get_fluid_contents() end)
        if okf and fc then
          for fname, amount in pairs(fc) do
            fluids[#fluids + 1] = {'fluid', fname, math.floor(amount * 10 + 0.5) / 10}
          end
        end
        if #fluids > 0 then row.fluid, any = fluids, true end
        local okq, pt = pcall(function() return e.get_requester_point() end)
        if okq and pt then
          local req = {}
          pcall(function()
            for _, fl in pairs(pt.filters or {}) do
              if fl.name and (fl.count or 0) > 0 then req[#req + 1] = {itemname(fl), fl.count} end
            end
          end)
          if #req > 0 then row.req, any = req, true end
        end
      end
      if not e.unit_number or waits[e.unit_number] then
        local okx, px = pcall(function() return e.item_request_proxy end)
        if okx and px and px.valid then
          local aw = {}
          pcall(function()
            for _, it in pairs(px.item_requests) do
              if (it.count or 0) > 0 then aw[#aw + 1] = {itemname(it), it.count} end
            end
          end)
          if #aw > 0 then row.aw, any = aw, true end
        end
      end
      if any then live[#live + 1] = who(row, e) end
    end
  end
end

if WIRES then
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
  for _, e in pairs(around) do
    local okc, cs = pcall(e.get_wire_connectors, false)
    if okc and cs then
      for id, c in pairs(cs) do
        for _, w in pairs(c.connections) do
          local o = w.target.owner
          if w.origin == defines.wire_origin.player and o.valid then
            local n = e.type == 'entity-ghost' and e.ghost_name or e.name
            local on = o.type == 'entity-ghost' and o.ghost_name or o.name
            local a = {n, e.position.x, e.position.y, cname(id, e)}
            local b = {on, o.position.x, o.position.y, cname(w.target.wire_connector_id, o)}
            local ka, kb = table.concat(a, '|'), table.concat(b, '|')
            local wk = ka < kb and (ka .. '#' .. kb) or (kb .. '#' .. ka)
            if not wseen[wk] then
              wseen[wk] = true
              wires[#wires + 1] = {a[1], a[2], a[3], a[4], b[1], b[2], b[3], b[4],
                a[4] == 'pole_copper' and e.electric_network_id or false}
            end
          end
        end
      end
    end
  end
end
helpers.write_file('fk/@TAG@.json', helpers.table_to_json({rows = rows, wires = wires,
  live = live, words = words}), false)
rcon.print(#rows)

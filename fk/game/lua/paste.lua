-- A paste (X10): one blueprint built over the area, superforced, so what stands in a ghost's way
-- is replaced in place or ordered out and nothing else is touched. Where things are free (the
-- planner, K13) each ghost is revived at once, what stood in its way is destroyed and the item
-- requests of the revived entities are put into them. Replies JSON {built, revived, failed,
-- marked = [{n, x, y, d}], upgrading = [{n, x, y, d, to}], filled, ungenerated, err, and (R2)
-- refused = [{n, x, y, d}]: pieces the game pasted no ghost for (as for a player) and not standing,
-- unbuilt (ghosts a free paste could not build), cliffs = [{x, y, o}] ordered out (destroyed
-- where free), landfill = [{n, x, y}] tile ghosts (pasted where free)}. Not forced, a paste over any
-- chunk the game has not generated pastes nothing and generates nothing: it replies {ungenerated,
-- chunks = [[cx, cy], ...], held = true} at once. The blueprint string may stand in storage for
-- the length of this one command (a long string travels in pieces) and is cleared before it ends
-- (X15). Where nothing is free the reply has bill = [{i, q, n, h, t}] (X20, lua/bill.lua): what
-- robots must bring for the ghosts the paste pasted, the upgrades it marked and the items it
-- orders into entities, with what the networks hold; @ALSO@ is {item = count} of tile ghosts pasted
-- for it before this call (foundation on a platform). bill_err says why the bill was not read.
local s, f = game.get_surface(@SURFACE@), game.forces[@FORCE@]
local FREE = @FREE@
local FORCED = @FORCED@
local res = {built = 0, revived = 0, failed = 0, filled = 0, marked = {}, refused = {},
  unbuilt = {}, cliffs = {}, landfill = {}}
local function say() rcon.print(helpers.table_to_json(res)) end
if not s or not f then res.err = 'no surface or force' storage.fk_bp = nil say() return end
@BILL@
-- a paste builds only on generated ground (ghosts too), and a new lab surface has none. Forced, it
-- generates exactly the chunks under the area, and a chunk still not generated after is counted
-- (R2); not forced, it pastes nothing where any chunk under it is not generated (X10)
local missing = {}
for cx = math.floor(@X0@ / 32), math.floor(@X1@ / 32) do
  for cy = math.floor(@Y0@ / 32), math.floor(@Y1@ / 32) do
    if not s.is_chunk_generated({cx, cy}) then missing[#missing + 1] = {cx, cy} end
  end
end
if #missing > 0 and not FORCED then
  storage.fk_bp = nil
  res.ungenerated, res.chunks, res.held = #missing, missing, true
  say() return
end
for _, c in ipairs(missing) do s.request_to_generate_chunks({c[1] * 32 + 16, c[2] * 32 + 16}, 0) end
if #missing > 0 then s.force_generate_chunk_requests() end
res.ungenerated = 0
for cx = math.floor(@X0@ / 32), math.floor(@X1@ / 32) do
  for cy = math.floor(@Y0@ / 32), math.floor(@Y1@ / 32) do
    if not s.is_chunk_generated({cx, cy}) then res.ungenerated = res.ungenerated + 1 end
  end
end
-- what was already marked for upgrade in the area, so the paste reports only its own marks
local AREA = {{@X0@, @Y0@}, {@X1@, @Y1@}}
local before = {}
for _, e in pairs(s.find_entities_filtered{area = AREA, to_be_upgraded = true}) do
  if e.valid and e.unit_number then before[e.unit_number] = true end
end
-- what was already ordered into the standing entities of the area, so the bill counts only the
-- paste's own orders (X20)
local okw, ordered = false, nil
if not FREE then okw, ordered = pcall(bill_orders, AREA) end
local inv = game.create_inventory(1)
inv.insert{name = 'blueprint'}
local stack = inv[1]
local code = stack.import_stack(@BP@)
storage.fk_bp = nil
if code ~= 0 then inv.destroy() res.err = 'import failed ' .. tostring(code) say() return end
local pieces = stack.get_blueprint_entities() or {}
local ok, ghosts = pcall(function()
  return stack.build_blueprint{surface = s, force = f, position = {@AX@, @AY@},
    build_mode = defines.build_mode.superforced, skip_fog_of_war = false}
end)
inv.destroy()
if not ok then res.err = tostring(ghosts) say() return end
res.built = #ghosts
local function note(e)
  local nm = e.type == 'entity-ghost' and e.ghost_name or e.name
  res.marked[#res.marked + 1] = {n = nm, x = e.position.x, y = e.position.y, d = e.direction}
end
-- each piece lands on its own position (built at the centre of their box): one with no ghost,
-- not standing there and not marked to become it, the game refused
local matched = 0
for _, p in ipairs(pieces) do
  local at = {p.position.x, p.position.y}
  local here = s.find_entities_filtered{position = at, ghost_name = p.name, limit = 1}[1]
    or s.find_entities_filtered{position = at, name = p.name, limit = 1}[1]
  for _, e in pairs(here and {} or s.find_entities_filtered{position = at, to_be_upgraded = true}) do
    local okt, t = pcall(e.get_upgrade_target)
    if okt and t and t.name == p.name then here = e end
  end
  if here then matched = matched + 1
  else res.refused[#res.refused + 1] = {n = p.name, x = at[1], y = at[2], d = p.direction or 0} end
end
if matched == 0 and #ghosts > 0 then res.refused = {} res.unmatched = true end
local seen = {}
for _, g in pairs(ghosts) do
  if g.valid then
    if g.type == 'tile-ghost' then
      res.landfill[#res.landfill + 1] = {n = g.ghost_name, x = g.position.x, y = g.position.y}
    end
    for _, e in pairs(s.find_entities_filtered{area = g.bounding_box, to_be_deconstructed = true}) do
      local k = e.valid and (e.unit_number or (e.type .. e.position.x .. ',' .. e.position.y))
      if e.valid and e.type ~= 'entity-ghost' and not seen[k] then
        seen[k] = true
        if e.type == 'cliff' then
          res.cliffs[#res.cliffs + 1] = {x = e.position.x, y = e.position.y, o = e.cliff_orientation}
        else note(e) end
        if FREE then e.destroy() end
      end
    end
  end
end
-- what the paste marked for upgrade (an entity of the same group and box under one of its own:
-- the game pastes no ghost there): {n, x, y, d, to}; where things are free it is done below
res.upgrading = {}
local ups = {}
for _, e in pairs(s.find_entities_filtered{area = AREA, to_be_upgraded = true}) do
  if e.valid and not (e.unit_number and before[e.unit_number]) then
    local okt, t, q = pcall(e.get_upgrade_target)
    res.upgrading[#res.upgrading + 1] = {n = e.name, x = e.position.x, y = e.position.y,
      d = e.direction, to = okt and t and t.name or nil}
    if okt and t then ups[#ups + 1] = {t, q or e.quality} end
  end
end
-- X20: what robots must bring for the paste, against what the networks hold now
if not FREE then
  local okb, err = pcall(function()
    for _, g in pairs(ghosts) do
      if g.valid then bill_ghost(g) end
    end
    for _, u in ipairs(ups) do
      local it = (u[1].items_to_place_this or {})[1]
      if it then bill_add(it.name, u[2].name, it.count or 1) end
    end
    for k, r in pairs(bill_orders(AREA)) do
      local was = okw and ordered[k] and ordered[k][3] or 0
      bill_add(r[1], r[2], r[3] - was)
    end
    for name, n in pairs(@ALSO@) do bill_add(name, nil, n) end
    res.bill = bill_rows()
  end)
  if not okb then res.bill_err = tostring(err) end
end
if FREE then
  for _, tiles in ipairs({true, false}) do         -- the landfill first, for what stands on it
    for _, g in pairs(ghosts) do
      if g.valid and (g.type == 'tile-ghost') == tiles then
        local n, x, y, d = g.ghost_name, g.position.x, g.position.y, g.direction
        local _, e = g.revive{raise_revive = false}
        if tiles then
        elseif e then res.revived = res.revived + 1
        else
          res.failed = res.failed + 1
          res.unbuilt[#res.unbuilt + 1] = {n = n, x = x, y = y, d = d}
        end
      end
    end
  end
  -- what the paste only ordered upgraded (a faster belt, assembling-machine-2 over -1 ...): no
  -- robots do it, so each is replaced at once by the game's fast replace (keeps contents, settings)
  res.upgraded = 0
  for _, e in pairs(s.find_entities_filtered{area = AREA, to_be_upgraded = true}) do
    if e.valid then
      local t, q = e.get_upgrade_target()
      if t then
        local spec = {name = t.name, position = e.position, direction = e.direction, force = e.force,
          quality = q or e.quality, fast_replace = true, spill = false, raise_built = false}
        if e.type == 'underground-belt' then spec.type = e.belt_to_ground_type end
        if e.type == 'loader' or e.type == 'loader-1x1' then spec.type = e.loader_type end
        local ok, ne = pcall(function() return s.create_entity(spec) end)
        if ok and ne then res.upgraded = res.upgraded + 1 else res.failed = res.failed + 1 end
      end
    end
  end
  for _, p in pairs(s.find_entities_filtered{area = AREA, type = 'item-request-proxy'}) do
    local e = p.valid and p.proxy_target
    if e and e.valid then
      for _, plan in pairs(p.insert_plan or {}) do
        local id = plan.id
        local name = type(id) == 'table' and id.name or id
        local qual = type(id) == 'table' and id.quality or nil
        for _, at in pairs((plan.items or {}).in_inventory or {}) do
          local iv = e.get_inventory(at.inventory)
          local st = iv and iv[(at.stack or 0) + 1]
          if st and st.set_stack{name = name, quality = qual, count = at.count or 1} then
            res.filled = res.filled + (at.count or 1)
          end
        end
      end
      p.destroy()
    end
  end
end
say()

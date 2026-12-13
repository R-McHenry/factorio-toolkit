-- A paste (X10): one blueprint built over the area, superforced, so what stands in a ghost's way
-- is replaced in place or ordered out and nothing else is touched. Where things are free (the
-- planner, K13) each ghost is revived at once, what stood in its way is destroyed and the item
-- requests of the revived entities are put into them. Replies JSON {built, revived, failed,
-- marked = [{n, x, y, d}], upgrading = [{n, x, y, d, to}], filled, ungenerated, err}. The blueprint string
-- may stand in storage for the length of this one command (a long string travels in pieces) and
-- is cleared before it ends (X15).
local s, f = game.get_surface(@SURFACE@), game.forces[@FORCE@]
local FREE = @FREE@
local res = {built = 0, revived = 0, failed = 0, filled = 0, marked = {}}
local function say() rcon.print(helpers.table_to_json(res)) end
if not s or not f then res.err = 'no surface or force' say() return end
-- a paste builds only on generated ground (ghosts too: the game lays none on ground it has not
-- generated), and a new lab surface has none: generate exactly the chunks under the area (a few
-- chunks: well under a second). A chunk still not generated after is counted (R2)
local asked = false
for cx = math.floor(@X0@ / 32), math.floor(@X1@ / 32) do
  for cy = math.floor(@Y0@ / 32), math.floor(@Y1@ / 32) do
    if not s.is_chunk_generated({cx, cy}) then
      s.request_to_generate_chunks({cx * 32 + 16, cy * 32 + 16}, 0)
      asked = true
    end
  end
end
if asked then s.force_generate_chunk_requests() end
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
local inv = game.create_inventory(1)
inv.insert{name = 'blueprint'}
local stack = inv[1]
local code = stack.import_stack(@BP@)
storage.fk_bp = nil
if code ~= 0 then inv.destroy() res.err = 'import failed ' .. tostring(code) say() return end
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
for _, g in pairs(ghosts) do
  if g.valid then
    local box = g.bounding_box
    local seen = {}
    for _, e in pairs(s.find_entities_filtered{area = box, to_be_deconstructed = true}) do
      if e.valid and e.type ~= 'entity-ghost' and not seen[e.unit_number or 0] then
        seen[e.unit_number or 0] = true
        note(e)
        if FREE then e.destroy() end
      end
    end
  end
end
-- what the paste marked for upgrade (an entity of the same group and box under one of its own:
-- the game lays no ghost there): {n, x, y, d, to}; where things are free it is done below
res.upgrading = {}
for _, e in pairs(s.find_entities_filtered{area = AREA, to_be_upgraded = true}) do
  if e.valid and not (e.unit_number and before[e.unit_number]) then
    local okt, t = pcall(e.get_upgrade_target)
    res.upgrading[#res.upgrading + 1] = {n = e.name, x = e.position.x, y = e.position.y,
      d = e.direction, to = okt and t and t.name or nil}
  end
end
if FREE then
  for _, g in pairs(ghosts) do
    if g.valid then
      local _, e = g.revive{raise_revive = false}
      if e then res.revived = res.revived + 1 else res.failed = res.failed + 1 end
    end
  end
  local a = {{@X0@, @Y0@}, {@X1@, @Y1@}}
  -- what the paste only ordered upgraded (a faster belt, assembling-machine-2 over -1 ...): there
  -- are no robots to do it, so each is replaced at once by the game's own fast replace, which
  -- keeps what it holds and its settings
  res.upgraded = 0
  for _, e in pairs(s.find_entities_filtered{area = a, to_be_upgraded = true}) do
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
  for _, p in pairs(s.find_entities_filtered{area = a, type = 'item-request-proxy'}) do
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

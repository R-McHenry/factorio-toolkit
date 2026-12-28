-- the bench only, for blocks/biolabs.fk pasted at 0,0 of its own area. ARGS: X,Y WHAT ...
--   ground N          flat grass for n segments; feeds for the eleven + one lanes; power; research; robots
--   research NAME     queue NAME (and what it needs), unit progress zeroed
--   stop|go           cancel research / queue it again (the block's output shut)
--   reset             research progress set to 0 (outside a window, so that it never finishes)
--   feed KIND on|off|old|AGE   the lane's source: endless, empty, or (old N AGE) N packs AGE spoiled in a plain chest
--   off|on            all power
--   stat N            packs consumed, research done, lab status, where packs and spoilage are
--   eggs/old helpers: none
local s, F = game.surfaces.nauvis, game.forces.player
local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local what = ARGS.words[2]
local function ent(t) t.force = F local e = s.create_entity(t) assert(e, t.name .. " " .. t.position[1] .. "," .. t.position[2]) return e end
local function at(dx, dy) return {x + dx + 0.5, y + dy + 0.5} end
-- row of the block -> (left lane kind, right lane kind, row the feed belt goes to, column it turns at)
local ROWS = {
  {0, "chemical", "military", -16, -2}, {1, "automation", "logistic", -10, -4}, {2, "agricultural", "space", -4, -6},
  {10, "production", "utility", 16, -6}, {11, "metallurgic", "electromagnetic", 22, -4}, {12, "cryogenic", "promethium", 28, -2}}
local LANE = {} -- kind -> chest position
for _, r in ipairs(ROWS) do
  local ty = r[4]
  LANE[r[2]] = {-14, ty + 2, -14, ty + 1, 8}    -- from south: the far lane is the left (north) one
  LANE[r[3]] = {-14, ty - 2, -14, ty - 1, 0}    -- from north: the right (south) lane
end
local function chestat(k) return s.find_entities_filtered{position = at(LANE[k][1], LANE[k][2]), type = {"infinity-container", "container"}}[1] end
local function source(k, how, count, age)
  local l = LANE[k]
  local c = chestat(k) if c then c.destroy() end
  if how == "on" then
    ent{name = "infinity-chest", position = at(l[1], l[2])}.set_infinity_container_filter(1, {name = k .. "-science-pack", count = 100, mode = "exactly"})
  else
    c = ent{name = "steel-chest", position = at(l[1], l[2])}
    if how == "old" then assert(c.insert{name = k .. "-science-pack", count = count, spoil_percent = age} == count) end
  end
end
local function tech(name)
  local function pre(t) for _, p in pairs(t.prerequisites) do if not p.researched then pre(p) p.researched = true end end end
  local t = F.technologies[name] pre(t)
  F.cancel_current_research() assert(F.add_research(t), "not queued")
end
if what == "ground" then
  local n = tonumber(ARGS.words[3])
  s.request_to_generate_chunks({x + 60, y + 6}, 8) s.force_generate_chunk_requests()
  local area = {{x - 30, y - 30}, {x + 7 * math.max(n, 30) + 20, y + 40}}
  for _, e in pairs(s.find_entities_filtered{area = area}) do e.destroy() end
  s.destroy_decoratives{area = area}
  local t = {} for i = x - 30, x + 7 * math.max(n, 30) + 19 do for j = y - 30, y + 39 do t[#t + 1] = {name = "grass-1", position = {i, j}} end end s.set_tiles(t)
  for _, e in pairs(s.find_entities_filtered{force = "enemy", area = {{x - 200, y - 200}, {x + 400, y + 200}}}) do e.destroy() end
  for _, nm in pairs{"biolab", "logistic-system", "construction-robotics", "logistic-robotics", "productivity-module-3"} do
    local function pre(t) for _, p in pairs(t.prerequisites) do if not p.researched then pre(p) p.researched = true end end end
    pre(F.technologies[nm]) F.technologies[nm].researched = true
  end
  for _, r in ipairs(ROWS) do
    local row, ty, tx = r[1], r[4], r[5]
    local function belt(dx, dy, d) ent{name = "fast-transport-belt", position = at(dx, dy), direction = d} end
    for dx = tx + 1, -1 do belt(dx, row, defines.direction.east) end
    local step = ty < row and -1 or 1
    belt(tx, row, step < 0 and defines.direction.east or defines.direction.east)
    for dy = row + step, ty, step do belt(tx, dy, step < 0 and defines.direction.south or defines.direction.north) end
    s.find_entities_filtered{position = at(tx, row), type = "transport-belt"}[1].direction = defines.direction.east
    for dx = -15, tx - 1 do belt(dx, ty, defines.direction.east) end
  end
  -- the turning tile: the belt from the feed goes east along ty, turns at tx towards the block's row
  for _, r in ipairs(ROWS) do
    local row, ty, tx = r[1], r[4], r[5]
    local e = s.find_entities_filtered{position = at(tx, ty), type = "transport-belt"}[1]
    if e then e.direction = (ty < row) and defines.direction.south or defines.direction.north end
    for _, k in pairs{r[2], r[3]} do
      local l = LANE[k]
      ent{name = "fast-inserter", position = at(l[3], l[4]), direction = l[5]}
      source(k, "on")
    end
  end
  ent{name = "electric-energy-interface", position = {x - 22, y + 6}}
  for _, p in pairs{{-16, -12}, {-16, 6}, {-16, 24}} do ent{name = "substation", position = {x + p[1], y + p[2]}} end
  ent{name = "substation", position = {x - 3, y + 6}}
  storage.lab = {used = {}, done = 0, t = game.tick}
  rcon.print("ground for " .. n)
elseif what == "link" then
  local a = s.find_entities_filtered{name = "substation", position = {x - 3, y + 6}, radius = 1.5}[1]
  for _, p in pairs{{3, 3}, {3, 9}} do
    local b = s.find_entities_filtered{name = "medium-electric-pole", position = at(p[1], p[2])}[1]
    b.get_wire_connector(defines.wire_connector_id.pole_copper, true).connect_to(a.get_wire_connector(defines.wire_connector_id.pole_copper, true), false, defines.wire_origin.player)
  end
  rcon.print("linked")
elseif what == "research" then
  tech(ARGS.words[3])
  local t = F.current_research
  local u = {} for _, i in ipairs(t.research_unit_ingredients) do u[#u + 1] = i.name:match("^%a+") end
  rcon.print(string.format("research %s units %d unit_s %d kinds %d [%s] lab_speed_bonus %g prod %g", t.name, t.research_unit_count, t.research_unit_energy / 60, #u, table.concat(u, " "), F.laboratory_speed_modifier, F.laboratory_productivity_bonus))
elseif what == "speed" then
  for i = 1, 6 do F.technologies["research-speed-" .. i].researched = (i <= tonumber(ARGS.words[3])) end
  rcon.print("lab_speed_bonus " .. F.laboratory_speed_modifier)
elseif what == "stop" then storage.lab.was = F.current_research.name F.cancel_current_research() rcon.print("stopped")
elseif what == "go" then tech(storage.lab.was) rcon.print("going")
elseif what == "reset" then F.research_progress = 0
elseif what == "feed" then
  source(ARGS.words[3], ARGS.words[4], tonumber(ARGS.words[5] or "0"), tonumber(ARGS.words[6] or "0")) rcon.print("feed " .. ARGS.words[3] .. " " .. ARGS.words[4])
elseif what == "off" or what == "on" then
  local e = s.find_entities_filtered{name = "electric-energy-interface", position = {x - 22, y + 6}, radius = 2}[1]
  if what == "off" then e.destroy() else ent{name = "electric-energy-interface", position = {x - 22, y + 6}} end
  rcon.print(what)
elseif what == "stat" then
  local n = tonumber(ARGS.words[3])
  local ps = F.get_item_production_statistics(s)
  local L = storage.lab
  local area = {{x, y}, {x + 7 * n, y + 13}}
  local labs = s.find_entities_filtered{area = area, type = "lab"}
  table.sort(labs, function(a, b) return a.position.x < b.position.x end)
  local sn = {} for k, v in pairs(defines.entity_status) do sn[v] = k end
  local out = {"tick " .. game.tick}
  local cons = {}
  for _, r in ipairs(ROWS) do for _, k in pairs{r[2], r[3]} do cons[#cons + 1] = k .. " " .. math.floor(ps.get_output_count(k .. "-science-pack") * 1000) end end
  out[#out + 1] = "C " .. table.concat(cons, " ")
  local prog = F.current_research and F.research_progress * F.current_research.research_unit_count or 0
  out[#out + 1] = "P " .. math.floor(prog * 1000)
  local st, row = {}, {}
  for i, e in ipairs(labs) do
    local k = sn[e.status] st[k] = (st[k] or 0) + 1
    row[#row + 1] = e.status == defines.entity_status.working and "w" or "."
  end
  local u = {"labs " .. #labs} for k, v in pairs(st) do u[#u + 1] = k .. "=" .. v end
  out[#out + 1] = "S " .. table.concat(u, " ")
  out[#out + 1] = "R " .. table.concat(row)
  -- spoilage: in lab trash, on belts, in chests; agri packs on belts and in labs
  local trash, lrot, lagri, age = 0, 0, 0, 0
  for _, e in ipairs(labs) do
    trash = trash + e.get_inventory(defines.inventory.lab_trash).get_item_count("spoilage")
    local inv = e.get_inventory(defines.inventory.lab_input) lagri = lagri + inv.get_item_count("agricultural-science-pack")
  end
  local brot, bagri, sum = 0, 0, 0
  for _, e in pairs(s.find_entities_filtered{type = {"transport-belt", "underground-belt"}, area = {{x, y}, {x + 7 * n, y + 13}}}) do
    for i = 1, e.get_max_transport_line_index() do local line = e.get_transport_line(i)
      brot = brot + line.get_item_count("spoilage") bagri = bagri + line.get_item_count("agricultural-science-pack")
    end
  end
  local crot = 0 for _, c in pairs(s.find_entities_filtered{name = "active-provider-chest", area = area}) do crot = crot + c.get_item_count("spoilage") end
  local hand = 0 for _, e in pairs(s.find_entities_filtered{type = "inserter", area = area}) do if e.held_stack.valid_for_read and e.held_stack.name == "spoilage" then hand = hand + 1 end end
  out[#out + 1] = "O trash " .. trash .. " beltrot " .. brot .. " beltagri " .. bagri .. " labagri " .. lagri .. " chestrot " .. crot .. " handrot " .. hand
  local es = s.find_entities_filtered{type = "electric-pole", area = area}[1].electric_network_statistics
  local mw = 0
  for nm in pairs(es.input_counts) do mw = mw + es.get_flow_count{name = nm, category = "input", precision_index = defines.flow_precision_index.one_minute, count = false} end
  out[#out + 1] = string.format("M %.2f", mw * 60 / 1e6)
  rcon.print(table.concat(out, "\n"))
end

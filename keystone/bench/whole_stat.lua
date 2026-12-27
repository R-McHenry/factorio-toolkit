-- the bench only (core_stat.lua for the whole base): one reading as a line of json, once a game minute; takes the works' goods at the stated rates and
-- sets the study back so that it never ends. ARGS: nothing
local s, F = game.surfaces.nauvis, game.forces.player
local out = {tick = game.tick, made = {}, used = {}, blocks = {}, count = {}, works = {}, fluid = {}}
local ps = F.get_item_production_statistics(s)
for _, i in ipairs({"electronic-circuit", "advanced-circuit", "plastic-bar", "sulfur", "automation-science-pack", "logistic-science-pack", "chemical-science-pack",
  "iron-ore", "copper-ore", "stone", "iron-plate", "copper-plate", "steel-plate", "coal", "stone-brick", "battery", "construction-robot", "logistic-robot"}) do
  out.made[i] = ps.get_input_count(i) out.used[i] = ps.get_output_count(i) end
local fs = F.get_fluid_production_statistics(s)
for _, i in ipairs({"sulfuric-acid", "lubricant", "heavy-oil", "petroleum-gas"}) do out.made[i] = math.floor(fs.get_input_count(i)) out.used[i] = math.floor(fs.get_output_count(i)) end
out.units = F.current_research and F.research_progress * F.current_research.research_unit_count or -1
F.research_progress = 0
local name = {} for k, v in pairs(defines.entity_status) do name[v] = k end
local areas = {circuits = {164, -238, 36, 22}, plastic = {168, -149, 13, 13}, sulfur = {172, -121, 6, 17}, red = {172, -88, 139, 18},
  works = {164, 140, 251, 34}, science = {164, 185, 62, 36}, labs = {204, 240, 180, 9}, refinery = {164, -171, 71, 21},
  acid = {172, -50, 6, 11}, lube = {172, -38, 6, 7}, battery = {176, -30, 6, 16}, robots = {172, -6, 57, 17}}
for b, a in pairs(areas) do
  local r = {}
  for _, e in pairs(s.find_entities_filtered{area = {{a[1], a[2]}, {a[1] + a[3], a[2] + a[4]}}, type = {"assembling-machine", "lab"}}) do
    local rec = e.type ~= "lab" and e.get_recipe()
    local key = e.type == "lab" and "lab" or rec and rec.name
    if key then
      local m = r[key] or {n = 0, st = {}, miss = {}}
      r[key] = m
      m.n = m.n + 1
      local st = name[e.status] or "-"
      m.st[st] = (m.st[st] or 0) + 1
      if rec and st == "item_ingredient_shortage" then
        local inv = e.get_inventory(defines.inventory.crafter_input)
        for _, g in pairs(rec.ingredients) do if g.type == "item" and inv.get_item_count(g.name) < g.amount then m.miss[g.name] = (m.miss[g.name] or 0) + 1 end end
      elseif e.type == "lab" then
        local inv = e.get_inventory(defines.inventory.lab_input)
        for _, g in pairs({"automation-science-pack", "logistic-science-pack", "chemical-science-pack"}) do if inv.get_item_count(g) == 0 then m.miss[g] = (m.miss[g] or 0) + 1 end end
      end
    end
  end
  out.blocks[b] = r
end
for label, m in pairs(storage.core.count) do
  local t = {}
  for _, sig in pairs(m.get_signals(defines.wire_connector_id.combinator_output_green) or {}) do t[sig.signal.name] = sig.count end
  out.count[label] = t
end
local goods = {{"roboport", 1.5}, {"big-electric-pole", 3}, {"land-mine", 40}, {"fast-transport-belt", 20}, {"transport-belt", 120}, {"underground-belt", 10}, {"splitter", 5},
  {"inserter", 30}, {"fast-inserter", 15}, {"assembling-machine-2", 4}, {"electric-mining-drill", 5}, {"steel-furnace", 6}, {"chemical-plant", 1}, {"pipe", 60},
  {"medium-electric-pole", 10}, {"gun-turret", 1}, {"piercing-rounds-magazine", 5}}
local chests = s.find_entities_filtered{area = {{164, 174}, {416, 178}}, name = "passive-provider-chest"}
out.chests = #chests
for _, g in ipairs(goods) do
  local n, gone = 0, 0
  for _, c in pairs(chests) do n = n + c.get_item_count(g[1]) end
  local want = math.floor(g[2]) + ((g[2] % 1 > 0 and math.floor(game.tick / 3600) % 2 == 0) and 1 or 0)
  for _, c in pairs(chests) do if want > gone then local have = c.get_item_count(g[1])
    if have > 0 then gone = gone + c.remove_item{name = g[1], count = math.min(have, want - gone)} end end end
  out.works[g[1]] = {n, gone, want}
end
for _, t in pairs(s.find_entities_filtered{name = "storage-tank"}) do
  for f, a in pairs(t.get_fluid_contents()) do out.fluid[f] = (out.fluid[f] or 0) + math.floor(a) end end
-- the robots made and not flying: in the robot works' chests and roboports
out.bots = {}
for _, c in pairs(s.find_entities_filtered{area = {{172, -6}, {229, 11}}, name = "passive-provider-chest"}) do
  for _, i in ipairs({"construction-robot", "logistic-robot"}) do out.bots[i] = (out.bots[i] or 0) + c.get_item_count(i) end end
local net = s.find_logistic_network_by_position({182, 1}, F)
out.net = net and {cells = #net.cells, construction = net.get_item_count("construction-robot"), logistic = net.get_item_count("logistic-robot")} or {cells = 0}
-- the grid: the pole at the core's (163,-192); the plant's own at (372,-160)
local function pole_at(x, y) return s.find_entities_filtered{position = {x + .5, y + .5}, type = "electric-pole"}[1] end
local p, q = pole_at(163, -192), pole_at(372, -160)
local es, made, used = p.electric_network_statistics, 0, 0
for nm in pairs(es.output_counts) do made = made + es.get_flow_count{name = nm, category = "output", precision_index = defines.flow_precision_index.one_minute, count = false} end
for nm in pairs(es.input_counts) do used = used + es.get_flow_count{name = nm, category = "input", precision_index = defines.flow_precision_index.one_minute, count = false} end
out.MW = made * 60 / 1e6
out.MW_used = used * 60 / 1e6
local mid, pid = p.electric_network_id, q.electric_network_id
out.grid = {main = mid, pilot = pid, engines = {main = 0, pilot = 0, other = 0}, drills = {main = 0, pilot = 0, other = 0}}
out.fill = {}
for _, e in pairs(s.find_entities_filtered{name = {"steam-engine", "electric-mining-drill"}}) do
  local g = e.type == "generator" and out.grid.engines or out.grid.drills
  local k = e.electric_network_id == mid and "main" or e.electric_network_id == pid and "pilot" or "other"
  g[k] = g[k] + 1
end
-- how full the machines' own buffers are on each grid: 1 where power is enough
local n, sum = 0, 0
for _, e in pairs(s.find_entities_filtered{type = "assembling-machine"}) do
  if e.electric_network_id == mid and e.status == defines.entity_status.working then n = n + 1 sum = sum + e.energy / e.electric_buffer_size end
end
out.fill = n > 0 and sum / n or -1
local areas = {iron = {{440, -106}, {580, -36}}, copper = {{440, -190}, {580, -119}}, coalmine = {{380, -168}, {416, -126}},
  plant = {{130, -230}, {420, -143}}, wells = {{160, 228}, {200, 250}}, north = {{-215, -630}, {-170, -585}}, kitwells = {{0, -16}, {22, -4}}, stone = {{40, -40}, {76, -4}}, kitcoal = {{40, 40}, {66, 62}},
  core = {{66, -255}, {422, 281}}}
out.where = {}
for a, box in pairs(areas) do
  local t = {}
  local kinds = {"mining-drill", "furnace", "boiler", "reactor", "generator", "offshore-pump", "pump"}
  for _, e in pairs(s.find_entities_filtered{area = box, type = kinds}) do
    local k = e.type:sub(1, 3) .. ":" .. (name[e.status] or "?") t[k] = (t[k] or 0) + 1
  end
  if a == "core" then
    for _, e in pairs(s.find_entities_filtered{area = box, type = {"assembling-machine", "lab", "inserter"}}) do
      if e.status == defines.entity_status.low_power or e.status == defines.entity_status.no_power then
        local k = "dim:" .. name[e.status] t[k] = (t[k] or 0) + 1 end
    end
  end
  out.where[a] = t
end
out.kiln = 0
for _, i in pairs({"water", "crude-oil", "petroleum-gas", "light-oil", "heavy-oil", "steam"}) do
  out.made[i] = math.floor(fs.get_input_count(i)) out.used[i] = math.floor(fs.get_output_count(i)) end
local wells = {}
for a, box in pairs({south = areas.wells, north = areas.north, kit = areas.kitwells}) do
  local w = 0
  for _, r in pairs(s.find_entities_filtered{name = "crude-oil", area = box}) do w = w + r.amount / 30000 end
  wells[a] = w
end
out.wells = wells    -- crude a second at full yield: each well gives 10 a second per 100 %
-- what lies now on the belt at each head (both lanes), and the fluid at the core's two ports
out.head = {}
for _, h in ipairs({{"fe0", 72, -255}, {"fe1", 73, -255}, {"fe2", 74, -255}, {"fe3", 75, -255}, {"cu0", 78, -255}, {"cu1", 79, -255},
  {"st", 90, -255}, {"br", 108, -255}, {"co", 114, -255}}) do
  local e = s.find_entities_filtered{position = {h[2] + .5, h[3] + 2.5}, type = "transport-belt"}[1]
  out.head[h[1]] = e and (e.get_transport_line(1).get_item_count() .. "/" .. e.get_transport_line(2).get_item_count()) or "?"
end
for _, h in ipairs({{"water", 250, -255}, {"crude", 160, 281}}) do
  local e = s.find_entities_filtered{position = {h[2] + .5, h[3] + .5}, name = "pipe"}[1]
  local v = 0
  if e then for _, a in pairs(e.get_fluid_contents()) do v = v + a end end
  out.head[h[1]] = math.floor(v * 100) / 100
end
rcon.print(helpers.table_to_json(out))

-- the bench only: one reading as a line of json, once a game minute; takes the works' goods at the stated rates and
-- sets the study back so that it never ends. ARGS: nothing
local s, F = game.surfaces.nauvis, game.forces.player
local out = {tick = game.tick, made = {}, used = {}, blocks = {}, count = {}, works = {}, fluid = {}}
local ps = F.get_item_production_statistics(s)
for _, i in ipairs({"electronic-circuit", "advanced-circuit", "plastic-bar", "sulfur", "automation-science-pack", "logistic-science-pack", "chemical-science-pack",
  "iron-plate", "copper-plate", "steel-plate", "coal", "stone-brick", "battery", "construction-robot", "logistic-robot"}) do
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
local p = s.find_entities_filtered{position = {-12.5, 200.5}, type = "electric-pole"}[1]
local es, mw = p.electric_network_statistics, 0
for nm in pairs(es.input_counts) do mw = mw + es.get_flow_count{name = nm, category = "input", precision_index = defines.flow_precision_index.one_minute, count = false} end
out.MW = mw * 60 / 1e6
rcon.print(helpers.table_to_json(out))

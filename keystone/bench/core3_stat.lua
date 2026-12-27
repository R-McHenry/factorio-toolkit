-- the bench only, core3 (core_bench.py's core_stat.lua with the launches added): one reading as a line of json a game minute;
-- takes the works' goods at the stated rates, sets the study back, keeps the yard's cargo chests and the works' ore chest
-- filled, empties the platform's hold. Run core3_study.lua's platform first. ARGS: nothing
local s, F = game.surfaces.nauvis, game.forces.player
local out = {tick = game.tick, made = {}, used = {}, count = {}, short = {}, st = {}, fluid = {}, works2 = {}}
local ps = F.get_item_production_statistics(s)
for _, i in ipairs({"electronic-circuit", "advanced-circuit", "processing-unit", "low-density-structure", "rocket-fuel", "rocket-part", "solid-fuel",
  "plastic-bar", "sulfur", "battery", "iron-plate", "copper-plate", "steel-plate", "coal", "stone-brick", "iron-ore",
  "automation-science-pack", "logistic-science-pack", "chemical-science-pack"}) do
  out.made[i] = ps.get_input_count(i) out.used[i] = ps.get_output_count(i) end
local fs = F.get_fluid_production_statistics(s)
for _, i in ipairs({"water", "crude-oil", "sulfuric-acid", "lubricant", "heavy-oil", "light-oil", "petroleum-gas"}) do
  out.made[i] = math.floor(fs.get_input_count(i)) out.used[i] = math.floor(fs.get_output_count(i)) end
out.units = F.current_research and F.research_progress * F.current_research.research_unit_count or -1
if F.current_research then F.research_progress = 0 end
out.launched = F.rockets_launched
local name = {} for k, v in pairs(defines.entity_status) do name[v] = k end
-- every crafting machine that waits for something, by what it waits for and by where it stands: north (the core as it stood,
-- y < 252), or one of the growth's blocks
local function where(p)
  local x, y = p.x, p.y
  if y >= 355 and x >= 157 then return "works2" end
  if y >= 334 and y < 345 and x >= 169 and x < 250 then return "rocketfuel" end
  if y >= 288 and y < 297 and x >= 185 and x < 204 then return "processors" end
  if y >= 289 and y < 306 and x >= 205 and x < 237 then return "yard" end
  if y >= 261 and y < 270 and x >= 170 and x < 200 then return "structures" end
  if y >= -40 and y < -32 and x >= 190 and x < 196 then return "accumulators" end
  if y >= 307 and y < 328 and x >= 288 and x < 324 then return "refinery2" end
  return "core"
end
for _, e in ipairs(s.find_entities_filtered{force = F, type = {"assembling-machine", "rocket-silo", "lab"}}) do
  local at = where(e.position)
  local st = name[e.status] or "-"
  if at ~= "core" then local k = at .. ":" .. st out.st[k] = (out.st[k] or 0) + 1 end
  if e.type == "lab" then
    if st == "missing_science_packs" then local inv = e.get_inventory(defines.inventory.lab_input)
      for _, g in pairs({"automation-science-pack", "logistic-science-pack", "chemical-science-pack"}) do
        if inv.get_item_count(g) == 0 then local k = g .. "@core" out.short[k] = (out.short[k] or 0) + 1 end end end
  elseif st == "item_ingredient_shortage" or st == "fluid_ingredient_shortage" then
    local rec = e.get_recipe()
    if rec then
      local inv = e.get_inventory(e.type == "rocket-silo" and defines.inventory.crafter_input or defines.inventory.crafter_input)
      for _, g in pairs(rec.ingredients) do
        local have = g.type == "item" and inv.get_item_count(g.name) or e.get_fluid_count(g.name)
        if have < g.amount then local k = g.name .. "@" .. at out.short[k] = (out.short[k] or 0) + 1 end
      end
    end
  end
end
for label, m in pairs(storage.core.count) do
  local t = 0
  for _, sig in pairs(m.get_signals(defines.wire_connector_id.combinator_output_green) or {}) do t = t + sig.count end
  out.count[label] = t
end
-- the old works' goods, taken at the stated rates (as core_stat.lua)
local goods = {{"roboport", 1.5}, {"big-electric-pole", 3}, {"land-mine", 40}, {"fast-transport-belt", 20}, {"transport-belt", 120}, {"underground-belt", 10}, {"splitter", 5},
  {"inserter", 30}, {"fast-inserter", 15}, {"assembling-machine-2", 4}, {"electric-mining-drill", 5}, {"steel-furnace", 6}, {"chemical-plant", 1}, {"pipe", 60},
  {"medium-electric-pole", 10}, {"gun-turret", 1}, {"piercing-rounds-magazine", 5}}
local chests = s.find_entities_filtered{area = {{164, 174}, {416, 178}}, name = "passive-provider-chest"}
for _, g in ipairs(goods) do
  local gone = 0
  local want = math.floor(g[2]) + ((g[2] % 1 > 0 and math.floor(game.tick / 3600) % 2 == 0) and 1 or 0)
  for _, c in pairs(chests) do if want > gone then local have = c.get_item_count(g[1])
    if have > 0 then gone = gone + c.remove_item{name = g[1], count = math.min(have, want - gone)} end end end
end
for _, c in pairs(s.find_entities_filtered{area = {{157, 356}, {358, 408}}, name = "passive-provider-chest"}) do
  for _, i in pairs(c.get_inventory(defines.inventory.chest).get_contents()) do out.works2[i.name] = (out.works2[i.name] or 0) + i.count end end
-- the yard's cargo and the works' ore, by hand (robots carry the cargo from the chests into the silos)
for _, e in pairs(s.find_entities_filtered{area = {{205, 289}, {237, 306}}, name = "storage-chest"}) do
  local inv = e.get_inventory(defines.inventory.chest)
  local have = inv.get_item_count("space-platform-foundation")
  if have < 500 then inv.insert{name = "space-platform-foundation", count = 500 - have} end
end
for _, e in pairs(s.find_entities_filtered{area = {{150, 399}, {151, 403}}, name = "requester-chest"}) do
  local inv = e.get_inventory(defines.inventory.chest)
  local have = inv.get_item_count("iron-ore")
  if have < 100 then inv.insert{name = "iron-ore", count = 100 - have} out.ore = 100 - have end
end
out.hub = 0
for _, p in pairs(F.platforms) do
  if p.hub then local inv = p.hub.get_inventory(defines.inventory.hub_main)
    out.hub = out.hub + inv.get_item_count("space-platform-foundation") inv.clear() end
end
for _, t in pairs(s.find_entities_filtered{name = "storage-tank"}) do
  for f, a in pairs(t.get_fluid_contents()) do local k = f .. (t.position.y > 250 and "@south" or "") out.fluid[k] = (out.fluid[k] or 0) + math.floor(a) end end
local p = s.find_entities_filtered{position = {-12.5, 200.5}, type = "electric-pole"}[1]
local es, mw = p.electric_network_statistics, 0
for nm in pairs(es.input_counts) do mw = mw + es.get_flow_count{name = nm, category = "input", precision_index = defines.flow_precision_index.one_minute, count = false} end
out.MW = mw * 60 / 1e6
rcon.print(helpers.table_to_json(out))

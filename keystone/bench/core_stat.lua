-- the bench only: one reading as a line of json. ARGS: TAKE (none | rate: take the works' goods at the stated rates)
local s, F = game.surfaces.nauvis, game.forces.player
local out = {tick = game.tick, made = {}, used = {}, blocks = {}, count = {}, on = {}, works = {}, fluid = {}}
local ps = F.get_item_production_statistics(s)
for _, i in ipairs({"electronic-circuit", "advanced-circuit", "plastic-bar", "automation-science-pack", "logistic-science-pack", "chemical-science-pack",
  "iron-plate", "copper-plate", "steel-plate", "coal", "stone-brick", "sulfur", "engine-unit", "copper-cable"}) do
  out.made[i] = ps.get_input_count(i) out.used[i] = ps.get_output_count(i) end
local name = {} for k, v in pairs(defines.entity_status) do name[v] = k end
local areas = {circuits = {178, 30, 36, 22}, red = {178, 70, 93, 18}, works = {178, 105, 240, 38}, plastic = {178, 175, 13, 13}, refinery = {178, 195, 71, 21}, science = {178, 240, 62, 36}}
for b, a in pairs(areas) do
  local r = {}
  for _, e in pairs(s.find_entities_filtered{area = {{a[1], a[2]}, {a[1] + a[3], a[2] + a[4]}}, type = "assembling-machine"}) do
    local rec = e.get_recipe()
    if rec then
      local m = r[rec.name] or {n = 0, done = 0, st = {}, miss = {}}
      r[rec.name] = m
      m.n = m.n + 1 m.done = m.done + e.products_finished
      local st = name[e.status] or "-"
      m.st[st] = (m.st[st] or 0) + 1
      if st == "item_ingredient_shortage" then
        local inv = e.get_inventory(defines.inventory.crafter_input)
        for _, g in pairs(rec.ingredients) do if g.type == "item" and inv.get_item_count(g.name) < g.amount then m.miss[g.name] = (m.miss[g.name] or 0) + 1 end end
      end
    end
  end
  out.blocks[b] = r
end
for label, m in pairs(storage.core.count) do
  local t = 0
  for _, sig in pairs(m.get_signals(defines.wire_connector_id.combinator_output_green) or {}) do t = t + sig.count end
  out.count[label] = t
end
for _, w in ipairs(ARGS.words) do
  local label, x, y = w:match("^on:([^:]+):(-?%d+):(-?%d+)$")
  if label then
    local e = s.find_entities_filtered{position = {x + .5, y + .5}, type = {"transport-belt", "underground-belt", "splitter"}}[1]
    local n = -1
    if e then n = 0 for i = 1, e.get_max_transport_line_index() do n = n + e.get_transport_line(i).get_item_count() end end
    out.on[label] = n
  end
end
local goods = {{"roboport", 1.5}, {"big-electric-pole", 3}, {"land-mine", 40}, {"fast-transport-belt", 20}, {"transport-belt", 120}, {"underground-belt", 10}, {"splitter", 5},
  {"inserter", 30}, {"fast-inserter", 15}, {"assembling-machine-2", 4}, {"electric-mining-drill", 5}, {"steel-furnace", 6}, {"chemical-plant", 1}, {"pipe", 60},
  {"medium-electric-pole", 10}, {"gun-turret", 1}, {"piercing-rounds-magazine", 5}}
local chests = s.find_entities_filtered{area = {{178, 139}, {418, 142}}, name = "passive-provider-chest"}
for _, g in ipairs(goods) do
  local n, gone = 0, 0
  for _, c in pairs(chests) do n = n + c.get_item_count(g[1]) end
  if ARGS.words[1] == "rate" then
    local want = math.floor(g[2]) + ((g[2] % 1 > 0 and math.floor(game.tick / 3600) % 2 == 0) and 1 or 0)
    for _, c in pairs(chests) do if want > gone then local have = c.get_item_count(g[1])
      if have > 0 then gone = gone + c.remove_item{name = g[1], count = math.min(have, want - gone)} end end end
  end
  out.works[g[1]] = {n, gone}
end
for _, t in pairs(s.find_entities_filtered{name = "storage-tank"}) do
  for f, a in pairs(t.get_fluid_contents()) do out.fluid[f] = (out.fluid[f] or 0) + math.floor(a) end end
rcon.print(helpers.table_to_json(out))

-- one reading as a line of json; empties the two drain chests. ARGS: none
local s, F = game.surfaces.nauvis, game.forces.player
local out = {tick = game.tick}
out.drain = {}
for _, x in ipairs({78, 79}) do
  local c = s.find_entities_filtered{name = "infinity-chest", position = {x + 0.5, -251.5}}[1]
  local inv = c.get_inventory(defines.inventory.chest)
  out.drain[tostring(x)] = inv.get_item_count("copper-plate") inv.clear()
end
local name = {} for k, v in pairs(defines.entity_status) do name[v] = k end
local function tally(type_, area)
  local t = {}
  for _, e in pairs(s.find_entities_filtered{type = type_, area = area}) do local k = name[e.status] or "?" t[k] = (t[k] or 0) + 1 end
  return t
end
out.drills = tally("mining-drill", {{-440, 188}, {-378, 252}})
out.furnaces = tally("furnace", {{-368, 198}, {-290, 250}})
-- items lying on each lane of a stretch of belt
local function lanes(area, dir)
  local l, r = 0, 0
  for _, e in pairs(s.find_entities_filtered{area = area, type = "transport-belt"}) do
    if e.direction == dir then l = l + e.get_transport_line(1).get_item_count() r = r + e.get_transport_line(2).get_item_count() end
  end
  return {l, r}
end
local W, S = defines.direction.west, defines.direction.south
out.lanes = {
  join_a = lanes({{86.1, -270.9}, {99.9, -270.1}}, W), join_b = lanes({{86.1, -267.9}, {99.9, -267.1}}, W),
  head78 = lanes({{78.1, -256.9}, {78.9, -254.1}}, S), head79 = lanes({{79.1, -256.9}, {79.9, -254.1}}, S),
  ore_a = lanes({{-378.9, 215.1}, {-372.1, 215.9}}, defines.direction.east), ore_b = lanes({{-378.9, 243.1}, {-372.1, 243.9}}, defines.direction.east)}
local amount = 0
for _, r in pairs(s.find_entities_filtered{name = "copper-ore", area = {{-440, 185}, {-370, 250}}}) do amount = amount + r.amount end
out.ore = amount
local ps = F.get_item_production_statistics(s)
out.plates = ps.get_input_count("copper-plate") out.mined = ps.get_input_count("copper-ore") out.coal_used = ps.get_output_count("coal")
-- power drawn by name over the last minute, on the main grid (only the west has electric furnaces)
local p = s.find_entities_filtered{position = {163.5, -191.5}, type = "electric-pole"}[1]
local es = p.electric_network_statistics
local function mw(n) return es.get_flow_count{name = n, category = "input", precision_index = defines.flow_precision_index.one_minute, count = false} * 60 / 1e6 end
out.mw_furnaces = mw("electric-furnace")
local function draw(name_, area) return #s.find_entities_filtered{name = name_, area = area} end
out.count = {drills = draw("electric-mining-drill", {{-440, 188}, {-378, 252}}), furnaces = draw("electric-furnace", {{-368, 198}, {-290, 250}})}
rcon.print(helpers.table_to_json(out))

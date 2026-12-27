-- the bench only (nuclear on the real ground): one reading of the second power supply, a line of json. ARGS: nothing
local s, F = game.surfaces.nauvis, game.forces.player
local ps = F.get_item_production_statistics(s)
local out = {tick = game.tick}
for k, v in pairs({ore = "uranium-ore", u235 = "uranium-235", u238 = "uranium-238", cells = "uranium-fuel-cell", spent = "depleted-uranium-fuel-cell"}) do
  out[k] = ps.get_input_count(v) end
out.burnt = ps.get_output_count("uranium-fuel-cell")
out.coal = ps.get_output_count("coal")
out.iron_used = ps.get_output_count("iron-plate")
local p = s.find_entities_filtered{position = {163.5, -191.5}, type = "electric-pole"}[1]
local es = p.electric_network_statistics
out.J_turbine = es.get_output_count("steam-turbine")
out.J_engine = es.get_output_count("steam-engine")
out.J_solar = es.get_output_count("solar-panel")
local hot, held, lo, hi = {}, 0, 1e9, 0
for _, r in pairs(s.find_entities_filtered{area = {{279, 32}, {327, 125}}, type = "reactor"}) do
  hot[#hot + 1] = math.floor(r.temperature)
  held = held + r.get_fuel_inventory().get_item_count() + (r.burner.currently_burning and 1 or 0) end
out.hot, out.held = hot, held
for _, e in pairs(s.find_entities_filtered{area = {{279, 32}, {327, 125}}, name = "heat-exchanger"}) do
  lo = math.min(lo, e.temperature) hi = math.max(hi, e.temperature) end
out.ex = hi > 0 and {math.floor(lo), math.floor(hi)} or {}
local function on_belts(area, item)
  local n = 0
  for _, b in pairs(s.find_entities_filtered{area = area, type = {"transport-belt", "underground-belt", "splitter"}}) do
    for i = 1, b.get_max_transport_line_index() do n = n + b.get_transport_line(i).get_item_count(item) end end
  return n
end
-- every belt east of the works' end and south of the trunks is ours
out.cells_belt = on_belts({{279, 20}, {480, 135}}, "uranium-fuel-cell")
out.iron_belt = on_belts({{385, -72}, {442, 70}}, "iron-plate")
local acc = s.find_entities_filtered{position = {432.5, 60.5}, type = "arithmetic-combinator"}[1]
if acc then
  for _, sig in pairs(acc.get_signals(defines.wire_connector_id.combinator_output_red) or {}) do
    if sig.signal.name == "signal-C" then out.loop = sig.count end end
end
local sn = {} for k, v in pairs(defines.entity_status) do sn[v] = k end
local kinds = {}
for _, e in pairs(s.find_entities_filtered{area = {{398, 15}, {448, 110}}, name = {"electric-mining-drill", "centrifuge", "assembling-machine-2", "pump"}}) do
  local k = e.name:sub(1, 6) .. "." .. (sn[e.status] or "?") kinds[k] = (kinds[k] or 0) + 1 end
out.kinds = kinds
local acid = 0
local d = s.find_entities_filtered{area = {{417, 101}, {446, 108}}, name = "electric-mining-drill"}[1]
if d then local ok, t = pcall(d.get_fluid_contents) if ok and t then for _, a in pairs(t) do acid = acid + a end end end
out.drill_acid = math.floor(acid * 10) / 10
local w = s.find_entities_filtered{position = {325.5, 32.5}, name = "pipe"}[1]
if w then local n = 0 for _, a in pairs(w.get_fluid_contents()) do n = n + a end out.water_port = math.floor(n) end
out.water = F.get_fluid_production_statistics(s).get_output_count("water")
local chest = 0
for _, c in pairs(s.find_entities_filtered{area = {{398, 50}, {442, 76}}, name = "steel-chest"}) do
  local inv = c.get_inventory(defines.inventory.chest)
  out.u235_kept = (out.u235_kept or 0) + inv.get_item_count("uranium-235")
  chest = chest + inv.get_item_count("depleted-uranium-fuel-cell")
end
out.spent_kept = chest
local loads = s.find_entities_filtered{name = "electric-energy-interface"}
out.load_MW = loads[1] and loads[1].power_usage * 60 / 1e6 or 0
rcon.print(helpers.table_to_json(out))

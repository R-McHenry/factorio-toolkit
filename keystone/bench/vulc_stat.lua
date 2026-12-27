-- the bench only: one line. ARGS: -> tick, everything produced since the start (items and fluids), steel chests emptied into "got."
local s, F = game.planets.vulcanus.surface, game.forces.player
local out = {"tick=" .. game.tick}
local ist, fst = F.get_item_production_statistics(s), F.get_fluid_production_statistics(s)
for n, v in pairs(ist.input_counts) do out[#out + 1] = "made." .. n .. "=" .. v end
for n, v in pairs(fst.input_counts) do out[#out + 1] = "made." .. n .. "=" .. math.floor(v) end
for n, v in pairs(ist.output_counts) do out[#out + 1] = "used." .. n .. "=" .. v end
for n, v in pairs(fst.output_counts) do out[#out + 1] = "used." .. n .. "=" .. math.floor(v) end
local sn = {} for k, v in pairs(defines.entity_status) do sn[v] = k end
local st = {}
for _, e in pairs(s.find_entities_filtered{type = {"assembling-machine", "mining-drill"}}) do
  local what = e.type == "mining-drill" and ("drill-" .. (e.mining_target and e.mining_target.name or "none")) or e.get_recipe().name
  local k = what .. ":" .. (sn[e.status] or "?") st[k] = (st[k] or 0) + 1 end
for k, v in pairs(st) do out[#out + 1] = "st." .. k .. "=" .. v end
-- the steam grid: what its turbines gave in the last five seconds
local t = s.find_entities_filtered{name = "steam-turbine"}[1]
if t and t.electric_network_id then
  local p = s.find_entities_filtered{name = "medium-electric-pole", position = t.position, radius = 8}[1]
  if p then local es = p.electric_network_statistics
    local v = es.get_flow_count{name = "steam-turbine", category = "output", precision_index = defines.flow_precision_index.five_seconds, count = false}
    out[#out + 1] = "turbMW=" .. string.format("%.2f", v * 60 / 1e6) end
end
rcon.print(table.concat(out, " "))

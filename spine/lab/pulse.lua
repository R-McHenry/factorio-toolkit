-- how the main base is doing: research, packs, plates and robots by the last ten minutes
local f, s = game.forces.player, game.surfaces.nauvis
rcon.print(string.format("%.2f h  research %s %d%% queue %d", game.tick / 216000, f.current_research and f.current_research.name or "-", math.floor(f.research_progress * 100), #f.research_queue))
local st = f.get_item_production_statistics(s)
local o = {}
for _, n in pairs{"automation-science-pack", "logistic-science-pack", "military-science-pack", "chemical-science-pack", "production-science-pack", "utility-science-pack", "space-science-pack", "iron-plate", "copper-plate", "steel-plate", "stone-brick", "electronic-circuit", "advanced-circuit", "processing-unit", "plastic-bar", "sulfur", "explosives", "low-density-structure", "rocket-fuel", "engine-unit", "land-mine", "construction-robot"} do
  local c = st.get_input_count(n)
  if c > 0 then o[#o + 1] = n .. " " .. math.floor(c) .. " (" .. math.floor(st.get_flow_count{name = n, category = "input", precision_index = defines.flow_precision_index.ten_minutes}) .. "/m)" end
end
rcon.print(table.concat(o, ", "))
local net = s.find_logistic_network_by_position({ARGS and tonumber(ARGS.kv.x) or 60, ARGS and tonumber(ARGS.kv.y) or 60}, f)
if net then rcon.print("builders " .. net.available_construction_robots .. "/" .. net.all_construction_robots .. " carriers " .. net.available_logistic_robots .. "/" .. net.all_logistic_robots .. " ports " .. #net.cells) end
local g = 0 for _, t in pairs(s.find_entities_filtered{type = "generator"}) do g = g + t.energy_generated_last_tick end
local sol = s.count_entities_filtered{type = "solar-panel"}
rcon.print(string.format("steam %.1f MW, %d panels; evolution %.3f; packs on the loop %s", g * 60 / 1e6, sol, game.forces.enemy.get_evolution_factor(s), ""))

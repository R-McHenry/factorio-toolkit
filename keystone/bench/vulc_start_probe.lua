-- reading only: one line of where the start stands
local s, F = game.planets.vulcanus.surface, game.forces.player
if not s then rcon.print("-") return end
local ist = F.get_item_production_statistics(s)
local function made(n) return ist.get_input_count(n) end
local gh, gn = {}, 0 for _, e in pairs(s.find_entities_filtered{name = "entity-ghost"}) do gn = gn + 1 gh[e.ghost_name] = (gh[e.ghost_name] or 0) + 1 end
local top = {} for k, v in pairs(gh) do top[#top + 1] = {v, k} end table.sort(top, function(a, b) return a[1] > b[1] end)
local t = {} for i = 1, math.min(4, #top) do t[#t + 1] = top[i][2] .. " " .. top[i][1] end
local cons, idle = 0, 0 local rp = s.find_entities_filtered{name = "roboport", position = {-90, 24}, radius = 2}[1]
if rp and rp.logistic_network then cons, idle = rp.logistic_network.all_construction_robots, rp.logistic_network.available_construction_robots end
local solar, gen = s.count_entities_filtered{name = "solar-panel"}, s.count_entities_filtered{name = "steam-turbine", status = defines.entity_status.working}
rcon.print(string.format("t=%.1f solar=%d turbines=%d ghosts=%d [%s] bots=%d/%d ore=%d carbide=%d foundry=%d bigdrill=%d molten=%d calcite=%d coal=%d", game.tick / 3600, solar, gen, gn, table.concat(t, ", "), idle, cons,
  made("tungsten-ore"), made("tungsten-carbide"), made("foundry"), made("big-mining-drill"), F.get_fluid_production_statistics(s).get_input_count("molten-iron"), made("calcite"), made("coal")))

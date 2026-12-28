-- reading only
local s, F = game.planets.vulcanus.surface, game.forces.player
local st = F.get_item_production_statistics(s)
local hub for _, q in pairs(F.platforms) do hub = q.hub end
local inv = hub.get_inventory(defines.inventory.hub_main)
local g = s.count_entities_filtered{force = F, type = "entity-ghost"}
local gh = {} for _, e in pairs(s.find_entities_filtered{force = F, type = "entity-ghost"}) do gh[e.ghost_name] = (gh[e.ghost_name] or 0) + 1 end
local gl = {} for k, v in pairs(gh) do gl[#gl + 1] = k .. "=" .. v end table.sort(gl)
local silos = {} for _, e in pairs(s.find_entities_filtered{name = "rocket-silo", force = F}) do silos[#silos + 1] = tostring(e.rocket_parts) end
local net = s.find_logistic_network_by_position({-90, 24}, F)
local function have(n) return net.get_item_count(n) end
rcon.print(string.format("t=%.0f rk=%d silos=%d[%s] packs=%d foundry=%d drill=%d parts=%d hubF=%d hubD=%d hubC=%d hubP=%d concrete=%d steel=%d pu=%d madePU=%d madeLDS=%d madeRF=%d silo_items=%d bots=%d/%d/%d ghosts=%d [%s]",
  game.tick / 3600, F.rockets_launched, #silos, table.concat(silos, ","), st.get_input_count("metallurgic-science-pack"), st.get_input_count("foundry"), st.get_input_count("big-mining-drill"), st.get_input_count("rocket-part"),
  inv.get_item_count("foundry"), inv.get_item_count("big-mining-drill"), inv.get_item_count("calcite"), inv.get_item_count("metallurgic-science-pack"),
  have("concrete"), have("steel-plate"), have("processing-unit"), st.get_input_count("processing-unit"), st.get_input_count("low-density-structure"), st.get_input_count("rocket-fuel"), st.get_input_count("rocket-silo"), net.available_logistic_robots, net.all_logistic_robots, net.all_construction_robots, g, table.concat(gl, " ")))

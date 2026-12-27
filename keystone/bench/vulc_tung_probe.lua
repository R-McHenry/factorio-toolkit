-- reading only
local s, F = game.planets.vulcanus.surface, game.forces.player
local st, fl = F.get_item_production_statistics(s), F.get_fluid_production_statistics(s)
local function made(n) return st.get_input_count(n) end
local g = s.count_entities_filtered{name = "entity-ghost", force = F}
local gh = {} for _, e in pairs(s.find_entities_filtered{name = "entity-ghost", force = F}) do gh[e.ghost_name] = (gh[e.ghost_name] or 0) + 1 end
local gl = {} for k, v in pairs(gh) do gl[#gl + 1] = k .. "=" .. v end
local net = s.find_logistic_network_by_position({-90, 24}, F)
local nets = {} for _, r in pairs(s.find_entities_filtered{name = "roboport", force = F}) do if r.logistic_network then nets[r.logistic_network.network_id] = (nets[r.logistic_network.network_id] or 0) + 1 end end
local nl = {} for k, v in pairs(nets) do nl[#nl + 1] = v end
local pole = s.find_entities_filtered{name = "steam-turbine"}[1]
local en = pole and pole.electric_network_id
local mw = 0 local cap = 0
local ps = s.find_entities_filtered{name = "big-electric-pole", position = {-118, 9}, radius = 1.5}[1]
if ps then local st2 = ps.electric_network_statistics for n, _ in pairs(st2.input_counts) do mw = mw + st2.get_flow_count{name = n, category = "input", precision_index = defines.flow_precision_index.one_minute, count = false} end end
local dr, drw = 0, 0 for _, e in pairs(s.find_entities_filtered{name = "big-mining-drill", force = F, area = {{-500, -60}, {-400, 40}}}) do dr = dr + 1 if e.status == defines.entity_status.working then drw = drw + 1 end end
local lost = s.count_entities_filtered{force = F} 
local ore = st.get_input_count("tungsten-ore")
rcon.print(string.format("t=%.2f ghosts %d [%s] nets %s drills %d/%d ore %d plate %d carbide %d pack %d bigdrill %d main_used %.1fMW entities %d robots %d/%d",
 game.tick / 3600, g, table.concat(gl, " "), table.concat(nl, "+"), drw, dr, ore, made("tungsten-plate"), made("tungsten-carbide"), made("metallurgic-science-pack"), made("big-mining-drill"), mw * 60 / 1e6, lost,
 net and net.all_construction_robots or -1, net and net.all_logistic_robots or -1))

-- reading only
local s, F = game.planets.vulcanus.surface, game.forces.player
local hub for _, q in pairs(F.platforms) do hub = q.hub end
local inv = hub.get_inventory(defines.inventory.hub_main)
local arrived = {}
for _, n in ipairs{"calcite", "metallurgic-science-pack", "foundry", "big-mining-drill"} do arrived[#arrived + 1] = n .. "=" .. inv.get_item_count(n) end
local st = F.get_item_production_statistics(s)
local o = {string.format("t=%.1f launched=%d", game.tick / 3600, F.rockets_launched), "arrived[" .. table.concat(arrived, " ") .. "]"}
for _, n in ipairs{"metallurgic-science-pack", "foundry", "big-mining-drill", "calcite", "rocket-part", "processing-unit", "low-density-structure", "rocket-fuel", "tungsten-ore"} do o[#o + 1] = n .. "=" .. st.get_input_count(n) end
local sn = {} for k, v in pairs(defines.entity_status) do sn[v] = k end
local low, all, w = 0, 0, {}
for _, e in pairs(s.find_entities_filtered{force = F, type = {"assembling-machine", "furnace", "mining-drill", "rocket-silo"}}) do
  all = all + 1
  if e.status == defines.entity_status.low_power or e.status == defines.entity_status.no_power then low = low + 1 end
  if e.position.y > 145 or e.position.x > 100 or e.type == "rocket-silo" or (e.position.y < -40 and e.position.x > 40) then
    local r = e.type ~= "mining-drill" and e.get_recipe() local k = (r and r.name or e.name) .. ":" .. (sn[e.status] or "?") w[k] = (w[k] or 0) + 1 end
end
local t = {} for k, v in pairs(w) do t[#t + 1] = k .. "=" .. v end table.sort(t)
local turb, tw = 0, 0 for _, e in pairs(s.find_entities_filtered{name = "steam-turbine"}) do turb = turb + 1 tw = tw + e.energy_generated_last_tick end
local ids = {} for _, e in pairs(s.find_entities_filtered{name = {"steam-turbine", "solar-panel", "roboport"}}) do local k = e.name .. "@" .. tostring(e.electric_network_id) ids[k] = (ids[k] or 0) + 1 end
local gr = {} for k, v in pairs(ids) do gr[#gr + 1] = k .. "=" .. v end table.sort(gr)
local net = s.find_logistic_network_by_position({-90, 24}, F)
o[#o + 1] = string.format("turbines=%d MW=%.1f unpowered=%d/%d ghosts=%d logbots=%d/%d", turb, tw * 60 / 1e6, low, all, s.count_entities_filtered{force = F, type = "entity-ghost"}, net and net.available_logistic_robots or -1, net and net.all_logistic_robots or -1)
rcon.print(table.concat(o, " ") .. " grids[" .. table.concat(gr, " ") .. "] yard[" .. table.concat(t, " ") .. "]")

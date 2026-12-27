-- reading only
local s, F = game.planets.vulcanus.surface, game.forces.player
local st, fl = F.get_item_production_statistics(s), F.get_fluid_production_statistics(s)
local o = {string.format("t=%.1f", game.tick / 3600)}
for _, n in ipairs{"foundry", "big-mining-drill", "metallurgic-science-pack", "calcite", "tungsten-ore", "tungsten-carbide", "steel-plate", "electronic-circuit", "refined-concrete"} do o[#o + 1] = n .. "=" .. st.get_input_count(n) end
local sn = {} for k, v in pairs(defines.entity_status) do sn[v] = k end
local works, mk = {}, {}
local low, all = 0, 0
for _, e in pairs(s.find_entities_filtered{force = F, type = {"assembling-machine", "furnace", "mining-drill"}}) do
  all = all + 1
  if e.status == defines.entity_status.low_power or e.status == defines.entity_status.no_power then low = low + 1 end
  if e.position.y > 78 then local r = e.type ~= "mining-drill" and e.get_recipe() local k = (r and r.name or e.name) .. ":" .. (sn[e.status] or "?") works[k] = (works[k] or 0) + 1 end
end
local t = {} for k, v in pairs(works) do t[#t + 1] = k .. "=" .. v end table.sort(t)
local turb, tw = 0, 0 for _, e in pairs(s.find_entities_filtered{name = "steam-turbine"}) do turb = turb + 1 tw = tw + e.energy_generated_last_tick end
local ids = {} for _, e in pairs(s.find_entities_filtered{name = {"steam-turbine", "solar-panel", "roboport"}}) do local k = e.name .. "@" .. tostring(e.electric_network_id) ids[k] = (ids[k] or 0) + 1 end
local gr = {} for k, v in pairs(ids) do gr[#gr + 1] = k .. "=" .. v end table.sort(gr)
local net = s.find_logistic_network_by_position({-90, 24}, F)
o[#o + 1] = string.format("turbines=%d MW=%.1f unpowered=%d/%d ghosts=%d logbots=%d/%d", turb, tw * 60 / 1e6, low, all, s.count_entities_filtered{force = F, type = "entity-ghost"}, net and net.available_logistic_robots or -1, net and net.all_logistic_robots or -1)
local chest = {} for _, c in pairs(s.find_entities_filtered{name = "passive-provider-chest", area = {{-20, 78}, {80, 160}}}) do for _, x in pairs(c.get_inventory(defines.inventory.chest).get_contents()) do chest[#chest + 1] = x.name .. "=" .. x.count end end
rcon.print(table.concat(o, " ") .. " grids[" .. table.concat(gr, " ") .. "] chests[" .. table.concat(chest, " ") .. "] works[" .. table.concat(t, " ") .. "]")

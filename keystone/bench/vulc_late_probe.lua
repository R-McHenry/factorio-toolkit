-- reading only
local s, F = game.planets.vulcanus.surface, game.forces.player
local st = F.get_item_production_statistics(s)
local function made(n) return st.get_input_count(n) end
local net = s.find_logistic_network_by_position({-90, 24}, F)
local sn = {} for k, v in pairs(defines.entity_status) do sn[v] = k end
local w = {} for _, e in pairs(s.find_entities_filtered{force = F, type = {"assembling-machine", "rocket-silo", "mining-drill"}}) do
  local r = e.type ~= "mining-drill" and e.get_recipe() local k = (r and r.name or e.name) .. ":" .. (sn[e.status] or "?") w[k] = (w[k] or 0) + 1 end
local t = {} for k, v in pairs(w) do t[#t + 1] = k .. "=" .. v end table.sort(t)
local tw, low = 0, 0 for _, e in pairs(s.find_entities_filtered{name = "steam-turbine"}) do tw = tw + e.energy_generated_last_tick end
for _, e in pairs(s.find_entities_filtered{force = F, type = {"assembling-machine", "furnace", "rocket-silo", "mining-drill"}}) do if e.status == defines.entity_status.no_power or e.status == defines.entity_status.low_power then low = low + 1 end end
rcon.print(string.format("t=%.0f rk=%d parts=%d pu=%d lds=%d rf=%d plastic=%d red=%d calcite=%d calcite_net=%d packs=%d packs_net=%d foundry=%d drill=%d MW=%.1f unpowered=%d bots=%d/%d",
  game.tick / 3600, F.rockets_launched, made("rocket-part"), made("processing-unit"), made("low-density-structure"), made("rocket-fuel"), made("plastic-bar"), made("advanced-circuit"), made("calcite"), net.get_item_count("calcite"), made("metallurgic-science-pack"), net.get_item_count("metallurgic-science-pack"), made("foundry"), made("big-mining-drill"), tw * 60 / 1e6, low, net.available_logistic_robots, net.all_logistic_robots) .. " st[" .. table.concat(t, " ") .. "]")

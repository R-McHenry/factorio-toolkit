-- the bench only: one line for a block. ARGS: NAME X,Y W
-- MW: what the engines gave over the last minute (the grid's own figures). coal/water: what this block's grid has no figure
-- for is summed from its own boilers instead (status), coal from the chest side by the force's count.
local s, F = game.surfaces.nauvis, game.forces.player
local x, y = ARGS.words[2]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local w = tonumber(ARGS.words[3])
local area = {{x - 6, y}, {x + w, y + 14}}
local sn = {} for k, v in pairs(defines.entity_status) do sn[v] = k end
local p = s.find_entities_filtered{area = area, type = "electric-pole"}[1]
local es, W = p.electric_network_statistics, 0
for nm in pairs(es.output_counts) do W = W + es.get_flow_count{name = nm, category = "output", precision_index = defines.flow_precision_index.one_minute, count = false} end
local load = s.find_entities_filtered{area = area, name = "electric-energy-interface"}[1]
local out = {ARGS.words[1], "tick " .. game.tick, string.format("MW=%.1f", W * 60 / 1e6)}
local kinds = {}
for _, e in pairs(s.find_entities_filtered{area = area, name = {"boiler", "steam-engine", "burner-inserter", "offshore-pump"}}) do
  local k = e.name .. "." .. (sn[e.status] or "?") kinds[k] = (kinds[k] or 0) + 1
end
for k, v in pairs(kinds) do out[#out + 1] = k .. ":" .. v end
local coal = 0
for _, e in pairs(s.find_entities_filtered{area = area, type = {"transport-belt", "underground-belt"}}) do coal = coal + e.get_item_count("coal") end
out[#out + 1] = "belt-coal=" .. coal
local st = F.get_item_production_statistics(s) out[#out + 1] = "coal-used-all=" .. math.floor(st.get_output_count("coal"))
local fl = F.get_fluid_production_statistics(s)
out[#out + 1] = "water-all=" .. math.floor(fl.get_output_count("water")) .. " steam-all=" .. math.floor(fl.get_input_count("steam"))
rcon.print(table.concat(out, " "))

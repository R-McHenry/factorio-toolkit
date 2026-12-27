-- the bench only: one line for a block. ARGS: NAME X,Y
-- J = what the turbines have given the block's grid since the start; cells = fuel cells burnt by the force since the start;
-- hot = temperatures of the reactors; ex = coldest and hottest exchanger; t = tick.
local s, F = game.surfaces.nauvis, game.forces.player
local x, y = ARGS.words[2]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local area = {{x, y}, {x + 48, y + 93}}
local sn = {} for k, v in pairs(defines.entity_status) do sn[v] = k end
local out = {ARGS.words[1], "t=" .. game.tick}
local p = s.find_entities_filtered{position = {x + 21.5, y + 6.5}, type = "electric-pole"}[1]
local es, J = p.electric_network_statistics, 0
J = es.get_output_count("steam-turbine")
out[#out + 1] = string.format("J=%.0f", J)
out[#out + 1] = "cells=" .. F.get_item_production_statistics(s).get_output_count("uranium-fuel-cell")
out[#out + 1] = "spent=" .. F.get_item_production_statistics(s).get_input_count("depleted-uranium-fuel-cell")
out[#out + 1] = string.format("water=%.0f", F.get_fluid_production_statistics(s).get_output_count("water"))
local hot, cells = {}, 0
for _, r in pairs(s.find_entities_filtered{area = area, type = "reactor"}) do
  hot[#hot + 1] = math.floor(r.temperature)
  cells = cells + r.get_fuel_inventory().get_item_count() + (r.burner.currently_burning and 1 or 0)
end
out[#out + 1] = "hot=" .. table.concat(hot, ",")
out[#out + 1] = "held=" .. cells
local lo, hi = 1e9, 0
for _, e in pairs(s.find_entities_filtered{area = area, name = "heat-exchanger"}) do
  local t = e.temperature lo = math.min(lo, t) hi = math.max(hi, t) end
out[#out + 1] = string.format("ex=%d..%d", lo, hi)
local kinds = {}
for _, e in pairs(s.find_entities_filtered{area = area, name = {"heat-exchanger", "steam-turbine", "fast-inserter", "long-handed-inserter", "decider-combinator"}}) do
  local k = e.name .. "." .. (sn[e.status] or "?") kinds[k] = (kinds[k] or 0) + 1 end
for k, v in pairs(kinds) do out[#out + 1] = k .. ":" .. v end
local ids = {}
for _, q in pairs({{21.5, 6.5}, {10.5, 42.5}, {13.5, 53.5}}) do
  local e = s.find_entities_filtered{position = {x + q[1], y + q[2]}, type = "electric-pole"}[1]
  ids[#ids + 1] = e and e.electric_network_id or "nil" end
out[#out + 1] = "nets=" .. table.concat(ids, "/")
rcon.print(table.concat(out, " "))

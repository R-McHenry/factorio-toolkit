-- the bench only: one line for the supply. ARGS: X,Y
local s, F = game.surfaces.nauvis, game.forces.player
local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local A = {{x - 20, y}, {x + 90, y + 70}}
local st = F.get_item_production_statistics(s)
local out = {"t=" .. game.tick, "ore=" .. st.get_input_count("uranium-ore"), "u235=" .. st.get_input_count("uranium-235"),
  "u238=" .. st.get_input_count("uranium-238"), "cells=" .. st.get_input_count("uranium-fuel-cell")}
local fl = F.get_fluid_production_statistics(s)
out[#out + 1] = string.format("acid=%.0f", fl.get_output_count("sulfuric-acid"))
local store, spent, keep = 0, 0, 0
for _, c in pairs(s.find_entities_filtered{area = A, name = "steel-chest"}) do
  local inv = c.get_inventory(defines.inventory.chest)
  store = store + inv.get_item_count("uranium-238") spent = spent + inv.get_item_count("depleted-uranium-fuel-cell")
  keep = keep + inv.get_item_count("uranium-235")
end
out[#out + 1] = "u238-stored=" .. store out[#out + 1] = "u235-kept=" .. keep out[#out + 1] = "spent-kept=" .. spent
local sn = {} for k, v in pairs(defines.entity_status) do sn[v] = k end
local kinds = {}
for _, e in pairs(s.find_entities_filtered{area = A, name = {"electric-mining-drill", "centrifuge", "assembling-machine-2"}}) do
  local k = e.name:sub(1, 9) .. "." .. (sn[e.status] or "?") kinds[k] = (kinds[k] or 0) + 1 end
for k, v in pairs(kinds) do out[#out + 1] = k .. ":" .. v end
local p = s.find_entities_filtered{area = A, name = "centrifuge"}[1]
if p then out[#out+1] = "net-ok=" .. tostring(p.is_connected_to_electric_network()) end
rcon.print(table.concat(out, " "))

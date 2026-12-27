-- the bench only: tick, everything produced since the start (items and fluids), and each machine's recipe and state
local s, F = game.planets.vulcanus.surface, game.forces.player
local out = {"tick=" .. game.tick}
local ist, fst = F.get_item_production_statistics(s), F.get_fluid_production_statistics(s)
for n, v in pairs(ist.input_counts) do out[#out + 1] = "made." .. n .. "=" .. v end
for n, v in pairs(fst.input_counts) do out[#out + 1] = "made." .. n .. "=" .. math.floor(v) end
for n, v in pairs(ist.output_counts) do out[#out + 1] = "used." .. n .. "=" .. v end
for n, v in pairs(fst.output_counts) do out[#out + 1] = "used." .. n .. "=" .. math.floor(v) end
local sn = {} for k, v in pairs(defines.entity_status) do sn[v] = k end
local st = {}
for _, e in pairs(s.find_entities_filtered{type = {"assembling-machine", "furnace", "rocket-silo"}}) do
  local r = e.get_recipe() local k = (r and r.name or e.name) .. ":" .. (sn[e.status] or "?") st[k] = (st[k] or 0) + 1 end
for k, v in pairs(st) do out[#out + 1] = "st." .. k .. "=" .. v end
rcon.print(table.concat(out, " "))

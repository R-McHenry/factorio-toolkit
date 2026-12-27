-- the bench only: one line for a block. ARGS: NAME X,Y W H -> tick, crafts finished by recipe, statuses, fluid in tanks, rockets, power
local s, F = game.surfaces.nauvis, game.forces.player
local x, y = ARGS.words[2]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local area = {{x, y}, {x + tonumber(ARGS.words[3]), y + tonumber(ARGS.words[4])}}
local sn = {} for k, v in pairs(defines.entity_status) do sn[v] = k end
local made, st = {}, {}
for _, e in pairs(s.find_entities_filtered{area = area, type = {"assembling-machine", "rocket-silo"}}) do
  local r = e.type == "rocket-silo" and "rocket-part" or e.get_recipe().name
  made[r] = (made[r] or 0) + e.products_finished
  local k = r .. ":" .. (sn[e.status] or "?") st[k] = (st[k] or 0) + 1
end
local out = {ARGS.words[1], "tick=" .. game.tick, "launched=" .. F.rockets_launched, "parts=" .. F.get_item_production_statistics(s).get_input_count("rocket-part")}
for k, v in pairs(made) do out[#out + 1] = "made." .. k .. "=" .. v end
for k, v in pairs(st) do out[#out + 1] = "st." .. k .. "=" .. v end
for _, e in pairs(s.find_entities_filtered{area = area, name = "storage-tank", limit = 1}) do
  for k, v in pairs(e.get_fluid_contents()) do out[#out + 1] = "tank." .. k .. "=" .. math.floor(v) end end
local p = s.find_entities_filtered{area = area, type = "electric-pole"}[1]
if p then local es, t = p.electric_network_statistics, 0
  for nm in pairs(es.input_counts) do t = t + es.get_flow_count{name = nm, category = "input", precision_index = defines.flow_precision_index.one_minute, count = false} end
  out[#out + 1] = "kW=" .. math.floor(t * 60 / 1000) end
rcon.print(table.concat(out, " "))

-- the bench only: one line. Empties the output chests (standing in for rockets) and counts them.
local s, F = game.planets.vulcanus.surface, game.forces.player
local out = {"tick=" .. game.tick}
local ist, fst = F.get_item_production_statistics(s), F.get_fluid_production_statistics(s)
for n, v in pairs(ist.input_counts) do out[#out + 1] = "made." .. n .. "=" .. v end
for n, v in pairs(fst.input_counts) do out[#out + 1] = "made." .. n .. "=" .. math.floor(v) end
for _, c in pairs(s.find_entities_filtered{name = "passive-provider-chest"}) do
  local inv = c.get_inventory(defines.inventory.chest)
  for _, it in pairs(inv.get_contents()) do local k = "chest." .. it.name; storage[k] = (storage[k] or 0) + it.count end
  inv.clear()
end
for k, v in pairs(storage) do if type(k) == "string" and k:match("^chest%.") then out[#out + 1] = k .. "=" .. v end end
local sn = {} for k, v in pairs(defines.entity_status) do sn[v] = k end
local st = {}
for _, e in pairs(s.find_entities_filtered{force = F, type = {"assembling-machine", "mining-drill", "offshore-pump", "generator", "roboport"}}) do
  local what = e.name
  if e.type == "assembling-machine" then what = e.get_recipe() and e.get_recipe().name or e.name
  elseif e.type == "mining-drill" then what = e.name == "pumpjack" and "pumpjack" or ("drill-" .. (e.mining_target and e.mining_target.name or "none")) end
  local k = what .. ":" .. (sn[e.status] or "?") st[k] = (st[k] or 0) + 1 end
for k, v in pairs(st) do out[#out + 1] = "st." .. k .. "=" .. v end
-- the two grids: what each made and drew over the last minute, in MW
local function grid(tag, p)
  local es = p.electric_network_statistics
  local function sum(counts, cat) local t = 0 for n in pairs(counts) do t = t + es.get_flow_count{name = n, category = cat, precision_index = defines.flow_precision_index.one_minute, count = false} end return t * 60 / 1e6 end
  out[#out + 1] = tag .. ".made=" .. string.format("%.2f", sum(es.output_counts, "output"))
  out[#out + 1] = tag .. ".drew=" .. string.format("%.2f", sum(es.input_counts, "input"))
  local bt = {} for n in pairs(es.output_counts) do bt[#bt + 1] = n .. ":" .. string.format("%.1f", es.get_flow_count{name = n, category = "output", precision_index = defines.flow_precision_index.one_minute, count = false} * 60 / 1e6) end
  out[#out + 1] = tag .. ".by=" .. table.concat(bt, ",")
end
local main = s.find_entities_filtered{name = "steam-turbine", limit = 1}[1]
local mp = s.find_entities_filtered{name = "medium-electric-pole", position = main.position, radius = 9, limit = 1}[1]
grid("main", mp)
local rp = s.find_entities_filtered{name = "solar-panel", position = {-103, 37}, radius = 6, limit = 1}[1]
local ip = s.find_entities_filtered{name = "medium-electric-pole", position = rp.position, radius = 6, limit = 1}[1]
grid("robo", ip)
out[#out + 1] = "same=" .. tostring(ip.electric_network_id == mp.electric_network_id)
local nets, low = {}, 0
for _, e in pairs(s.find_entities_filtered{name = "roboport"}) do nets[tostring(e.electric_network_id)] = true if e.energy < 1000000 then low = low + 1 end end
local nn = 0 for _ in pairs(nets) do nn = nn + 1 end
out[#out + 1] = "roboports=" .. #s.find_entities_filtered{name = "roboport"} .. "/nets" .. nn .. "/low" .. low
local ore = 0 for _, e in pairs(s.find_entities_filtered{name = "tungsten-ore", area = {{-465, -50}, {-420, 16}}}) do ore = ore + e.amount end
out[#out + 1] = "ore_left=" .. ore
out[#out + 1] = "wrecks=" .. s.count_entities_filtered{type = "corpse", area = {{-470, -100}, {180, 100}}}
rcon.print(table.concat(out, " "))

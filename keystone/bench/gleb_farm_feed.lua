-- ARGS: none. The farm's test, with one chain segment at 8,-12: given free: its power and water, its packs taken into a
-- chest (read by gleb_farm_stat), rounds in its turrets, and thirty seeds in each tower to plant with.
local s, F = game.planets.gleba.surface, game.forces.player
local function ent(t) t.force = F local e = s.create_entity(t) assert(e, t.name .. " " .. t.position[1] .. "," .. t.position[2]) return e end
ent{name = "transport-belt", position = {7.5, 6.5}, direction = 0}
ent{name = "fast-inserter", position = {7.5, 5.5}, direction = 8}
ent{name = "steel-chest", position = {7.5, 4.5}}
ent{name = "infinity-pipe", position = {7.5, 10.5}}.set_infinity_pipe_filter{name = "water", percentage = 1, mode = "at-least"}
ent{name = "electric-energy-interface", position = {41, -16}}
ent{name = "substation", position = {38, -16}}
local n = 0
F.technologies["construction-robotics"].researched = true
for _, e in pairs(s.find_entities_filtered{name = {"gun-turret", "requester-chest"}, force = F}) do n = n + e.insert{name = "piercing-rounds-magazine", count = 100} end
local towers = 0
for _, e in pairs(s.find_entities_filtered{name = "agricultural-tower", force = F}) do
  towers = towers + 1
  e.get_inventory(2).insert{name = e.position.y > 0 and "yumako-seed" or "jellynut-seed", count = 30}
end
for _, r in pairs(s.find_entities_filtered{name = "roboport", force = F}) do r.get_inventory(defines.inventory.roboport_robot).insert{name = "construction-robot", count = 10} end
for _, c in pairs(s.find_entities_filtered{name = "storage-chest", force = F}) do
  for item, k in pairs{["gun-turret"] = 4, ["fast-inserter"] = 4, ["requester-chest"] = 4, ["medium-electric-pole"] = 4, roboport = 1, ["fast-transport-belt"] = 50, ["agricultural-tower"] = 1, ["piercing-rounds-magazine"] = 100} do c.insert{name = item, count = k} end end
rcon.print("fed: rounds " .. n .. ", towers " .. towers)
-- the farm's pole lines end beside the chain's first pole: joined here (a paste adds no wire to another layout)
local a = s.find_entities_filtered{type = "electric-pole", position = {13.5, -7.5}}[1]
local joined = 0
for _, p in pairs(s.find_entities_filtered{type = "electric-pole", position = a.position, radius = 9}) do
  if p ~= a then a.get_wire_connector(defines.wire_connector_id.pole_copper, true).connect_to(p.get_wire_connector(defines.wire_connector_id.pole_copper, true)) joined = joined + 1 end
end
local nets = {} for _, t in pairs(s.find_entities_filtered{name = "agricultural-tower", force = F}) do nets[#nets + 1] = tostring(t.is_connected_to_electric_network()) end
rcon.print("poles joined " .. joined .. ", towers on a grid " .. table.concat(nets, " "))

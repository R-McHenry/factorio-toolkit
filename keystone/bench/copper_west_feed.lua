-- test means only, after both pastes: the eastern copper district's drills taken away, so that the copper group carries the
-- west alone; the two copper bus heads (x 78, 79) cut and drained; one free source of power beside the core's pole at
-- (163,-192) of the main grid, so that the west is lit only by its own pole line. ARGS: none
local s, F = game.surfaces.nauvis, game.forces.player
local east = 0
for _, e in pairs(s.find_entities_filtered{name = "electric-mining-drill", area = {{440, -190}, {580, -119}}}) do e.destroy() east = east + 1 end
for _, x in pairs({78, 79}) do
  for _, e in pairs(s.find_entities_filtered{area = {{x + 0.1, -254.9}, {x + 0.9, -250.1}}}) do if e.type ~= "resource" and e.type ~= "character" then e.destroy() end end
  assert(s.create_entity{name = "express-transport-belt", position = {x + 0.5, -254.5}, direction = 8, force = F})
  assert(s.create_entity{name = "express-loader", position = {x + 0.5, -253}, direction = 8, force = F, type = "input"})
  local c = assert(s.create_entity{name = "infinity-chest", position = {x + 0.5, -251.5}, force = F})
  c.remove_unfiltered_items = false
end
local p = s.find_entities_filtered{position = {163.5, -191.5}, type = "electric-pole"}[1]
local at = assert(s.find_non_colliding_position("electric-energy-interface", p.position, 6, 0.5, true))
assert(s.create_entity{name = "electric-energy-interface", position = at, force = F})
local pole = s.find_entities_filtered{name = "medium-electric-pole", area = {{-437, 195}, {-294, 250}}}[1]
rcon.print(string.format("east drills removed %d; main network %s, district network %s", east, p.electric_network_id, pole and pole.electric_network_id or "none"))

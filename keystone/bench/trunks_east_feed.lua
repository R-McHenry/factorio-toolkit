-- test means only, after the three pastes: drains at the bus heads and free power. Nothing else is fed: coal comes off the
-- trunks' own mine. ARGS: none
local s, F = game.surfaces.nauvis, game.forces.player
local out = {}
for _, x in pairs({72, 73, 74, 75, 78, 79, 90, 114}) do
  assert(s.create_entity{name = "express-transport-belt", position = {x + 0.5, -254.5}, direction = 8, force = F})
  local l = assert(s.create_entity{name = "express-loader", position = {x + 0.5, -253}, direction = 8, force = F, type = "input"})
  local c = assert(s.create_entity{name = "infinity-chest", position = {x + 0.5, -251.5}, force = F})
  c.remove_unfiltered_items = true
end
-- one free source for each electric network the pastes made, beside one of its poles
local seen, n = {}, 0
for _, p in pairs(s.find_entities_filtered{type = "electric-pole", area = {{40, -340}, {600, 0}}}) do
  local id = p.electric_network_id
  if id and not seen[id] then
    local at = s.find_non_colliding_position("electric-energy-interface", p.position, 3.5, 0.5, true)
    if at then
      assert(s.create_entity{name = "electric-energy-interface", position = at, force = F})
      seen[id] = true n = n + 1
    end
  end
end
rcon.print("drains 8, free sources " .. n)

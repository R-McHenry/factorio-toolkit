-- the bench only. ARGS: X Y [KEEP] of the power block. Everything as after a paste on Aquilo at night: every heat buffer at 15
-- degrees, nothing in any machine but what the robots laid in the towers (40 rocket fuel each). Places the load (drawing nothing yet).
local s, F = game.planets.aquilo.surface, game.forces.player
local X, Y = tonumber(ARGS.words[1]), tonumber(ARGS.words[2])
local area = {{X - 12, Y - 8}, {X + 50, Y + 30}}
for _, e in pairs(s.find_entities_filtered{area = area, name = {"heat-pipe", "heating-tower", "heat-exchanger"}}) do e.temperature = 15 end
for _, e in pairs(s.find_entities_filtered{area = area, name = "heating-tower"}) do e.get_fuel_inventory().insert{name = "rocket-fuel", count = 40} end   -- by robots
local load
for _, p in pairs(s.find_entities_filtered{area = area, name = "medium-electric-pole"}) do
  for _, d in pairs({{3, 0}, {0, 3}, {-3, 0}, {0, -3}}) do
    local at = {p.position.x + d[1], p.position.y + d[2]}
    if not load and s.can_place_entity{name = "electric-energy-interface", position = at, force = F} then load = s.create_entity{name = "electric-energy-interface", position = at, force = F} end
  end
end
assert(load.is_connected_to_electric_network())
load.power_production = 0 load.electric_buffer_size = 1000 load.energy = 0 load.power_usage = 0
s.daytime = 0.75
rcon.print("cold, at night")

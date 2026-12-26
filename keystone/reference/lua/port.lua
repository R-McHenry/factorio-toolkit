-- the bench only: a roboport at X,Y, charged from the bench's power by a pole beside it, so that hands with a stock limit work
local s, F = game.surfaces.nauvis, game.forces.player local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local e = s.create_entity{name = "roboport", position = {x, y}, force = F} s.create_entity{name = "medium-electric-pole", position = {x - 2.5, y + 0.5}, force = F} e.energy = 1e8
rcon.print("roboport, on the grid " .. tostring(e.is_connected_to_electric_network()))

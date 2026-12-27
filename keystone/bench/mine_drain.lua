-- the bench only: takes the whole of a northward belt that leaves a mine at cell X,Y, and powers it. ARGS: X,Y
local s, F = game.surfaces.nauvis, game.forces.player
local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
for k = 1, 3 do assert(s.create_entity{name = "express-transport-belt", position = {x + 0.5, y - k + 0.5}, direction = 0, force = F}) end
assert(s.create_entity{name = "express-loader", position = {x + 0.5, y - 4}, direction = 0, force = F, type = "input"})
local c = s.create_entity{name = "infinity-chest", position = {x + 0.5, y - 5.5}, force = F} c.remove_unfiltered_items = true
assert(s.create_entity{name = "electric-energy-interface", position = {x - 3, y + 4}, force = F})
assert(s.create_entity{name = "medium-electric-pole", position = {x - 0.5, y + 4.5}, force = F})
rcon.print("drain " .. x .. "," .. y)

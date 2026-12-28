-- what a hand's deconstruction planner over the vault does: the spider's robots, standing in reach, mine it
local s, F = game.planets.fulgora.surface, game.forces.player
local v = s.find_entities_filtered{name = "fulgoran-ruin-vault", position = {-40.5, -99.5}, radius = 6}[1]
rcon.print("vault " .. tostring(v ~= nil) .. " ordered " .. tostring(v and v.order_deconstruction(F)))

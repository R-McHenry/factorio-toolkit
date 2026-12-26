-- the bench only: the pipe of Aquilo's brine line at its way into the works (1,14) becomes an endless one
local s, F = game.surfaces.aquilo, game.forces.player local p = s.find_entities_filtered{name = "pipe", position = {1.5, 14.5}, radius = 0.4}[1] local q = p.position p.destroy()
local e = s.create_entity{name = "infinity-pipe", position = q, force = F} e.set_infinity_pipe_filter{name = "lithium-brine", percentage = 1, mode = "at-least"} rcon.print("endless brine at " .. q.x .. "," .. q.y)

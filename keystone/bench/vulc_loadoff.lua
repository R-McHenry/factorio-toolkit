local s = game.planets.vulcanus.surface
for _, e in pairs(s.find_entities_filtered{name = "electric-energy-interface", position = {9, -141}, radius = 1.5}) do e.power_usage = 0 end
rcon.print("load off")

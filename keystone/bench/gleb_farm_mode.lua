-- the bench only (gleb_farm_bench.py). ARGS: shut|open (nobody takes the packs) | dark|light (the main power cut, given back)
local w = ARGS.words[1] local s, F = game.planets.gleba.surface, game.forces.player
local c = s.find_entities_filtered{name = "steel-chest", position = {7.5, 4.5}}[1].get_inventory(defines.inventory.chest)
if w == "shut" then c.set_bar(1) elseif w == "open" then c.set_bar()
elseif w == "dark" then s.find_entities_filtered{name = "electric-energy-interface"}[1].destroy()
elseif w == "light" then s.create_entity{name = "electric-energy-interface", position = {41, -16}, force = F} end
rcon.print(w)

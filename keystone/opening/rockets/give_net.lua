-- TEST ONLY: rocketry and 200 rockets in a storage chest, the spider beside it
game.forces.player.technologies["rocketry"].researched = true
local n = 200
for _, c in pairs(game.surfaces.nauvis.find_entities_filtered{name = "storage-chest"}) do if n > 0 then n = n - c.insert{name = "rocket", count = n} end end

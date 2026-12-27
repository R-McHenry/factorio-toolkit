-- the bench only: no nests and no biters, so that what stands is what was pasted.
local s = game.surfaces.nauvis
local n = 0
for _, e in pairs(s.find_entities_filtered{force = "enemy"}) do e.destroy() n = n + 1 end
game.map_settings.enemy_expansion.enabled = false
game.map_settings.pollution.enabled = false
rcon.print("enemies removed " .. n)

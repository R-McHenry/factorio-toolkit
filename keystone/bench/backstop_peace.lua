-- the bench only: the start map has nests, which bit a row in a long run
game.map_settings.enemy_expansion.enabled = false
local s = game.surfaces.nauvis
s.peaceful_mode = true
local n = 0 for _, e in pairs(s.find_entities_filtered{force = "enemy"}) do e.destroy() n = n + 1 end
rcon.print("enemies removed " .. n)

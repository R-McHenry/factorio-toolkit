-- test means only, before the pastes: no enemies, no pollution. ARGS: none
local s, F = game.surfaces.nauvis, game.forces.player
local nests = 0
for _, e in pairs(s.find_entities_filtered{force = "enemy"}) do e.destroy() nests = nests + 1 end
game.map_settings.enemy_expansion.enabled = false
game.map_settings.pollution.enabled = false
s.clear_pollution()
F.technologies["steel-processing"].researched = true
rcon.print("enemies removed " .. nests)

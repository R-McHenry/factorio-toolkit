-- the bench only: nobody attacks anybody, and what nests stand in the boxes X0,Y0,X1,Y1 given are gone: to see a works run, not its guard (the asteroids are of the enemy too: with this in force no ship over that game fires a shot)
local e, p = game.forces.enemy, game.forces.player e.set_cease_fire(p, true) p.set_cease_fire(e, true) local n = 0
for _, u in pairs(game.surfaces.nauvis.find_entities_filtered{force = "enemy", type = "unit"}) do u.destroy() end
for _, w in ipairs(ARGS.words) do local a, b, c, d = w:match("(-?%d+),(-?%d+),(-?%d+),(-?%d+)") for _, u in pairs(game.surfaces.nauvis.find_entities_filtered{force = "enemy", type = {"unit-spawner", "turret"}, area = {{tonumber(a), tonumber(b)}, {tonumber(c), tonumber(d)}}}) do u.destroy() n = n + 1 end end
game.map_settings.enemy_expansion.enabled = false rcon.print("peace; " .. n .. " nests and worms gone")

-- ARGS: none. What the farm's test is given: every recipe, inserter capacity, bullet damage and shooting speed 1..4; wild
-- plants and rocks taken from where pieces go (robots mine them); water under them filled (the landfill is counted by
-- gleb_farm_make.py). Enemies as the seed has them.
local s, F = game.planets.gleba.surface, game.forces.player
for _, r in pairs(F.recipes) do r.enabled = true end
for i = 1, 4 do for _, n in pairs{"inserter-capacity-bonus-", "physical-projectile-damage-", "weapon-shooting-speed-"} do F.technologies[n .. i].researched = true end end
for _, e in pairs(s.find_entities_filtered{area = {{6, -14}, {86, 36}}}) do if e.force.name ~= "enemy" and e.type ~= "resource" then e.destroy() end end
rcon.print("ready, tick " .. game.tick)

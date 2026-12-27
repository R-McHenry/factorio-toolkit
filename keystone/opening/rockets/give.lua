-- TEST ONLY: what rocketry and the works would give: the study, 200 rockets in the spider, evolution as at minute 90
local f = game.forces.player
f.technologies["rocketry"].researched = true
local s = game.surfaces.nauvis
game.forces.enemy.set_evolution_factor(0.08, s)
local u = s.find_entities_filtered{name = "spidertron"}[1]
rcon.print("trunk took " .. u.get_inventory(defines.inventory.spider_trunk).insert{name = "rocket", count = 200})
local ammo = u.get_inventory(defines.inventory.spider_ammo)
local moved = 0
for i = 1, #ammo do local n = ammo[i].set_stack{name = "rocket", count = 50} and 50 or 0 moved = moved + n end
u.get_inventory(defines.inventory.spider_trunk).remove{name = "rocket", count = moved}
local p = u.vehicle_automatic_targeting_parameters
rcon.print("ammo slots " .. #ammo .. " filled " .. moved .. " auto without gunner " .. tostring(p.auto_target_without_gunner))

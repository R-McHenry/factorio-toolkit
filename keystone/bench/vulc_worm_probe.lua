-- reading only: the block, the worm, and what else of ours is lost
local s, F = game.planets.vulcanus.surface, game.forces.player
local t = s.find_entities_filtered{name = "gun-turret", force = F} local r = 0
for _, e in pairs(t) do r = r + e.get_inventory(defines.inventory.turret_ammo).get_item_count() end
local g = s.count_entities_filtered{name = "entity-ghost", force = F}
local T = s.get_territory_for_chunk({-9, -1}) local u = T and T.get_segmented_units()[1]
local w = "DEAD" if u then local b = u.get_body_nodes()[1] w = string.format("%d,%d hp %d", b.x, b.y, u.health) end
local other = s.count_entities_filtered{force = F} - s.count_entities_filtered{force = F, name = {"gun-turret", "construction-robot", "logistic-robot"}} - g
local net = s.find_logistic_network_by_position({-90, 24}, F)
rcon.print(string.format("t=%.2f turrets %d mags %d ghosts %d worm %s others %d robots %d/%d", game.tick / 3600, #t, r, g, w, other, net and net.all_construction_robots or -1, net and net.all_logistic_robots or -1))

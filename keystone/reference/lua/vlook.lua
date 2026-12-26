-- reading: a fight on Vulcanus in one line: turrets, their rounds, how many are empty, ghosts, the spider, the worms near
local s = game.surfaces.vulcanus local t, r, z, g = 0, 0, 0, 0
for _, e in pairs(s.find_entities_filtered{name = "gun-turret"}) do t = t + 1 local n = e.get_inventory(defines.inventory.turret_ammo).get_item_count() r = r + n if n == 0 then z = z + 1 end end
g = s.count_entities_filtered{ghost_name = "gun-turret"} local o = "turrets " .. t .. " rounds " .. r .. " empty " .. z .. " ghosts " .. g
for _, e in pairs(s.find_entities_filtered{name = "spidertron"}) do o = o .. string.format(" | spider %d,%d hp %d mags %d guns %d", e.position.x, e.position.y, e.health, e.get_inventory(defines.inventory.spider_trunk).get_item_count("firearm-magazine"), e.get_inventory(defines.inventory.spider_trunk).get_item_count("gun-turret")) end
for _, e in pairs(s.find_entities_filtered{type = "segmented-unit", area = {{-150, -260}, {90, -60}}}) do o = o .. string.format(" | worm %d,%d hp %d", e.position.x, e.position.y, e.health) end rcon.print(o)

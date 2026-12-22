local s = game.surfaces.vulcanus
local n, a = 0, 0 for _, t in pairs(s.find_entities_filtered{name = "gun-turret"}) do n = n + 1 a = a + t.get_inventory(defines.inventory.turret_ammo).get_item_count() end
rcon.print("   turrets " .. n .. " ammo " .. a)

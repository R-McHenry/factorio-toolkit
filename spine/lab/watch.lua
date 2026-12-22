-- on vulcanus: spider, mines, turrets and rounds, the worm nearest: position, health, speed
local s = game.surfaces.vulcanus
local n, a = 0, 0 for _, t in pairs(s.find_entities_filtered{name = "gun-turret"}) do n = n + 1 a = a + t.get_inventory(defines.inventory.turret_ammo).get_item_count() end
local o = ""
for _, u in pairs(s.find_entities_filtered{type = "segmented-unit"}) do o = o .. string.format(" | %d,%d hp %d", u.position.x, u.position.y, u.health) end
for _, q in pairs(s.get_territories()) do for _, k in pairs(q.get_segmented_units()) do local p = k.segments[1].position if math.abs(p.x) + math.abs(p.y) < 320 then o = o .. string.format(" | %s %d,%d hp %d", tostring(k.activity_mode), p.x, p.y, k.health) end end end
local sp = s.find_entities_filtered{name = "spidertron"}[1]
rcon.print(string.format("t %d mines %d turrets %d rounds %d spider %d", game.tick, s.count_entities_filtered{name = "land-mine"}, n, a, sp and sp.health or 0) .. o)

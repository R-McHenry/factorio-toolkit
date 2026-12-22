-- the bench only: every demolisher within ARGS radius (default 300) of the spider, the turrets that stand and their rounds
local s = game.surfaces.vulcanus
local sp = s.find_entities_filtered{name = "spidertron"}[1]
local n, a = 0, 0 for _, t in pairs(s.find_entities_filtered{name = "gun-turret"}) do n = n + 1 a = a + t.get_inventory(defines.inventory.turret_ammo).get_item_count() end
local o = ""
for _, q in pairs(s.get_territories()) do for _, k in pairs(q.get_segmented_units()) do local p = k.segments[1].position
  if sp and math.abs(p.x - sp.position.x) + math.abs(p.y - sp.position.y) < tonumber(ARGS.words[1] or 300) then o = o .. string.format(" | %s %d,%d hp %d", k.prototype.name, p.x, p.y, k.health) end end end
rcon.print(string.format("spider %d,%d hp %d, turrets %d rounds %d", sp and sp.position.x or 0, sp and sp.position.y or 0, sp and sp.health or 0, n, a) .. o)

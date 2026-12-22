local s = game.surfaces.nauvis
local sp = s.find_entities_filtered{type = "spider-vehicle"}[1]
local n = {} for _, e in pairs(s.find_entities_filtered{force = "enemy"}) do if e.type == "unit-spawner" or e.type == "turret" then local k = math.floor(e.position.x / 60 + 0.5) * 60 .. "," .. math.floor(e.position.y / 60 + 0.5) * 60 n[k] = (n[k] or 0) + 1 end end
rcon.print(string.format("%.2f spider %d,%d hp %d robots %d/%d mines aboard %d placed %d ghosts %d nests %s", game.tick / 3600, sp.position.x, sp.position.y, sp.health,
  sp.logistic_network and sp.logistic_network.available_construction_robots or -1, sp.logistic_network and sp.logistic_network.all_construction_robots or -1, sp.get_inventory(defines.inventory.spider_trunk).get_item_count("land-mine"),
  s.count_entities_filtered{name = "land-mine"}, s.count_entities_filtered{name = "entity-ghost"}, serpent.line(n)))

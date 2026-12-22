-- the bench only: the spider's trunk filled for a raid, techs as far as four packs
local s, f = game.surfaces.nauvis, game.forces.player
local sp = s.find_entities_filtered{type = "spider-vehicle"}[1]
local t = sp.get_inventory(defines.inventory.spider_trunk)
rcon.print("trunk " .. serpent.line(t.get_contents()))
t.insert{name = "land-mine", count = 300} t.insert{name = "construction-robot", count = 20 - t.get_item_count("construction-robot")} t.insert{name = "repair-pack", count = 50}
rcon.print("robots " .. sp.logistic_network.all_construction_robots .. " bonus " .. f.get_ammo_damage_modifier("landmine"))

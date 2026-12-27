local s = game.surfaces.nauvis
local u = s.find_entities_filtered{name = "spidertron"}[1]
local tur, mags, gh = 0, 0, 0
for _, e in pairs(s.find_entities_filtered{name = "gun-turret"}) do tur = tur + 1 mags = mags + e.get_inventory(1).get_item_count() end
for _ in pairs(s.find_entities_filtered{ghost_name = "gun-turret"}) do gh = gh + 1 end
local w, sp, units = 0, 0, 0
for _, e in pairs(s.find_entities_filtered{force = "enemy", area = {{440, -300}, {540, -10}}}) do
  if e.type == "turret" then w = w + 1 elseif e.type == "unit-spawner" then sp = sp + 1 elseif e.type == "unit" then units = units + 1 end end
local br = s.find_entities_filtered{name = "construction-robot", area={{440,-240},{520,-150}}}
local trunk = u and u.get_inventory(defines.inventory.spider_trunk).get_item_count("construction-robot") or -1
local pr = #s.find_entities_filtered{name = "item-request-proxy"}
local bots = u and (u.logistic_network and u.logistic_network.all_construction_robots or 0) or -1
helpers.write_file("guns.txt", string.format("air %d trunk %d proxy %d bots %d | %.1fs tur %d mags %d ghost %d worms %d spawners %d biters %d spider %s\n", #br, trunk, pr, bots, game.tick / 60, tur, mags, gh, w, sp, units, u and math.floor(u.health) or "DEAD"), true)

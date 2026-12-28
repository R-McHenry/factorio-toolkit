local s = game.surfaces.nauvis
local u = s.find_entities_filtered{name = "spidertron"}[1]
local G = {n5 = {488, -40}, n4 = {502, -191}, n3 = {478, -258}, n2 = {224, -261}, n1 = {91, -275}}
local n = {}
for g, c in pairs(G) do
  n[#n + 1] = g .. "=" .. (s.is_chunk_generated({math.floor(c[1] / 32), math.floor(c[2] / 32)}) and #s.find_entities_filtered{force = "enemy", type = {"unit-spawner", "turret"}, position = c, radius = 40} or "?")
end
table.sort(n)
local a, t = 0, 0
if u then a = u.get_inventory(defines.inventory.spider_ammo).get_item_count("rocket") t = u.get_inventory(defines.inventory.spider_trunk).get_item_count("rocket") end
rcon.print(string.format("NESTS %.2f %s | rockets ammo %d trunk %d | spider %s | enemy units %d | evo %.3f", game.tick / 3600, table.concat(n, " "), a, t,
  u and (math.floor(u.health) .. " at " .. math.floor(u.position.x) .. "," .. math.floor(u.position.y)) or "DEAD",
  s.count_entities_filtered{force = "enemy", type = "unit"}, game.forces.enemy.get_evolution_factor(s)))

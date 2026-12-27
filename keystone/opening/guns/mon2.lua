-- reading only: the nest groups, turrets, magazines, the spider and what was lost, appended to script-output/guns2.txt
local s = game.surfaces.nauvis
local u = s.find_entities_filtered{name = "spidertron"}[1]
local groups = {n5 = {488, -40}, n4 = {502, -191}, n3 = {478, -258}, n2 = {224, -261}, n1 = {91, -275}}
local g = {}
for n, c in pairs(groups) do
  local gen = s.is_chunk_generated({math.floor(c[1] / 32), math.floor(c[2] / 32)})
  g[#g + 1] = n .. "=" .. (gen and #s.find_entities_filtered{force = "enemy", type = {"unit-spawner", "turret"}, position = c, radius = 32} or "?")
end
table.sort(g)
local tur, mags = 0, 0
local where = {}
for _, e in pairs(s.find_entities_filtered{name = "gun-turret"}) do local k = math.floor(e.position.x / 16) * 16 .. ":" .. math.floor(e.position.y / 16) * 16 where[k] = (where[k] or 0) + 1 end
local wh = {} for k, v in pairs(where) do wh[#wh + 1] = k .. "x" .. v end
local marked = #s.find_entities_filtered{name = "gun-turret", to_be_deconstructed = true}
for _, e in pairs(s.find_entities_filtered{name = "gun-turret"}) do tur = tur + 1 mags = mags + e.get_inventory(1).get_item_count() end
local net = game.forces.player.find_logistic_network_by_position({8, 8}, s)
local rp = {}
for _, r in pairs(s.find_entities_filtered{name = "roboport"}) do rp[#rp + 1] = r.get_item_count("construction-robot") end
local bots = string.format("bots all %d free %d chests %d spidernet %d ports %s", net and net.all_construction_robots or -1, net and net.available_construction_robots or -1, net and net.get_item_count("construction-robot") or -1, u and u.logistic_network and u.logistic_network.all_construction_robots or -1, table.concat(rp, "/"))
local lost = game.forces.player.get_kill_count_statistics(s).output_counts
local t = u and u.get_inventory(defines.inventory.spider_trunk)
helpers.write_file("guns2.txt", string.format("%.1f %s | turrets %d mags %d | stock turret %d mag %d | spider %s trunk t%d m%d r%d | lost turret %d robot %d pole %d | evo %.3f %s\n", game.tick / 3600,
  table.concat(g, " "), tur, mags, net and net.get_item_count("gun-turret") or -1, net and net.get_item_count("firearm-magazine") or -1,
  u and (math.floor(u.health) .. " at " .. math.floor(u.position.x) .. "," .. math.floor(u.position.y)) or "DEAD",
  t and t.get_item_count("gun-turret") or 0, t and t.get_item_count("firearm-magazine") or 0, t and t.get_item_count("construction-robot") or 0,
  lost["gun-turret"] or 0, lost["construction-robot"] or 0, lost["small-electric-pole"] or 0, game.forces.enemy.get_evolution_factor(s), bots .. " marked " .. marked .. " at " .. table.concat(wh, " ")), true)

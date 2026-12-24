-- fk game --file lab/nests_all.lua [RADIUS]: every group of nests within RADIUS of the base (default 420): spawners, worms, the pollution over it, units about.
local s, R = game.surfaces.nauvis, tonumber(... or 420)
local groups = {}
for _, e in pairs(s.find_entities_filtered{type = "unit-spawner", force = "enemy", position = {80, 80}, radius = R}) do
  local g
  for _, o in pairs(groups) do if math.abs(o.x - e.position.x) < 30 and math.abs(o.y - e.position.y) < 30 then g = o end end
  if not g then g = {x = e.position.x, y = e.position.y, n = 0} groups[#groups + 1] = g end
  g.n = g.n + 1
end
table.sort(groups, function(a, b) return (a.x - 80) ^ 2 + (a.y - 80) ^ 2 < (b.x - 80) ^ 2 + (b.y - 80) ^ 2 end)
for _, g in pairs(groups) do
  rcon.print(("%d,%d spawners %d worms %d pollution %.0f units %d"):format(g.x, g.y, g.n, s.count_entities_filtered{type = "turret", force = "enemy", position = {g.x, g.y}, radius = 40},
    s.get_pollution{g.x, g.y}, s.count_entities_filtered{type = "unit", force = "enemy", position = {g.x, g.y}, radius = 40}))
end

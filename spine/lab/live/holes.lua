-- holes.lua : where pieces are missing right now, by 40-cell squares, with the enemies and nests standing within 60 cells of each
local s, c = game.surfaces.nauvis, {}
for _, g in pairs(s.find_entities_filtered{type = "entity-ghost"}) do
  local x, y = math.floor(g.position.x / 40) * 40, math.floor(g.position.y / 40) * 40
  local k = x .. "," .. y
  c[k] = c[k] or {x = x + 20, y = y + 20, n = {}, sum = 0}
  c[k].n[g.ghost_name], c[k].sum = (c[k].n[g.ghost_name] or 0) + 1, c[k].sum + 1
end
local t = {}
for k, v in pairs(c) do
  local a = {{v.x - 60, v.y - 60}, {v.x + 60, v.y + 60}}
  t[#t + 1] = {v.sum, k .. " " .. serpent.line(v.n) .. " units " .. s.count_entities_filtered{type = "unit", force = "enemy", area = a} .. " nests " .. s.count_entities_filtered{type = {"unit-spawner", "turret"}, force = "enemy", area = a}}
end
table.sort(t, function(a, b) return a[1] > b[1] end)
rcon.print(string.format("%.3f h", game.tick / 216000))
for i = 1, math.min(#t, 12) do rcon.print(t[i][2]) end

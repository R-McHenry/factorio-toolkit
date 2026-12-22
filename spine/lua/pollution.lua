-- reads: the pollution cloud's box, and the nests nearest to it
local s = game.surfaces.nauvis
local x0, y0, x1, y1, tot = 1e9, 1e9, -1e9, -1e9, 0
for c in s.get_chunks() do
  local p = s.get_pollution({c.x * 32 + 16, c.y * 32 + 16})
  if p > 0 then tot = tot + p
    x0 = math.min(x0, c.x * 32); y0 = math.min(y0, c.y * 32); x1 = math.max(x1, c.x * 32 + 31); y1 = math.max(y1, c.y * 32 + 31) end
end
rcon.print(string.format("cloud %d,%d..%d,%d total %d evolution %.3f", x0, y0, x1, y1, tot, game.forces.enemy.get_evolution_factor(s)))
local seen = {}
for _, e in pairs(s.find_entities_filtered{force = "enemy", type = {"unit-spawner", "turret"}}) do
  local k = math.floor(e.position.x / 48) .. "," .. math.floor(e.position.y / 48)
  local r = seen[k] or {n = 0, t = 0, x = e.position.x, y = e.position.y}
  if e.type == "turret" then r.t = r.t + 1 else r.n = r.n + 1 end
  seen[k] = r
end
local l = {}
for _, r in pairs(seen) do
  local dx = math.max(x0 - r.x, 0, r.x - x1); local dy = math.max(y0 - r.y, 0, r.y - y1)
  r.d = math.sqrt(dx * dx + dy * dy); r.p = s.get_pollution({r.x, r.y}); l[#l + 1] = r
end
table.sort(l, function(a, b) return a.d < b.d end)
for i = 1, math.min(14, #l) do rcon.print(string.format("  nest %d,%d spawners %d worms %d, %d from the cloud, pollution %.1f", l[i].x, l[i].y, l[i].n, l[i].t, l[i].d, l[i].p)) end

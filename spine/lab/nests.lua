-- game --file lab/nests.lua [SURFACE]: every nest by cluster: middle, size, spawners, worms, how far from the spine's middle (100,150)
local s = game.surfaces[ARGS and ARGS.words[1] or "nauvis"]
local L, used, out = s.find_entities_filtered{force = "enemy", type = {"unit-spawner", "turret"}}, {}, {}
for i, a in pairs(L) do if not used[i] then
  local q, x0, y0, x1, y1, n, sp = {i}, 1e9, 1e9, -1e9, -1e9, 0, 0 used[i] = true
  while #q > 0 do local e = L[table.remove(q)] local p = e.position n = n + 1 if e.type == "unit-spawner" then sp = sp + 1 end
    x0, y0, x1, y1 = math.min(x0, p.x), math.min(y0, p.y), math.max(x1, p.x), math.max(y1, p.y)
    for j, b in pairs(L) do if not used[j] and (b.position.x - p.x) ^ 2 + (b.position.y - p.y) ^ 2 < 900 then used[j] = true q[#q + 1] = j end end end
  local cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
  out[#out + 1] = {math.sqrt((cx - 100) ^ 2 + (cy - 150) ^ 2), string.format("%4.0f,%4.0f size %.0fx%.0f spawners %d worms %d", cx, cy, x1 - x0, y1 - y0, sp, n - sp)} end end
table.sort(out, function(a, b) return a[1] < b[1] end)
rcon.print(string.format("%.2f h", game.tick / 216000)) for _, l in ipairs(out) do rcon.print(string.format("%4.0f away: ", l[1]) .. l[2]) end

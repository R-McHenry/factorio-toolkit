-- reading only: enemy nests and worms by cluster (joined within 25 cells), nearest to X,Y first; units near; evolution. ARGS X,Y [N]
local s = game.surfaces.nauvis local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local c = {} for _, e in pairs(s.find_entities_filtered{force = "enemy", type = {"unit-spawner", "turret"}}) do local p, hit = e.position, nil
  for _, k in ipairs(c) do if math.abs(k.x - p.x) < 25 and math.abs(k.y - p.y) < 25 then hit = k break end end
  if not hit then hit = {x = p.x, y = p.y, n = 0, w = 0} c[#c + 1] = hit end if e.type == "turret" then hit.w = hit.w + 1 else hit.n = hit.n + 1 end end
table.sort(c, function(a, b) return (a.x - x) ^ 2 + (a.y - y) ^ 2 < (b.x - x) ^ 2 + (b.y - y) ^ 2 end)
for i = 1, math.min(#c, tonumber(ARGS.words[2] or 25)) do local k = c[i] rcon.print(string.format("%d,%d nests %d worms %d away %d", k.x, k.y, k.n, k.w, math.sqrt((k.x - x) ^ 2 + (k.y - y) ^ 2))) end
rcon.print("evolution " .. game.forces.enemy.get_evolution_factor(s) .. " units " .. s.count_entities_filtered{force = "enemy", type = "unit"} .. " clusters " .. #c .. " tick " .. game.tick)

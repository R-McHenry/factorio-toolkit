-- reading: Vulcanus ground that belongs to no worm, along a worm's round. ARGS [r=12: how near the block's middle is to the round at most] [worm=X,Y near which its unit is]
local s = game.surfaces.vulcanus local r = tonumber(ARGS.kv.r or 14)
local T for _, t in pairs(s.get_territories()) do local u = t.get_segmented_units()[1] if u then local b = u.get_body_nodes()[1] local x, y = b.x or b[1], b.y or b[2] if math.abs(x + 40) < 90 and math.abs(y + 140) < 90 then T = t end end end
if not T then rcon.print("no worm there") return end
local path = T.get_patrol_path() local P = {} for k, p in pairs(path) do local q = path[k % #path + 1] local x, y, u, v = p.x or p[1], p.y or p[2], q.x or q[1], q.y or q[2] for f = 0, 7 do P[#P + 1] = {x + (u - x) * f / 8, y + (v - y) * f / 8} end end
local function owned(cx, cy) return s.get_territory_for_chunk({cx, cy}) ~= nil end
local rows = {} for cy = -8, 0 do local l = "" for cx = -6, 4 do local t = s.get_territory_for_chunk({cx, cy}) l = l .. (t == nil and "." or (t == T and "W" or "o")) end rcon.print(string.format("%5d ", cy * 32) .. l) end
local best = {} for x = -150, 100, 4 do for y = -220, 10, 4 do local ok = true for _, c in pairs{{x - 16, y - 12}, {x + 15, y - 12}, {x - 16, y + 11}, {x + 15, y + 11}, {x, y}} do if owned(math.floor(c[1] / 32), math.floor(c[2] / 32)) then ok = false end end
  if ok then local d = 1e9 for _, p in pairs(P) do d = math.min(d, ((p[1] - x) ^ 2 + (p[2] - y) ^ 2) ^ .5) end if d < 45 then best[#best + 1] = {d, x, y} end end end end
table.sort(best, function(a, b) return a[1] < b[1] end) for i = 1, math.min(8, #best) do rcon.print(string.format("middle %d,%d is %.0f from the round", best[i][2], best[i][3], best[i][1])) end

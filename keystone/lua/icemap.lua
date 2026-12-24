-- reading: SURFACE's ground, a letter for 8 cells: # solid all over, + partly, . ocean. ARGS SURFACE X0,Y0,X1,Y1
local w = ARGS.words local s = game.surfaces[w[1]] local a, b, c, d = w[2]:match("(-?%d+),(-?%d+),(-?%d+),(-?%d+)")
for y = tonumber(b), tonumber(d), 8 do local r = {} for x = tonumber(a), tonumber(c), 8 do local n = 0 for i = 0, 3 do for j = 0, 3 do if not s.get_tile(x + 2 * i, y + 2 * j).collides_with("water_tile") then n = n + 1 end end end r[#r + 1] = n == 16 and "#" or n > 0 and "+" or "." end rcon.print(string.format("%5d ", y) .. table.concat(r)) end

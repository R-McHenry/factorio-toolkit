-- what a ring belt holds, by item, and its room. ARGS: X0,Y0,X1,Y1 (the ring's corners)
local x0, y0, x1, y1 = ARGS.words[1]:match("(-?%d+),(-?%d+),(-?%d+),(-?%d+)") x0, y0, x1, y1 = tonumber(x0), tonumber(y0), tonumber(x1), tonumber(y1)
local c, n = {}, 0
for _, b in pairs(game.surfaces.nauvis.find_entities_filtered{type = "transport-belt", area = {{x0, y0}, {x1 + 1, y1 + 1}}}) do
  local x, y = math.floor(b.position.x), math.floor(b.position.y)
  if x == x0 or x == x1 or y == y0 or y == y1 then n = n + 1 for i = 1, 2 do for _, k in pairs(b.get_transport_line(i).get_contents()) do c[k.name] = (c[k.name] or 0) + k.count end end end
end
local o, t = {}, 0 for k, v in pairs(c) do o[#o + 1] = k .. " " .. v t = t + v end table.sort(o)
rcon.print(t .. " of " .. n * 8 .. ": " .. table.concat(o, ", "))

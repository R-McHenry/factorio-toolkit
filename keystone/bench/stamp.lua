-- the bench only: every built thing in the area, with the game's own number for it. ARGS: X,Y W H
local s = game.surfaces.nauvis
local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local w, h = tonumber(ARGS.words[2]), tonumber(ARGS.words[3])
local t = {}
for _, e in pairs(s.find_entities_filtered{area = {{x, y}, {x + w, y + h}}, force = "player"}) do
  t[#t + 1] = string.format("%s %s %.1f,%.1f %d", tostring(e.unit_number), e.name, e.position.x, e.position.y, e.direction)
end
table.sort(t) rcon.print(table.concat(t, "\n"))

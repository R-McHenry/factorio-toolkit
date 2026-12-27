-- the bench only: a long red-circuit cut at once: empties the red trunk and every branch of it, and the feed. ARGS: X,Y W
local s = game.surfaces.nauvis
local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local n = 0
for _, e in pairs(s.find_entities_filtered{area = {{x - 6, y}, {x + tonumber(ARGS.words[2]), y + 37}}, type = {"transport-belt", "underground-belt", "splitter", "loader"}}) do
  for i = 1, e.get_max_transport_line_index() do local l = e.get_transport_line(i) local k = l.get_item_count("advanced-circuit") if k > 0 then n = n + l.remove_item{name = "advanced-circuit", count = k} end end
end
local c = s.find_entities_filtered{position = {x - 5.5, y + 15.5}, name = "steel-chest"}[1]
c.remove_item{name = "advanced-circuit", count = 100000}
rcon.print("red taken off the belts: " .. n)

-- the bench only: what each cell of the row has made so far, red and cable, the fill of the trunk belts at each cell's west edge,
-- and the hands on copper. ARGS: X,Y N
local s = game.surfaces.nauvis
local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
for c = 0, tonumber(ARGS.words[2]) - 1 do
  local x0 = x + 3 + 45 * c
  local r, k, idle = 0, 0, {}
  for _, e in pairs(s.find_entities_filtered{area = {{x0, y}, {x0 + 45, y + 18}}, type = "assembling-machine"}) do
    if e.get_recipe().name == "copper-cable" then k = k + e.products_finished else r = r + e.products_finished end
  end
  local fill = {}
  for _, row in ipairs({0, 2, 9, 10, 17}) do
    local b = s.find_entities_filtered{position = {x0 + 0.5, y + row + 0.5}, type = {"transport-belt", "underground-belt"}}[1]
    fill[#fill + 1] = b and string.format("%d:%d+%d", row, #b.get_transport_line(1), #b.get_transport_line(2)) or "-"
  end
  rcon.print(string.format("cell %d red %d cable %d  items on the belt tile at its west edge %s", c + 1, r, k, table.concat(fill, " ")))
end

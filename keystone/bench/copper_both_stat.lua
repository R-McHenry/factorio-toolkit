-- one reading as a line of json: plates the eastern and western copper furnaces have made, items on the two copper heads, how far
-- the electric furnaces and a core assembler are supplied (energy held of what they can hold). ARGS: none
local s = game.surfaces.nauvis
local function made(area)
  local n = 0
  for _, e in pairs(s.find_entities_filtered{type = "furnace", area = area}) do n = n + e.products_finished end
  return n
end
local out = {tick = game.tick, east = made({{446, -188}, {516, -120}}), west = made({{-368, 198}, {-290, 250}}), heads = {}}
for _, x in ipairs({78, 79}) do
  local n = 0
  for _, e in pairs(s.find_entities_filtered{area = {{x + .1, -240}, {x + .9, -230.1}}, type = "transport-belt"}) do
    n = n + e.get_transport_line(1).get_item_count() + e.get_transport_line(2).get_item_count() end
  out.heads[#out.heads + 1] = n
end
local full, all = 0, 0
for _, e in pairs(s.find_entities_filtered{type = "assembling-machine", area = {{72, -255}, {420, 285}}}) do
  full = full + e.energy all = all + e.electric_buffer_size end
out.sat = all > 0 and full / all or 0
rcon.print(helpers.table_to_json(out))

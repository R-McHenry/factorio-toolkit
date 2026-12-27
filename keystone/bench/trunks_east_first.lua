-- what lies on the last belt above each head now. ARGS: none
local s = game.surfaces.nauvis
local out = {"tick " .. game.tick}
for _, x in ipairs({72, 73, 74, 75, 78, 79, 90, 114}) do
  local e = s.find_entities_filtered{position = {x + 0.5, -255.5}, type = "transport-belt"}[1]
  local n = 0
  if e then for i = 1, 2 do n = n + e.get_transport_line(i).get_item_count() end end
  out[#out + 1] = x .. "=" .. n
end
rcon.print(table.concat(out, " "))

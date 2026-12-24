-- the bench only: takes ITEM off every belt downstream of X,Y. ARGS X,Y ITEM
local s = game.surfaces.nauvis local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") local item = ARGS.words[2] local q = {s.find_entities_filtered{position = {x + .5, y + .5}, type = {"transport-belt", "underground-belt", "splitter"}}[1]} local seen, n, k = {}, 0, 0
while #q > 0 do local b = table.remove(q) if b and b.valid and not seen[b.unit_number] and k < 4000 then seen[b.unit_number] = true k = k + 1
  for i = 1, b.get_max_transport_line_index() do n = n + b.get_transport_line(i).remove_item{name = item, count = 100} end
  for _, o in pairs(b.belt_neighbours.outputs) do q[#q + 1] = o end if b.type == "underground-belt" and b.belt_to_ground_type == "input" then q[#q + 1] = b.underground_belt_neighbour end end end
rcon.print(n .. " " .. item .. " off " .. k .. " belts")

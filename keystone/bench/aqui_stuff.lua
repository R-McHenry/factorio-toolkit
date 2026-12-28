-- the bench only, for a "really full" test: ARGS X0 Y0 X1 Y1 ITEM: every crafter of the box whose recipe makes ITEM gets its
-- output slot filled, and every belt that carries ITEM is packed with it
local s, w = game.planets.aquilo.surface, ARGS.words
local area = {{tonumber(w[1]), tonumber(w[2])}, {tonumber(w[3]), tonumber(w[4])}}
local item, plants, belts = w[5], 0, 0
for _, e in pairs(s.find_entities_filtered{area = area, type = "assembling-machine"}) do
  local r = e.get_recipe()
  if r and r.name == item then e.get_output_inventory().insert{name = item, count = 1000} plants = plants + 1 end
end
for _, b in pairs(s.find_entities_filtered{area = area, type = {"transport-belt", "underground-belt", "splitter"}}) do
  for i = 1, b.get_max_transport_line_index() do
    local l = b.get_transport_line(i)
    if l.get_item_count(item) > 0 then for k = 0, 8 do if l.can_insert_at(k / 8) then l.insert_at(k / 8, {name = item, count = 1}) belts = belts + 1 end end end
  end
end
rcon.print("stuffed " .. item .. ": " .. plants .. " machines, " .. belts .. " on belts")

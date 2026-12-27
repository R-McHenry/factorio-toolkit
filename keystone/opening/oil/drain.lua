-- TEST ONLY: takes what has reached the ends of the block's output belts: all the red circuits, and sulfur only as fast
-- as thirty blue packs a minute would (15 a minute: one every 4 s), so that the gas goes where it would go
for _, p in pairs{{64, 12}, {64, -12}} do
  for _, b in pairs(game.surfaces.nauvis.find_entities_filtered{type = "transport-belt", position = {p[1] + 0.5, p[2] + 0.5}}) do
    if p[2] == 12 then for i = 1, 2 do b.get_transport_line(i).clear() end
    elseif game.tick % 240 < 60 then
      for i = 1, 2 do local l = b.get_transport_line(i) if #l > 0 then l.remove_item{name = "sulfur", count = 1} return end end
    end
  end
end

-- Ground for three cargo bays beside Gleba's landing pad (out/gguard_bays.fkp): landfill where it is wet, what grows there ordered out. The pad's 80 slots were full of building goods at hour 100, and 28,000 packs lay round it on the ground, where nobody picks them up.
local s, F = game.surfaces.gleba, game.forces.player local g = 0
for _, c in pairs{{-82, -284}, {-83, -272}, {-79, -272}} do
  for x = c[1] - 2, c[1] + 1 do for y = c[2] - 2, c[2] + 1 do local t = s.get_tile(x, y)
    if t.collides_with("water_tile") and s.count_entities_filtered{name = "tile-ghost", area = {{x, y}, {x + 1, y + 1}}} == 0 then s.create_entity{name = "tile-ghost", inner_name = "landfill", position = {x + .5, y + .5}, force = F, expires = false} g = g + 1 end end end
  for _, e in pairs(s.find_entities_filtered{area = {{c[1] - 2, c[2] - 2}, {c[1] + 2, c[2] + 2}}, type = {"tree", "simple-entity", "plant"}}) do e.order_deconstruction(F) end
end
rcon.print(g .. " landfill ordered")

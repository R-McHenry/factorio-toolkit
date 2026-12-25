-- Ground for two cargo bays south of Aquilo's landing pad (out/aquilo_bays.fkp): ice platform where the sea is, as ghosts.
local s, n = game.surfaces.aquilo, 0
for x = -32, -25 do for y = 14, 17 do local t = s.get_tile(x, y)
  if t.collides_with("water_tile") and s.count_entities_filtered{name = "tile-ghost", area = {{x + .1, y + .1}, {x + .9, y + .9}}} == 0 then s.create_entity{name = "tile-ghost", inner_name = "ice-platform", position = {x + .5, y + .5}, force = "player", expires = false} n = n + 1 end end end
rcon.print(n .. " ice platform ordered")

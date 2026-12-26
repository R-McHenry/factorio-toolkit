-- Ground for six cargo bays south of Aquilo's landing pad (out/aquilo_bays.fkp), as ghosts: ice platform where the sea is; run again when that lies: concrete on the ice, or the game refuses the bays.
local s, n = game.surfaces.aquilo, {}
for x = -32, -25 do for y = 14, 25 do local t = s.get_tile(x, y) local want = t.collides_with("water_tile") and "ice-platform" or t.name:find("^ice") and "concrete"
  if want and s.count_entities_filtered{name = "tile-ghost", area = {{x + .1, y + .1}, {x + .9, y + .9}}} == 0 then s.create_entity{name = "tile-ghost", inner_name = want, position = {x + .5, y + .5}, force = "player", expires = false} n[want] = (n[want] or 0) + 1 end end end
rcon.print(serpent.line(n))

-- the bench only: what nobody on the bus takes is drawn off at the south ends of the iron lanes (72..75, 216) and the steel
-- lane (90, 232), into chests that destroy it (fast loaders: a yellow one holds a lane to 7.5 a second). The core's taps come before the ends, so it is served first. ARGS: none
local s, F = game.surfaces.nauvis, game.forces.player
local n = 0
for _, p in ipairs({{72, 217}, {73, 217}, {74, 217}, {75, 217}, {90, 233}}) do
  for _, e in pairs(s.find_entities_filtered{area = {{p[1] + .1, p[2] + .1}, {p[1] + .9, p[2] + 2.9}}}) do e.destroy() end
  local l = s.create_entity{name = "fast-loader", position = {p[1] + .5, p[2] + 1}, direction = defines.direction.south, type = "input", force = F}
  local c = s.create_entity{name = "infinity-chest", position = {p[1] + .5, p[2] + 2.5}, force = F}
  if l and c then c.remove_unfiltered_items = true n = n + 1 end
end
rcon.print("drains " .. n)

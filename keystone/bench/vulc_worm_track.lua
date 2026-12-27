-- reading: where the tungsten worm's head and tail are
local s = game.planets.vulcanus.surface
local u = s.get_territory_for_chunk({-9, -1}) and s.get_territory_for_chunk({-9, -1}).get_segmented_units()[1]
if not u then rcon.print("t=" .. game.tick .. " WORM DEAD") return end
local b = u.get_body_nodes()
rcon.print(string.format("t=%.1f head %d,%d tail %d,%d hp %d mode %s", game.tick / 3600, b[1].x, b[1].y, b[#b].x, b[#b].y, u.health, tostring(u.activity_mode)))

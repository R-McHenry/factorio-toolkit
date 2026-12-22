-- the bench's free paste lays floor in the collectors' mouths; clear it and stand them. ARGS: surface
local s = game.surfaces[ARGS.words[1]]
for _, g in pairs(s.find_entities_filtered{name = "entity-ghost", ghost_name = "asteroid-collector"}) do
  local t = {}
  for x = -1, 1 do for y = -4, -1 do t[#t + 1] = {name = "empty-space", position = {math.floor(g.position.x) + x, math.floor(g.position.y) + y}} end end
  s.set_tiles(t)
  local _, e = g.revive()
  rcon.print(e and "collector" or "refused")
end

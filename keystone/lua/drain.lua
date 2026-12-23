-- the bench only: a drain at the end of a belt that runs east, to measure what arrives. ARGS: X,Y ... (the belt's last cells)
local s, F = game.surfaces.nauvis, game.forces.player
for _, w in ipairs(ARGS.words) do
  local x, y = w:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
  for _, e in pairs(s.find_entities_filtered{area = {{x + 1, y}, {x + 3, y + 1}}, type = {"tree", "simple-entity"}}) do e.destroy() end
  local l = s.create_entity{name = "loader-1x1", position = {x + 1.5, y + 0.5}, direction = defines.direction.east, force = F, type = "input"}
  local c = s.create_entity{name = "infinity-chest", position = {x + 2.5, y + 0.5}, force = F}
  if c then c.remove_unfiltered_items = true end
  rcon.print(w .. " loader " .. tostring(l and l.valid) .. " chest " .. tostring(c and c.valid))
end

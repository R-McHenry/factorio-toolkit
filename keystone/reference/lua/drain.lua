-- the bench only: a drain at the end of a belt, the way its last tile runs, to measure what arrives. ARGS: X,Y ... (the belts' last cells)
local s, F = game.surfaces.nauvis, game.forces.player
for _, p in pairs(F.platforms) do if p.name == "bench" then s = p.surface end end
for _, w in ipairs(ARGS.words) do
  local x, y = w:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
  local b = s.find_entities_filtered{position = {x + 0.5, y + 0.5}, type = "transport-belt"}[1]
  local v = ({[0] = {0, -1}, [4] = {1, 0}, [8] = {0, 1}, [12] = {-1, 0}})[b.direction]
  for _, e in pairs(s.find_entities_filtered{area = {{x + math.min(0, 2 * v[1]), y + math.min(0, 2 * v[2])}, {x + 1 + math.max(0, 2 * v[1]), y + 1 + math.max(0, 2 * v[2])}}, type = {"tree", "simple-entity", "transport-belt", "splitter", "underground-belt"}}) do if e ~= b then e.destroy() end end      -- what the next layer built there is cut off
  local l = s.create_entity{name = "loader-1x1", position = {x + 0.5 + v[1], y + 0.5 + v[2]}, direction = b.direction, force = F, type = "input"}
  local c = s.create_entity{name = "infinity-chest", position = {x + 0.5 + 2 * v[1], y + 0.5 + 2 * v[2]}, force = F}
  if c then c.remove_unfiltered_items = true end
  rcon.print(w .. " loader " .. tostring(l and l.valid) .. " chest " .. tostring(c and c.valid))
end

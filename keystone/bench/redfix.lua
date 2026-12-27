-- the bench only: every half-rate (yellow) feed west of the block made fast again. ARGS: X,Y
local s, F = game.surfaces.nauvis, game.forces.player
local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local n = 0
for _, e in pairs(s.find_entities_filtered{area = {{x - 10, y}, {x, y + 18}}, name = {"transport-belt", "loader"}}) do
  local t = {name = "fast-" .. e.name, position = e.position, direction = e.direction, force = F}
  if e.type == "loader" then t.type = e.loader_type end
  e.destroy() assert(s.create_entity(t)) n = n + 1
end
rcon.print("swapped " .. n)

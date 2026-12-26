-- the bench only: from the end of a belt, one item is taken without limit and another at one slow hand's rate or not at all: what is not wanted backs up,
-- as it does on the base. ARGS: X,Y (the belt's last cell, running east) ITEM
local s, F = game.surfaces.nauvis, game.forces.player
local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
for _, e in pairs(s.find_entities_filtered{area = {{x + 1, y}, {x + 3, y + 1}}, name = {"loader-1x1", "infinity-chest"}}) do e.destroy() end
for i = 1, 4 do s.create_entity{name = "transport-belt", position = {x + i + 0.5, y + 0.5}, direction = 4, force = F} end
for i = 1, 3 do for _, d in ipairs{-1, 1} do
  local h = s.create_entity{name = "fast-inserter", position = {x + i + 0.5, y + d + 0.5}, direction = d == -1 and 8 or 0, force = F}
  h.use_filters = true h.set_filter(1, {name = ARGS.words[2]})
  s.create_entity{name = "infinity-chest", position = {x + i + 0.5, y + 2 * d + 0.5}, force = F}.remove_unfiltered_items = true
end end
local p = s.create_entity{name = "medium-electric-pole", position = {x + 5.5, y + 1.5}, force = F}
local near = s.find_entities_filtered{type = "electric-pole", position = {x, y}, radius = 16}
for _, q in pairs(near) do if q.electric_network_id ~= p.electric_network_id then
  for k = 1, 2 do local at = s.find_non_colliding_position("medium-electric-pole", {p.position.x + (q.position.x - p.position.x) * k / 3, p.position.y + (q.position.y - p.position.y) * k / 3}, 2, 0.5, true)
    s.create_entity{name = "medium-electric-pole", position = at, force = F} end break end end
rcon.print("only " .. ARGS.words[2] .. ", power network " .. tostring(p.electric_network_id))

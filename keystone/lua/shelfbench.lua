-- the bench only: ground, ore, power and coal for a Shelf at X,Y of N places. ARGS: setup|feed X,Y N ORE
local s, F = game.surfaces.nauvis, game.forces.player
local x, y = ARGS.words[2]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y) local n, ore = tonumber(ARGS.words[3]), ARGS.words[4]
if ARGS.words[1] == "setup" then
  s.request_to_generate_chunks({x + 16, y}, 3) s.force_generate_chunk_requests()
  F.chart(s, {{x - 40, y - 40}, {x + 60, y + 40}})
  local a = {{x - 8, y - 8}, {x + 3 * n + 8, y + 14}}
  for _, e in pairs(s.find_entities_filtered{area = a, type = {"tree", "simple-entity", "resource", "cliff"}}) do e.destroy() end
  local t = {} for i = x - 8, x + 3 * n + 8 do for j = y - 8, y + 14 do t[#t + 1] = {name = "grass-1", position = {i, j}} end end s.set_tiles(t)
  for i = x - 2, x + 3 * n do for j = y - 1, y + 3 do s.create_entity{name = ore, position = {i + 0.5, j + 0.5}, amount = 5000} end end
  F.technologies["electric-mining-drill"].researched = true F.technologies["logistics"].researched = true
  rcon.print("ground ready")
else
  local p = s.find_entities_filtered{name = "medium-electric-pole", area = {{x - 4, y - 4}, {x + 3 * n + 4, y + 10}}}[1]
  s.create_entity{name = "electric-energy-interface", position = {x - 5, y + 2}, force = F}
  local q = s.create_entity{name = "medium-electric-pole", position = {x - 3.5, y + 5.5}, force = F}
  s.create_entity{name = "transport-belt", position = {x - 1.5, y + 6.5}, direction = 4, force = F}
  s.create_entity{name = "inserter", position = {x - 1.5, y + 7.5}, direction = 8, force = F}
  local c = s.create_entity{name = "infinity-chest", position = {x - 1.5, y + 8.5}, force = F}
  c.set_infinity_container_filter(1, {name = "coal", count = 50, mode = "at-least"})
  rcon.print("fed; pole " .. tostring(p ~= nil) .. " network " .. tostring(q.electric_network_id) .. " " .. tostring(p.electric_network_id))
end

-- the bench only: a planet's ground round X0,Y0,X1,Y1 generated, and its nests there told, each with who stands within 25 cells. ARGS PLANET X0,Y0,X1,Y1
local w = ARGS.words local s = game.planets[w[1]].surface or game.planets[w[1]].create_surface()
local a, b, c, d = w[2]:match("(-?%d+),(-?%d+),(-?%d+),(-?%d+)") a, b, c, d = tonumber(a), tonumber(b), tonumber(c), tonumber(d)
s.request_to_generate_chunks({(a + c) / 2, (b + d) / 2}, math.ceil(math.max(c - a, d - b) / 64) + 2) s.force_generate_chunk_requests()
for _, e in pairs(s.find_entities_filtered{type = {"unit-spawner", "turret"}, force = "enemy", area = {{a, b}, {c, d}}}) do local k = {}
  for _, u in pairs(s.find_entities_filtered{type = {"unit", "spider-unit"}, force = "enemy", position = e.position, radius = 25}) do k[u.name] = (k[u.name] or 0) + 1 end
  rcon.print(e.name .. " " .. math.floor(e.position.x) .. "," .. math.floor(e.position.y) .. " hp " .. e.health .. " " .. serpent.line(k)) end

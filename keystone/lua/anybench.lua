-- the bench only: bare ground and power for a module, and hands from endless chests onto its input belts at a stated rate.
-- ARGS: setup X,Y W H RESEARCH...  |  feed X,Y  ITEM@DX,DY,HANDS ...   (a west-side input at DX,DY of the module; 0.83 a second for each hand, fast ones 2.3 with a trailing f)
local s, F = game.surfaces.nauvis, game.forces.player
-- a platform called "bench" is used in nauvis's place where one stands (setup with on=space makes it): for what only works in thin air
if ARGS.kv.on == "space" then local p = F.create_space_platform{name = "bench", planet = "nauvis", starter_pack = "space-platform-starter-pack"} p.apply_starter_pack() end
for _, p in pairs(F.platforms) do if p.name == "bench" then s = p.surface end end
local ground = s.platform and "space-platform-foundation" or "grass-1"
local x, y = ARGS.words[2]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
if ARGS.words[1] == "setup" then
  local w, h = tonumber(ARGS.words[3]), tonumber(ARGS.words[4])
  if not s.platform then s.request_to_generate_chunks({x + w / 2, y + h / 2}, 3) s.force_generate_chunk_requests() end
  for _, e in pairs(s.find_entities_filtered{area = {{x - 14, y - 6}, {x + w + 6, y + h + 6}}, type = {"tree", "simple-entity", "resource", "cliff"}}) do e.destroy() end
  local t = {} for i = x - 14, x + w + 6 do for j = y - 6, y + h + 6 do t[#t + 1] = {name = ground, position = {i, j}} end end s.set_tiles(t)
  if ARGS.words[5] == "ALL" then F.research_all_technologies() else for i = 5, #ARGS.words do F.technologies[ARGS.words[i]].researched = true end end
  rcon.print("ground ready on " .. s.name)
else
  s.create_entity{name = "electric-energy-interface", position = {x - 13, y + 1}, force = F}
  for i = 3, #ARGS.words do local fluid, fx, fy = ARGS.words[i]:match("^~([%w-]+)@(-?%d+),(-?%d+)")      -- ~FLUID@DX,DY: an endless pipe at that cell
    if fluid then local e = s.create_entity{name = "infinity-pipe", position = {x + fx + 0.5, y + fy + 0.5}, force = F} e.set_infinity_pipe_filter{name = fluid, percentage = 1, mode = "at-least"} end end
  for i = 3, #ARGS.words do if ARGS.words[i]:sub(1, 1) ~= "~" then
    local item, dx, dy, n, f = ARGS.words[i]:match("([%w+-]+)@(-?%d+),(-?%d+),(%d+)(f?)") dx, dy, n = tonumber(dx), tonumber(dy), tonumber(n)
    if s.count_entities_filtered{force = F, area = {{x + dx - 10, y + dy - 2}, {x + dx, y + dy + 3}}} > 0 then rcon.print("NOT A TEST: the feed of " .. item .. " lies on something") return end
    for k = 1, 10 do s.create_entity{name = "transport-belt", position = {x + dx - k + 0.5, y + dy + 0.5}, direction = 4, force = F} end
    local a, b = item:match("^(.+)%+(.+)$")      -- A+B: A on the left lane, B on the right, each from its own side (n counts both)
    for k = 1, n do local up = k % 2 == 1 local px = x + dx - 1 - math.floor((k + 1) / 2) + 0.5
      s.create_entity{name = f == "f" and "fast-inserter" or "inserter", position = {px, y + dy + (up and -0.5 or 1.5)}, direction = up and 0 or 8, force = F}
      s.create_entity{name = "infinity-chest", position = {px, y + dy + (up and -1.5 or 2.5)}, force = F}.set_infinity_container_filter(1, {name = a and (up and b or a) or item, count = 100, mode = "at-least"}) end
    local last for k = 0, 2 do last = s.create_entity{name = "medium-electric-pole", position = {x + dx - 0.5 - k * 5, y + dy - 1.5 + (k > 0 and 0 or 0)}, force = F} end
  end end
  for j = 0, tonumber(ARGS.kv.h or 24), 6 do s.create_entity{name = 'medium-electric-pole', position = {x - 11.5, y + j + 0.5}, force = F} end
  for round = 1, 5 do
  -- the module's own poles joined to the bench's: poles on the straight line between the nearest two
  local mine, theirs, best = s.find_entities_filtered{type = "electric-pole", area = {{x - 15, y - 6}, {x + 140, y + 130}}}, {}, nil
  for _, p in pairs(mine) do for _, q in pairs(mine) do if p.electric_network_id ~= q.electric_network_id then
    local d = (p.position.x - q.position.x) ^ 2 + (p.position.y - q.position.y) ^ 2 if not best or d < best[1] then best = {d, p.position, q.position, p, q} end end end end
  if best and best[1] <= 81 then best[4].get_wire_connector(defines.wire_connector_id.pole_copper, true).connect_to(best[5].get_wire_connector(defines.wire_connector_id.pole_copper, true)) best = nil end
  if best then local d = math.sqrt(best[1]) local k = math.ceil(d / 6) for i = 1, k - 1 do
    local c = {best[2].x + (best[3].x - best[2].x) * i / k, best[2].y + (best[3].y - best[2].y) * i / k}
    local free = s.find_non_colliding_position("medium-electric-pole", c, 2, 0.5, true) if free then s.create_entity{name = "medium-electric-pole", position = free, force = F} end end end
  end
  local a, n = {}, 0 for _, p in pairs(s.find_entities_filtered{type = "electric-pole", area = {{x - 15, y - 6}, {x + 140, y + 130}}}) do a[p.electric_network_id] = (a[p.electric_network_id] or 0) + 1 end
  for _ in pairs(a) do n = n + 1 end
  rcon.print(n == 1 and "fed, one power network" or "NOT A TEST: " .. n .. " power networks " .. serpent.line(a))
end

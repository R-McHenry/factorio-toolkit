-- the bench only: bare ground, power, a roboport with robots, stated stock and two belts of plates for a mall pasted at X,Y. ARGS: setup|feed X,Y
local s, F = game.surfaces.nauvis, game.forces.player
local x, y = ARGS.words[2]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
if ARGS.words[1] == "setup" then
  s.request_to_generate_chunks({x + 20, y}, 3) s.force_generate_chunk_requests()
  for _, e in pairs(s.find_entities_filtered{area = {{x - 8, y - 14}, {x + 56, y + 20}}, type = {"tree", "simple-entity", "resource", "cliff"}}) do e.destroy() end
  local t = {} for i = x - 8, x + 56 do for j = y - 14, y + 20 do t[#t + 1] = {name = "grass-1", position = {i, j}} end end s.set_tiles(t)
  for _, n in ipairs{"automation-science-pack", "electronics", "steam-power", "automation", "electric-mining-drill", "logistics"} do F.technologies[n].researched = true end
  rcon.print("ground ready")
else
  s.create_entity{name = "electric-energy-interface", position = {x - 4, y + 2}, force = F}
  local p = s.create_entity{name = "medium-electric-pole", position = {x - 1.5, y + 3.5}, force = F}
  local r = s.create_entity{name = "roboport", position = {x + 22, y - 10}, force = F} s.create_entity{name = "medium-electric-pole", position = {x + 19.5, y - 8.5}, force = F}
  r.insert{name = "logistic-robot", count = 10}
  local c = s.create_entity{name = "storage-chest", position = {x + 25.5, y - 9.5}, force = F} c.insert{name = "stone", count = 400} c.insert{name = "wood", count = 100}
  for _, w in ipairs{{2, "iron-plate"}, {4, "copper-plate"}} do
    local j = y + w[1] + 0.5
    for i = 44, 47 do s.create_entity{name = "transport-belt", position = {x + i + 0.5, j}, direction = 12, force = F} end
    -- hands of 0.83 a second: four of iron, two of copper, F2's measured 187 and 94 a minute and a little over
    for k = 1, (w[1] == 2 and 4 or 2) do local up = w[1] == 2 local h = up and j - 1 or j + 1
      s.create_entity{name = "inserter", position = {x + 43 + k + 0.5, h}, direction = up and 0 or 8, force = F}
      local q = s.create_entity{name = "infinity-chest", position = {x + 43 + k + 0.5, up and j - 2 or j + 2}, force = F} q.set_infinity_container_filter(1, {name = w[2], count = 100, mode = "at-least"}) end
  end
  s.create_entity{name = "medium-electric-pole", position = {x + 44.5, y + 3.5}, force = F}
  rcon.print("fed, networks " .. tostring(p.electric_network_id) .. " " .. tostring(r.electric_network_id))
end

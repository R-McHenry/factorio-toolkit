-- TEST ONLY: the parts given: what is in the way is taken away (the belts under the taps, trees, rocks), and every ghost is
-- built by script. Word: clear | build
local s = game.surfaces.nauvis
if ARGS.words[1] == "clear" then
  for _, p in pairs{{17, 51}, {22, 4}, {23, 4}, {10, -45}, {10, -44}} do
    for _, e in pairs(s.find_entities_filtered{position = {p[1] + 0.5, p[2] + 0.5}, type = "transport-belt"}) do e.destroy() end
  end
  s.request_to_generate_chunks({300, 140}, 7) s.force_generate_chunk_requests()
  local n = 0
  for _, e in pairs(s.find_entities_filtered{area = {{56, 16}, {460, 200}}, type = {"tree", "simple-entity"}}) do e.destroy() n = n + 1 end
  for _, t in pairs{"gun-turret", "oil-gathering", "oil-processing"} do
    local tech = game.forces.player.technologies[t] if tech then tech.researched = true end end
  rcon.print("cleared " .. n)
else
  local n, left = 0, 0
  for _, g in pairs(s.find_entities_filtered{name = "entity-ghost"}) do
    local _, e = g.revive{raise_revive = true}
    if e then n = n + 1 else left = left + 1 end
  end
  rcon.print("built " .. n .. " left " .. left)
end
if ARGS.words[1] ~= "clear" then
  -- TEST ONLY: the cut file keeps only 86 of the core's wires, so the poles are wired by script, and bridged where apart
  local poles = s.find_entities_filtered{type = "electric-pole", force = "player", area = {{-80, -80}, {480, 210}}}
  local up = {}
  local function root(i) while up[i] ~= i do up[i] = up[up[i]] i = up[i] end return i end
  local function reach(p) return p.prototype.get_max_wire_distance() end
  local function link()
    local pairs_ = {}
    for i = 1, #poles do up[i] = up[i] or i end
    for i = 1, #poles do for j = i + 1, #poles do
      local a, b = poles[i], poles[j]
      local d = (a.position.x - b.position.x) ^ 2 + (a.position.y - b.position.y) ^ 2
      if d <= math.min(reach(a), reach(b)) ^ 2 then pairs_[#pairs_ + 1] = {d, i, j} end
    end end
    table.sort(pairs_, function(p, q) return p[1] < q[1] end)
    for _, p in ipairs(pairs_) do
      local i, j = root(p[2]), root(p[3])
      if i ~= j then up[i] = j poles[p[2]].get_wire_connector(defines.wire_connector_id.pole_copper, true).connect_to(poles[p[3]].get_wire_connector(defines.wire_connector_id.pole_copper, true)) end
    end
  end
  link()
  local added = 0
  for round = 1, 200 do
    -- the largest group, and the nearest pole outside it: a pole between them
    local count = {} for i = 1, #poles do local r = root(i) count[r] = (count[r] or 0) + 1 end
    local big, n = nil, 0 for r, c in pairs(count) do if c > n then big, n = r, c end end
    local best
    for i = 1, #poles do if root(i) ~= big then for j = 1, #poles do if root(j) == big then
      local a, b = poles[i].position, poles[j].position
      local d = math.sqrt((a.x - b.x) ^ 2 + (a.y - b.y) ^ 2)
      if not best or d < best[1] then best = {d, a, b} end
    end end end end
    if not best then break end
    local d, a, b = best[1], best[2], best[3]
    local step = math.min(1, 7 / d)
    local pos = s.find_non_colliding_position("medium-electric-pole", {b.x + (a.x - b.x) * step, b.y + (a.y - b.y) * step}, 6, 1)
    if not pos then break end
    local e = s.create_entity{name = "medium-electric-pole", position = pos, force = "player"}
    poles[#poles + 1] = e up[#poles] = #poles added = added + 1
    link()
  end
  local nets = {} for _, p in pairs(poles) do nets[p.electric_network_id or -1] = true end
  local k = 0 for _ in pairs(nets) do k = k + 1 end
  helpers.write_file("wire.txt", "poles " .. #poles .. " added " .. added .. " networks " .. k .. "\n", true)
end
if ARGS.words[1] ~= "clear" then
  -- TEST ONLY: the boiler bench's requester filled by hand, for no robot of home's reaches it here
  for _, c in pairs(s.find_entities_filtered{name = "requester-chest", area = {{330, 90}, {420, 140}}}) do c.insert{name = "stone-furnace", count = 43} end
end

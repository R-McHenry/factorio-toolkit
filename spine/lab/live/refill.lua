-- bench only: ore back under the drills of Nauvis that have none left, as much as a young field has. A bench grows older than the run ever will.   refill.lua AMOUNT
local s, N, n = game.surfaces.nauvis, tonumber(ARGS.words[1] or 20000), {}
local kind = {}
for _, r in pairs(s.find_entities_filtered{type = "resource"}) do kind[#kind + 1] = {r.position.x, r.position.y, r.name} end
for _, d in pairs(s.find_entities_filtered{type = "mining-drill"}) do
  if d.status == defines.entity_status.no_minable_resources then
    local what, best = nil, 1e9          -- what the belt's other drills dig: the nearest ore still there
    for _, k in pairs(kind) do local q = (k[1] - d.position.x) ^ 2 + (k[2] - d.position.y) ^ 2 if q < best and k[3] ~= "crude-oil" and k[3] ~= "uranium-ore" then best, what = q, k[3] end end
    if what then
      for x = -2, 2 do for y = -2, 2 do
        local p = {d.position.x + x, d.position.y + y}
        if s.count_entities_filtered{type = "resource", position = p, radius = 0.4} == 0 then s.create_entity{name = what, amount = N, position = p} end
      end end
      n[what] = (n[what] or 0) + 1
    end
  end
end
rcon.print(serpent.line(n))

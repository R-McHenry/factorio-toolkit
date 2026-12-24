-- the bench only: N construction robots for free, spread over the roboports that stand
local n, F = tonumber(ARGS.words[1]), game.forces.player local p = game.surfaces.nauvis.find_entities_filtered{name = "roboport", force = F} local left, i = n, 0
while left > 0 and i < 1000 do i = i + 1 local e = p[(i - 1) % #p + 1] left = left - e.insert{name = "construction-robot", count = math.min(5, left)} end
local t, k = 0, {} for _, e in pairs(p) do local w = e.logistic_network if w and not k[w.network_id] then k[w.network_id] = true t = t + w.all_construction_robots end end rcon.print(n - left .. " robots in, " .. t .. " in all")

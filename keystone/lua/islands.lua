-- reading: electric networks of nauvis without a generator that have users: their poles, and the nearest pole of the main one
local s = game.surfaces.nauvis local P, n = {}, {} for _, p in pairs(s.find_entities_filtered{type = "electric-pole", force = "player"}) do local k = p.electric_network_id P[k] = P[k] or {} table.insert(P[k], p) end
local main, best = nil, 0 for k, l in pairs(P) do if #l > best then main, best = k, #l end end
for k, l in pairs(P) do if k ~= main then local d, a, b = 1e9 for _, p in pairs(l) do for _, q in pairs(s.find_entities_filtered{type = "electric-pole", position = p.position, radius = 34}) do if q.electric_network_id == main then local e = ((p.position.x - q.position.x) ^ 2 + (p.position.y - q.position.y) ^ 2) ^ .5 if e < d then d, a, b = e, p, q end end end end
  rcon.print(string.format("island of %d poles, first at %d,%d", #l, l[1].position.x, l[1].position.y) .. (a and string.format("; nearest: %s %d,%d to %s %d,%d, %.1f apart", a.name, math.floor(a.position.x), math.floor(a.position.y), b.name, math.floor(b.position.x), math.floor(b.position.y), d) or "; none near")) end end
rcon.print("main: " .. best .. " poles")

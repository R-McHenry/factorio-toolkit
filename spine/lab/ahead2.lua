-- the bench only: the reactors' first cells, and trees and leftovers out of the way of what was pasted
local s = game.surfaces.nauvis
local n = 0
for _, c in pairs(s.find_entities_filtered{name = "requester-chest"}) do local p = c.get_requester_point()
  for _, q in pairs(p and p.filters or {}) do if q.name == "uranium-fuel-cell" then c.insert{name = "uranium-fuel-cell", count = 100} n = n + 1 end end end
for _, p in pairs(s.find_entities_filtered{name = "roboport"}) do if n > 0 and p.position.x > 60 and p.position.x < 220 then p.insert{name = "logistic-robot", count = 3} end end
rcon.print(n .. " chests got fuel cells")

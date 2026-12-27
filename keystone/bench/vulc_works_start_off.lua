-- the start plan's makers (its chemical plants, assemblers, two foundries, chests, pipes and hands, x -14..21, y 16..36)
-- ordered out, as a deconstruction planner that leaves poles alone does: the starter sun hangs on those
local s, F = game.planets.vulcanus.surface, game.forces.player
local n = 0
for _, e in pairs(s.find_entities_filtered{force = F, area = {{-14, 16}, {21, 36.5}}}) do
  if e.type ~= "electric-pole" and e.type ~= "construction-robot" and e.type ~= "logistic-robot" and e.type ~= "roboport" and e.order_deconstruction(F) then n = n + 1 end end
rcon.print("starter pieces ordered out: " .. n)

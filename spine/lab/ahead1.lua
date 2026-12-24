-- the bench only: no enemies, the research of the silo done, whatever lies there as a ghost stands
local s, f = game.surfaces.nauvis, game.forces.player
for _, e in pairs(s.find_entities_filtered{force = "enemy"}) do e.destroy() end
s.map_gen_settings = (function(m) m.autoplace_controls["enemy-base"] = {frequency = 0, size = 0, richness = 0} return m end)(s.map_gen_settings)
game.map_settings.enemy_expansion.enabled = false
local function learn(t) for n in pairs(t.prerequisites) do learn(f.technologies[n]) end t.researched = true end
for _, n in pairs{"rocket-silo", "nuclear-power", "laser-turret", "effect-transmission", "logistic-robotics", "utility-science-pack", "production-science-pack", "low-density-structure"} do learn(f.technologies[n]) end
for _, e in pairs(s.find_entities_filtered{to_be_deconstructed = true}) do e.destroy() end
local n, left = 0, 0
for _ = 1, 3 do for _, g in pairs(s.find_entities_filtered{type = {"entity-ghost", "tile-ghost"}}) do if g.valid then
  for _, t in pairs(s.find_entities_filtered{area = g.bounding_box, type = {"tree", "simple-entity"}}) do t.destroy() end
  if g.revive() then n = n + 1 end end end end
left = #s.find_entities_filtered{type = "entity-ghost"}
rcon.print(n .. " ghosts built, " .. left .. " left")

-- the bench only: the kickoff game's real ground under the core: chunks generated, nothing hostile, no pollution, the recipes
-- (no bonus research). Nothing of the ground is touched: the paste itself takes the trees that stand in its way
local s, F = game.surfaces.nauvis, game.forces.player
for cx = math.floor(-96 / 32), math.floor(447 / 32) do
  for cy = math.floor(-352 / 32), math.floor(479 / 32) do s.request_to_generate_chunks({cx * 32 + 16, cy * 32 + 16}, 0) end
end
s.force_generate_chunk_requests()
game.map_settings.pollution.enabled = false
game.map_settings.enemy_expansion.enabled = false
s.peaceful_mode = true
for _, e in pairs(s.find_entities_filtered{force = "enemy"}) do if e.valid then e.destroy() end end
for _, n in ipairs({"automation-science-pack", "logistic-science-pack", "chemical-science-pack", "steel-processing", "advanced-circuit", "electronics", "engine",
  "automation-2", "logistics", "logistics-2", "fluid-handling", "oil-gathering", "oil-processing", "plastics", "advanced-oil-processing", "circuit-network",
  "sulfur-processing", "battery", "lubricant", "fast-inserter", "electric-mining-drill", "robotics", "construction-robotics", "logistic-robotics", "explosives"}) do
  if F.technologies[n] then F.technologies[n].researched = true end end
for _, r in pairs(F.recipes) do r.enabled = true end
rcon.print("ground ready; hand bonus " .. F.inserter_stack_size_bonus .. " belt stack " .. F.belt_stack_size_bonus)

-- the bench only: the recipes, with no bonus research
for _, t in pairs({"steel-processing", "fluid-handling", "oil-gathering", "oil-processing", "plastics", "advanced-oil-processing", "circuit-network", "sulfur-processing", "lubricant"}) do
  game.forces.player.technologies[t].researched = true end
rcon.print("researched; hand bonus " .. game.forces.player.inserter_stack_size_bonus)

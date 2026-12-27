-- the bench only: the studies the launch blocks need (no bonus research)
local F = game.forces.player
for _, t in pairs({"oil-gathering", "oil-processing", "advanced-oil-processing", "sulfur-processing", "fluid-handling", "lubricant", "advanced-circuit",
  "processing-unit", "low-density-structure", "rocket-fuel", "rocket-silo", "logistic-robotics", "construction-robotics", "robotics", "concrete",
  "space-platform", "flammables", "steel-processing", "chemical-science-pack"}) do
  if F.technologies[t] then F.technologies[t].researched = true end end
rcon.print("studied")

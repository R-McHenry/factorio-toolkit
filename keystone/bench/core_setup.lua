-- the bench only: bare ground for the core, nothing hostile, the recipes (no bonus research), and no pollution.
local s, F = game.surfaces.nauvis, game.forces.player
s.request_to_generate_chunks({280, 140}, 9) s.force_generate_chunk_requests()
game.map_settings.pollution.enabled = false
for _, e in pairs(game.forces.enemy and s.find_entities_filtered{force = "enemy"} or {}) do e.destroy() end
s.peaceful_mode = true
local box = {{96, -30}, {466, 325}}
for _, e in pairs(s.find_entities_filtered{area = box}) do if e.type ~= "character" then e.destroy() end end
s.destroy_decoratives{area = box}
local t = {} for i = 96, 465 do for j = -30, 324 do t[#t + 1] = {name = "grass-1", position = {i, j}} end end s.set_tiles(t)
for _, n in ipairs({"automation-science-pack", "logistic-science-pack", "chemical-science-pack", "steel-processing", "advanced-circuit", "electronics", "engine",
  "automation-2", "logistics", "logistics-2", "fluid-handling", "oil-gathering", "oil-processing", "plastics", "advanced-oil-processing", "circuit-network",
  "sulfur-processing", "lubricant", "fast-inserter", "electric-mining-drill", "robotics", "construction-robotics", "logistic-robotics", "explosives"}) do
  if F.technologies[n] then F.technologies[n].researched = true end end
for _, r in pairs(F.recipes) do r.enabled = true end
rcon.print("ground ready; hand bonus " .. F.inserter_stack_size_bonus .. " belt stack " .. F.belt_stack_size_bonus)

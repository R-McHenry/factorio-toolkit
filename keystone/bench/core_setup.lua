-- the bench only: bare ground for the core, nothing hostile, no pollution, the recipes (no bonus research), and a study
local s, F = game.surfaces.nauvis, game.forces.player
s.request_to_generate_chunks({240, 260}, 11) s.force_generate_chunk_requests()
game.map_settings.pollution.enabled = false
s.peaceful_mode = true
for _, e in pairs(s.find_entities_filtered{force = "enemy"}) do if e.valid then e.destroy() end end
local box = {{-24, -24}, {490, 560}}
for _, e in pairs(s.find_entities_filtered{area = box}) do if e.valid and e.type ~= "character" then e.destroy() end end
s.destroy_decoratives{area = box}
local t = {} for i = -24, 489 do for j = -24, 559 do t[#t + 1] = {name = "grass-1", position = {i, j}} end end s.set_tiles(t)
for _, n in ipairs({"automation-science-pack", "logistic-science-pack", "chemical-science-pack", "steel-processing", "advanced-circuit", "electronics", "engine",
  "automation-2", "logistics", "logistics-2", "fluid-handling", "oil-gathering", "oil-processing", "plastics", "advanced-oil-processing", "circuit-network",
  "sulfur-processing", "battery", "lubricant", "fast-inserter", "electric-mining-drill", "robotics", "construction-robotics", "logistic-robotics", "explosives"}) do
  if F.technologies[n] then F.technologies[n].researched = true end end
for _, r in pairs(F.recipes) do r.enabled = true end
rcon.print("ground ready; hand bonus " .. F.inserter_stack_size_bonus .. " belt stack " .. F.belt_stack_size_bonus)

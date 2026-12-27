-- the bench only: the kickoff game's real ground, generated wide; nothing hostile, no pollution. Nothing of the ground is
-- touched: the paste itself takes the trees that stand in its way. ARGS: none. Then the recipes and research the core was run with, the study rocket-silo; the kit's own
-- things (its solar field among them) are taken away, so that nothing here is free.
local s = game.surfaces.nauvis
for cx = math.floor(-384 / 32), math.floor(640 / 32) do
  for cy = math.floor(-736 / 32), math.floor(512 / 32) do s.request_to_generate_chunks({cx * 32 + 16, cy * 32 + 16}, 0) end
end
s.force_generate_chunk_requests()
game.map_settings.pollution.enabled = false
game.map_settings.enemy_expansion.enabled = false
s.peaceful_mode = true
local n = 0
for _, e in pairs(s.find_entities_filtered{force = "enemy"}) do if e.valid then e.destroy() n = n + 1 end end
s.clear_pollution()
local F = game.forces.player
local kit = 0
for _, e in pairs(s.find_entities_filtered{force = "player"}) do if e.valid and e.destroy() then kit = kit + 1 end end
for _, t in ipairs({"automation-science-pack", "logistic-science-pack", "chemical-science-pack", "steel-processing", "advanced-circuit", "electronics", "engine",
  "automation-2", "logistics", "logistics-2", "fluid-handling", "oil-gathering", "oil-processing", "plastics", "advanced-oil-processing", "circuit-network",
  "sulfur-processing", "battery", "lubricant", "fast-inserter", "electric-mining-drill", "robotics", "construction-robotics", "logistic-robotics", "explosives"}) do
  if F.technologies[t] then F.technologies[t].researched = true end end
for _, r in pairs(F.recipes) do r.enabled = true end
local function pre(t) for _, p in pairs(t.prerequisites) do if not p.researched then pre(p) p.researched = true end end end
local t = F.technologies["rocket-silo"] pre(t)
F.cancel_current_research() assert(F.add_research(t), "not queued")
rcon.print(string.format("ground ready, enemies removed %d, kit things removed %d, study %s, lab speed %g, productivity %g, hand %d",
  n, kit, t.name, F.laboratory_speed_modifier, F.laboratory_productivity_bonus, F.inserter_stack_size_bonus))

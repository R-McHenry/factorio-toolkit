-- the bench only, on Fulgora: everything researched EXCEPT recipes' bonuses that matter here (none taken); flat ground over
-- x 850..1149, y -150..149 (ruins, rocks and cliffs taken away). Lightning stays as the planet has it. ARGS: none
local s = game.planets.fulgora.surface or game.planets.fulgora.create_surface()
s.request_to_generate_chunks({1000, 0}, 8) s.force_generate_chunk_requests()
for _, e in pairs(s.find_entities_filtered{area = {{850, -150}, {1150, 150}}}) do e.destroy() end
local t = {} for x = 850, 1149 do for y = -150, 149 do t[#t + 1] = {name = "fulgoran-rock", position = {x, y}} end end
s.set_tiles(t, true, false)
local F = game.forces.player
for _, v in pairs(F.technologies) do v.researched = false end
F.reset_technology_effects()
for _, n in pairs({"logistics", "logistics-2", "fast-inserter", "bulk-inserter", "advanced-circuit", "recycling", "planet-discovery-fulgora"}) do if F.technologies[n] then F.technologies[n].researched = true end end
for n, r in pairs(F.recipes) do r.enabled = true end
rcon.print("ground ready, tick " .. game.tick)

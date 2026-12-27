-- the bench only, on Vulcanus: recipes switched on (no research, so no bonuses), demolishers taken away, flat ground.
-- ARGS: none
local s = game.planets.vulcanus.surface or game.planets.vulcanus.create_surface()
s.request_to_generate_chunks({0, -50}, 6) s.force_generate_chunk_requests()
for _, r in pairs({"acid-neutralisation", "steam-condensation", "molten-iron-from-lava", "molten-copper-from-lava", "carbon", "tungsten-carbide", "tungsten-plate", "metallurgic-science-pack"}) do game.forces.player.recipes[r].enabled = true end
for _, e in pairs(s.find_entities_filtered{type = {"segmented-unit", "segment"}}) do if e.valid then e.destroy() end end
for _, e in pairs(s.find_entities_filtered{area = {{-60, -190}, {180, 10}}}) do if e.valid then e.destroy() end end
local t = {} for x = -60, 180 do for y = -190, 10 do t[#t + 1] = {name = "volcanic-ash-flats", position = {x, y}} end end
-- the lava south of the two void blocks
for _, v in pairs({{-2, -92}, {38, -92}}) do for x = v[1], v[1] + 24 do for y = v[2], v[2] + 4 do t[#t + 1] = {name = "lava", position = {x, y}} end end end
s.set_tiles(t, true, false)
rcon.print("ground ready, tick " .. game.tick)

-- the bench only, on Vulcanus: recipes switched on (no research, so no bonuses), demolishers taken away, flat ground.
-- ARGS: X0,Y0,X1,Y1
local s = game.planets.vulcanus.surface or game.planets.vulcanus.create_surface()
local x0, y0, x1, y1 = ARGS.words[1]:match("(-?%d+),(-?%d+),(-?%d+),(-?%d+)") x0, y0, x1, y1 = tonumber(x0), tonumber(y0), tonumber(x1), tonumber(y1)
s.request_to_generate_chunks({(x0 + x1) / 2, (y0 + y1) / 2}, math.ceil(math.max(x1 - x0, y1 - y0) / 64) + 2) s.force_generate_chunk_requests()
for n, r in pairs(game.forces.player.recipes) do r.enabled = true end
for _, e in pairs(s.find_entities_filtered{type = {"segmented-unit", "segment"}}) do if e.valid then e.destroy() end end
for _, e in pairs(s.find_entities_filtered{area = {{x0, y0}, {x1, y1}}}) do if e.valid then e.destroy() end end
local t = {} for x = x0, x1 do for y = y0, y1 do t[#t + 1] = {name = "volcanic-ash-flats", position = {x, y}} end end
s.set_tiles(t, true, false)
rcon.print("ground ready, tick " .. game.tick)

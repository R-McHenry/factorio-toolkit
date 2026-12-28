-- the bench only, on Gleba: flat ground over x 1060..1379, y -60..259, nature and nests taken away there; recipes switched on
-- inserter capacity bonus, bullet damage and shooting speed 1..4 given. Pentapods are as they are (not peaceful). ARGS: none
local s = game.planets.gleba.surface or game.planets.gleba.create_surface()
s.request_to_generate_chunks({1216, 96}, 7) s.force_generate_chunk_requests()
for _, e in pairs(s.find_entities_filtered{area = {{1040, -80}, {1400, 280}}}) do e.destroy() end
s.destroy_decoratives{area = {{1040, -80}, {1400, 280}}}
local t = {} for x = 1060, 1379 do for y = -60, 259 do t[#t + 1] = {name = "lowland-pale-green", position = {x, y}} end end
s.set_tiles(t, true, false)
local F = game.forces.player
for _, r in pairs(F.recipes) do r.enabled = true end
for i = 1, 4 do for _, n in pairs{"inserter-capacity-bonus-", "physical-projectile-damage-", "weapon-shooting-speed-"} do F.technologies[n .. i].researched = true end end
s.peaceful_mode = false
rcon.print("ground ready, tick " .. game.tick)

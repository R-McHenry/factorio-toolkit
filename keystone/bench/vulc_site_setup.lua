-- the bench only. ARGS: stage (gen|ready). gen: make Vulcanus. ready: the eight recipes switched on (no research, so no
-- bonuses); the ONE demolisher of the tungsten line's ground (territory 3) removed, all others left alive.
local s = game.planets.vulcanus.surface or game.planets.vulcanus.create_surface()
if ARGS.words[1] == "gen" then
  s.request_to_generate_chunks({-160, 0}, 13) s.force_generate_chunk_requests() rcon.print("generated") return
end
for _, r in pairs({"acid-neutralisation", "steam-condensation", "molten-iron-from-lava", "molten-copper-from-lava", "carbon", "tungsten-carbide", "tungsten-plate", "metallurgic-science-pack"}) do game.forces.player.recipes[r].enabled = true end
local t = s.get_territory_for_chunk({-9, -1}) local n = 0
for _, u in pairs(t.get_segmented_units()) do u.destroy() n = n + 1 end
local alive = 0 for _, tt in pairs(s.get_territories()) do alive = alive + #tt.get_segmented_units() end
rcon.print("demolishers removed " .. n .. ", still alive " .. alive)

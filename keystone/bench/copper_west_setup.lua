-- the bench only (western copper over phase one), after whole_setup.lua: ground generated to the west, electric furnaces
-- researched. ARGS: none
local s, F = game.surfaces.nauvis, game.forces.player
for cx = math.floor(-512 / 32), math.floor(-352 / 32) do
  for cy = math.floor(-736 / 32), math.floor(544 / 32) do s.request_to_generate_chunks({cx * 32 + 16, cy * 32 + 16}, 0) end
end
s.force_generate_chunk_requests()
local n = 0
for _, e in pairs(s.find_entities_filtered{force = "enemy"}) do if e.valid then e.destroy() n = n + 1 end end
local function pre(t) for _, p in pairs(t.prerequisites) do if not p.researched then pre(p) p.researched = true end end end
local t = F.technologies["advanced-material-processing-2"] pre(t) t.researched = true
F.cancel_current_research()
rcon.print("enemies removed " .. n .. ", electric furnaces researched, drill productivity " .. F.mining_drill_productivity_bonus)

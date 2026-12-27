-- the bench only (nuclear on the real ground), after whole_setup.lua: what nuclear needs researched; whole_stat.lua's table
local F = game.forces.player
local function pre(t) for _, p in pairs(t.prerequisites) do if not p.researched then pre(p) p.researched = true end end end
for _, n in ipairs({"uranium-mining", "uranium-processing", "uranium-fuel-reprocessing", "nuclear-power", "nuclear-fuel-reprocessing"}) do
  local t = F.technologies[n] if t then pre(t) t.researched = true end end
F.technologies["kovarex-enrichment-process"].researched = false
local t = F.technologies["rocket-silo"]
F.cancel_current_research() F.add_research(t)
storage.core = {count = {}}
rcon.print(string.format("nuclear researched, drill productivity %g, study %s", F.mining_drill_productivity_bonus, F.current_research and F.current_research.name or "?"))

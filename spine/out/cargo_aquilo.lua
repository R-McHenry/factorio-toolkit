local PLANET = "aquilo"
local TRIPS = {
  {["assembling-machine-2"] = 2, ["burner-inserter"] = 2, ["carbon-fiber"] = 60, ["cargo-landing-pad"] = 1, ["chemical-plant"] = 5, ["concrete"] = 275, ["construction-robot"] = 100, ["electric-furnace"] = 2, ["electromagnetic-plant"] = 1, ["fast-inserter"] = 8, ["heat-exchanger"] = 2, ["heat-pipe"] = 480, ["heating-tower"] = 2, ["holmium-plate"] = 100, ["inserter"] = 24, ["logistic-robot"] = 100, ["long-handed-inserter"] = 1, ["medium-electric-pole"] = 29, ["offshore-pump"] = 1, ["passive-provider-chest"] = 10, ["pipe"] = 129, ["pipe-to-ground"] = 80, ["processing-unit"] = 60, ["pumpjack"] = 1, ["recycler"] = 1, ["refined-concrete"] = 80, ["repair-pack"] = 50, ["requester-chest"] = 11, ["roboport"] = 1, ["rocket-fuel"] = 200, ["solar-panel"] = 15, ["steam-turbine"] = 4, ["storage-chest"] = 4, ["superconductor"] = 160, ["transport-belt"] = 48, ["tungsten-carbide"] = 20, ["tungsten-plate"] = 60, ["underground-belt"] = 8},
  {["concrete"] = 342, ["heat-pipe"] = 217, ["medium-electric-pole"] = 23, ["pipe"] = 202, ["pipe-to-ground"] = 2, ["pumpjack"] = 2},
  {["concrete"] = 1000, ["electric-engine-unit"] = 200, ["low-density-structure"] = 100, ["pipe"] = 100, ["processing-unit"] = 300, ["rocket-fuel"] = 100, ["steel-plate"] = 1000}}
-- One trip's list, as the hub's and the landing pad's own request screens set it (out/cargo_PLANET.lua has TRIPS above this).
--   hub=PLATFORM trip=N      the platform asks its silo below for the trip, import from Nauvis
--   hub=PLATFORM trip=0      and for nothing
--   pad=X,Y trip=N           the planet's landing pad asks what flies over for it
-- Each writes a section of its own, named cargo, and leaves the others as they are.
local kv, n = ARGS.kv, tonumber(ARGS.kv.trip)
local list = n > 0 and TRIPS[n] or {}
local e
if kv.hub then
  for _, p in pairs(game.forces.player.platforms) do if p.name == kv.hub then e = p.hub end end
else
  local x, y = kv.pad:match("^(-?%d+),(-?%d+)$")
  e = game.surfaces[PLANET].find_entities_filtered{name = "cargo-landing-pad", position = {tonumber(x), tonumber(y)}, radius = 3}[1]
end
if not e then rcon.print("no " .. (kv.hub or "pad " .. kv.pad)) return end
local point = e.get_logistic_sections()
local sec
for _, s in pairs(point.sections) do if s.is_manual and s.group == "cargo-" .. (kv.hub or PLANET) then sec = s end end
sec = sec or point.add_section("cargo-" .. (kv.hub or PLANET))
for i = sec.filters_count, 1, -1 do sec.clear_slot(i) end
local i = 0
for item, count in pairs(list) do
  i = i + 1
  local f = {value = {type = "item", name = item, quality = "normal", comparator = "="}, min = count}
  if kv.hub then f.import_from = "nauvis" end
  sec.set_slot(i, f)
end
rcon.print((kv.hub or "pad") .. " asks for trip " .. n .. " to " .. PLANET .. ": " .. i .. " items")

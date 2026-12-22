local PLANET = "vulcanus"
local TRIPS = {
  {["cargo-landing-pad"] = 1, ["construction-robot"] = 100, ["gun-turret"] = 30, ["inserter"] = 3, ["logistic-robot"] = 60, ["medium-electric-pole"] = 18, ["requester-chest"] = 3, ["roboport"] = 1, ["solar-panel"] = 14, ["storage-chest"] = 3, ["uranium-rounds-magazine"] = 150},
  {["advanced-circuit"] = 20, ["assembling-machine-2"] = 4, ["big-electric-pole"] = 5, ["chemical-plant"] = 3, ["construction-robot"] = 50, ["electric-engine-unit"] = 20, ["electric-mining-drill"] = 2, ["electronic-circuit"] = 30, ["fast-inserter"] = 10, ["inserter"] = 9, ["logistic-robot"] = 50, ["long-handed-inserter"] = 11, ["lubricant-barrel"] = 2, ["medium-electric-pole"] = 30, ["offshore-pump"] = 1, ["passive-provider-chest"] = 5, ["pipe"] = 66, ["pipe-to-ground"] = 38, ["refined-concrete"] = 20, ["repair-pack"] = 50, ["requester-chest"] = 4, ["roboport"] = 1, ["splitter"] = 3, ["steam-turbine"] = 5, ["steel-plate"] = 50, ["transport-belt"] = 186, ["underground-belt"] = 10},
  {["big-electric-pole"] = 25, ["electric-mining-drill"] = 12, ["medium-electric-pole"] = 26, ["pipe"] = 26, ["pipe-to-ground"] = 12, ["pumpjack"] = 4, ["roboport"] = 13, ["transport-belt"] = 559},
  {["assembling-machine-2"] = 1, ["concrete"] = 1000, ["electric-engine-unit"] = 200, ["fast-inserter"] = 3, ["low-density-structure"] = 100, ["passive-provider-chest"] = 1, ["pipe"] = 100, ["processing-unit"] = 300, ["requester-chest"] = 2, ["rocket-fuel"] = 100, ["steel-plate"] = 1000}}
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

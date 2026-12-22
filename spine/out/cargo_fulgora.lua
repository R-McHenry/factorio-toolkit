local PLANET = "fulgora"
local TRIPS = {
  {["accumulator"] = 54, ["cargo-landing-pad"] = 1, ["construction-robot"] = 100, ["inserter"] = 3, ["lightning-rod"] = 7, ["logistic-robot"] = 60, ["medium-electric-pole"] = 24, ["requester-chest"] = 3, ["roboport"] = 2, ["storage-chest"] = 3, ["substation"] = 2},
  {["assembling-machine-2"] = 1, ["chemical-plant"] = 4, ["construction-robot"] = 50, ["fast-inserter"] = 16, ["foundry"] = 1, ["inserter"] = 6, ["logistic-robot"] = 50, ["long-handed-inserter"] = 7, ["medium-electric-pole"] = 38, ["offshore-pump"] = 1, ["passive-provider-chest"] = 4, ["pipe"] = 112, ["pipe-to-ground"] = 74, ["repair-pack"] = 50, ["splitter"] = 1, ["substation"] = 1, ["transport-belt"] = 37, ["underground-belt"] = 6},
  {["accumulator"] = 35, ["assembling-machine-2"] = 4, ["big-mining-drill"] = 12, ["boiler"] = 4, ["bulk-inserter"] = 22, ["chemical-plant"] = 1, ["fast-inserter"] = 5, ["fast-splitter"] = 1, ["fast-transport-belt"] = 242, ["inserter"] = 11, ["lightning-rod"] = 10, ["medium-electric-pole"] = 30, ["passive-provider-chest"] = 4, ["pipe"] = 17, ["pipe-to-ground"] = 8, ["requester-chest"] = 1, ["roboport"] = 2, ["steam-engine"] = 8, ["storage-tank"] = 1, ["substation"] = 1},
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

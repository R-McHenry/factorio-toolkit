local PLANET = "fulgora"
local TRIPS = {
  ["1"] = {["accumulator"] = 53, ["cargo-landing-pad"] = 1, ["construction-robot"] = 100, ["inserter"] = 3, ["lightning-rod"] = 7, ["logistic-robot"] = 60, ["medium-electric-pole"] = 24, ["requester-chest"] = 3, ["roboport"] = 2, ["storage-chest"] = 3, ["substation"] = 2},
  ["2"] = {["accumulator"] = 65, ["assembling-machine-2"] = 4, ["big-mining-drill"] = 12, ["boiler"] = 4, ["bulk-inserter"] = 22, ["chemical-plant"] = 1, ["concrete"] = 240, ["construction-robot"] = 50, ["fast-inserter"] = 28, ["fast-splitter"] = 1, ["fast-transport-belt"] = 264, ["inserter"] = 12, ["iron-gear-wheel"] = 480, ["lightning-rod"] = 10, ["logistic-robot"] = 50, ["long-handed-inserter"] = 8, ["medium-electric-pole"] = 52, ["passive-provider-chest"] = 4, ["pipe"] = 126, ["pipe-to-ground"] = 64, ["processing-unit"] = 72, ["repair-pack"] = 50, ["requester-chest"] = 2, ["roboport"] = 2, ["splitter"] = 1, ["steam-engine"] = 8, ["steel-chest"] = 22, ["steel-plate"] = 240, ["storage-tank"] = 1, ["substation"] = 1, ["transport-belt"] = 35, ["underground-belt"] = 8},
  ["3"] = {["assembling-machine-2"] = 1, ["chemical-plant"] = 4, ["fast-inserter"] = 14, ["foundry"] = 1, ["inserter"] = 6, ["long-handed-inserter"] = 1, ["offshore-pump"] = 1, ["passive-provider-chest"] = 5},
  ["4"] = {["assembling-machine-2"] = 1, ["concrete"] = 1000, ["electric-engine-unit"] = 300, ["fast-inserter"] = 3, ["low-density-structure"] = 100, ["passive-provider-chest"] = 1, ["pipe"] = 100, ["processing-unit"] = 300, ["requester-chest"] = 2, ["rocket-fuel"] = 100, ["steel-plate"] = 1400},
  ["stay"] = {["fast-transport-belt"] = 20, ["medium-electric-pole"] = 10, ["lightning-rod"] = 4, ["low-density-structure"] = 50, ["processing-unit"] = 50}, ["keep"] = {["fast-transport-belt"] = 20, ["medium-electric-pole"] = 10, ["lightning-rod"] = 4, ["low-density-structure"] = 50, ["processing-unit"] = 50},
  ["own"] = {["firearm-magazine"] = 50, ["gun-turret"] = 2, ["iron-plate"] = 2000, ["transport-belt"] = 20}}
local FROM = {["foundry"] = "vulcanus", ["big-mining-drill"] = "vulcanus", ["tungsten-carbide"] = "vulcanus", ["tungsten-plate"] = "vulcanus", ["metallurgic-science-pack"] = "vulcanus", ["holmium-plate"] = "fulgora", ["superconductor"] = "fulgora", ["electromagnetic-plant"] = "fulgora", ["recycler"] = "fulgora", ["electromagnetic-science-pack"] = "fulgora", ["biochamber"] = "gleba", ["carbon-fiber"] = "gleba", ["agricultural-science-pack"] = "gleba", ["lithium-plate"] = "aquilo", ["quantum-processor"] = "aquilo", ["railgun-turret"] = "aquilo", ["cryogenic-science-pack"] = "aquilo", ["carbon"] = "aboard"}
-- One list, as the hub's and the landing pad's own request screens set it (out/cargo_PLANET.lua has PLANET, TRIPS and FROM above this).
--   hub=PLATFORM trip=N      the platform asks the planets that make them for the trip's items: Nauvis, or what FROM names
--   pad=X,Y trip=N           the planet's landing pad asks what flies over for it, and still for what trips 1 to N-1 brought: what is
--                            left of them aboard comes down and leaves its slots to the next
--   trip=0                   and for nothing
--   as=NAME                  in a section of this name (the trips share one, "trip"), so a standing list lives beside the trips
-- N may be a word: trip=keep is what the planet goes on needing; a pad with it asks for all the trips' things too, for a hold full of what nobody asks for
-- any more has no slot for carbon, and a ship without carbon drifts till it is eaten.
local kv = ARGS.kv
local list = kv.trip ~= "0" and TRIPS[kv.trip] or {}
if kv.trip ~= "0" and not TRIPS[kv.trip] then rcon.print("no trip " .. kv.trip) return end
if kv.pad and (tonumber(kv.trip) or kv.trip == "keep") then
  local all, n = {}, 1
  for item, count in pairs(list) do all[item] = count end
  while TRIPS[tostring(n)] and n <= (tonumber(kv.trip) or n) do
    for item, count in pairs(TRIPS[tostring(n)]) do all[item] = math.max(all[item] or 0, count) end
    n = n + 1
  end
  list = all
end
local e
if kv.hub then
  for _, p in pairs(game.forces.player.platforms) do if p.name == kv.hub then e = p.hub end end
else
  local x, y = kv.pad:match("^(-?%d+),(-?%d+)$")
  e = game.surfaces[PLANET].find_entities_filtered{name = "cargo-landing-pad", position = {tonumber(x), tonumber(y)}, radius = 3}[1]
end
if not e then rcon.print("no " .. (kv.hub or "pad " .. kv.pad)) return end
local point, name = e.get_logistic_sections(), "cargo-" .. (kv.hub or PLANET) .. "-" .. (kv.as or "trip")
local sec
for _, s in pairs(point.sections) do if s.is_manual and s.group == name then sec = s end end
sec = sec or point.add_section(name)
for i = sec.filters_count, 1, -1 do sec.clear_slot(i) end
local i = 0
for item, count in pairs(list) do
  if not (kv.hub and FROM[item] == "aboard") then
    i = i + 1
    local f = {value = {type = "item", name = item, quality = "normal", comparator = "="}, min = count}
    if kv.hub then      -- left alone, a silo sends an item only when its stock holds a whole rocket of it: the last few of a count never come
      local whole = math.floor(1e6 / prototypes.item[item].weight)
      f.import_from, f.minimum_delivery_count = FROM[item] or "nauvis", math.ceil(math.min(count % whole > 0 and count % whole or whole, math.ceil(whole / 2)) / 2)
    end
    sec.set_slot(i, f)
  end
end
rcon.print((kv.hub or "pad") .. " asks for " .. (kv.trip == "0" and "nothing" or kv.trip .. " to " .. PLANET) .. ": " .. i .. " items")

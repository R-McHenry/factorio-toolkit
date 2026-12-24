local PLANET = "vulcanus"
local TRIPS = {
  ["1"] = {["cargo-landing-pad"] = 1, ["construction-robot"] = 100, ["gun-turret"] = 190, ["inserter"] = 3, ["logistic-robot"] = 60, ["medium-electric-pole"] = 18, ["requester-chest"] = 3, ["roboport"] = 1, ["solar-panel"] = 14, ["storage-chest"] = 3},
  ["2"] = {["gun-turret"] = 40, ["advanced-circuit"] = 20, ["assembling-machine-2"] = 4, ["chemical-plant"] = 3, ["construction-robot"] = 50, ["electric-engine-unit"] = 20, ["electric-mining-drill"] = 2, ["electronic-circuit"] = 30, ["fast-inserter"] = 10, ["inserter"] = 10, ["logistic-robot"] = 50, ["long-handed-inserter"] = 12, ["lubricant-barrel"] = 2, ["medium-electric-pole"] = 29, ["offshore-pump"] = 1, ["passive-provider-chest"] = 6, ["pipe"] = 66, ["pipe-to-ground"] = 38, ["refined-concrete"] = 20, ["repair-pack"] = 50, ["requester-chest"] = 4, ["roboport"] = 1, ["splitter"] = 3, ["steam-turbine"] = 5, ["steel-plate"] = 50, ["transport-belt"] = 188, ["underground-belt"] = 10},
  ["3"] = {["advanced-circuit"] = 100, ["big-electric-pole"] = 25, ["electric-engine-unit"] = 100, ["electric-mining-drill"] = 30, ["electronic-circuit"] = 180, ["lubricant-barrel"] = 6, ["medium-electric-pole"] = 34, ["pipe"] = 26, ["pipe-to-ground"] = 12, ["pumpjack"] = 4, ["refined-concrete"] = 120, ["roboport"] = 13, ["steel-plate"] = 300, ["transport-belt"] = 565},
  ["4"] = {["assembling-machine-2"] = 1, ["concrete"] = 1000, ["electric-engine-unit"] = 300, ["fast-inserter"] = 3, ["low-density-structure"] = 100, ["passive-provider-chest"] = 1, ["pipe"] = 100, ["processing-unit"] = 300, ["requester-chest"] = 2, ["rocket-fuel"] = 100, ["steel-plate"] = 1400},
  ["stay"] = {["advanced-circuit"] = 100, ["electric-engine-unit"] = 200, ["electric-mining-drill"] = 10, ["electronic-circuit"] = 200, ["low-density-structure"] = 100, ["lubricant-barrel"] = 5, ["processing-unit"] = 100, ["refined-concrete"] = 100, ["rocket-fuel"] = 100, ["steel-plate"] = 200}, ["keep"] = {["advanced-circuit"] = 100, ["electric-engine-unit"] = 200, ["electric-mining-drill"] = 10, ["electronic-circuit"] = 200, ["low-density-structure"] = 100, ["lubricant-barrel"] = 5, ["processing-unit"] = 100, ["refined-concrete"] = 100, ["rocket-fuel"] = 100, ["steel-plate"] = 200},
  ["home"] = {["firearm-magazine"] = 50, ["gun-turret"] = 2, ["iron-plate"] = 2000, ["transport-belt"] = 20},
  ["rounds"] = {["firearm-magazine"] = 800, ["gun-turret"] = 40},
  ["own"] = {["firearm-magazine"] = 50, ["gun-turret"] = 2, ["iron-plate"] = 7500, ["transport-belt"] = 20}}
local FROM = {["foundry"] = "vulcanus", ["big-mining-drill"] = "vulcanus", ["tungsten-carbide"] = "vulcanus", ["tungsten-plate"] = "vulcanus", ["metallurgic-science-pack"] = "vulcanus", ["holmium-plate"] = "fulgora", ["superconductor"] = "fulgora", ["electromagnetic-plant"] = "fulgora", ["recycler"] = "fulgora", ["electromagnetic-science-pack"] = "fulgora", ["biochamber"] = "gleba", ["carbon-fiber"] = "gleba", ["agricultural-science-pack"] = "gleba", ["lithium-plate"] = "aquilo", ["quantum-processor"] = "aquilo", ["railgun-turret"] = "aquilo", ["cryogenic-science-pack"] = "aquilo", ["carbon"] = "aboard", ["firearm-magazine"] = "aboard"}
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

local PLANET = "aquilo"
local TRIPS = {
  ["cryo"] = {["cryogenic-science-pack"] = 3000}, ["1"] = {["spidertron"] = 1, ["assembling-machine-2"] = 1, ["burner-inserter"] = 4, ["cargo-landing-pad"] = 1, ["chemical-plant"] = 3, ["concrete"] = 208, ["construction-robot"] = 100, ["fast-inserter"] = 5, ["heat-exchanger"] = 2, ["heat-pipe"] = 263, ["heating-tower"] = 3, ["ice"] = 200, ["inserter"] = 6, ["logistic-robot"] = 60, ["medium-electric-pole"] = 30, ["offshore-pump"] = 1, ["passive-provider-chest"] = 3, ["pipe"] = 42, ["pipe-to-ground"] = 18, ["pumpjack"] = 1, ["requester-chest"] = 8, ["roboport"] = 1, ["rocket-fuel"] = 680, ["solar-panel"] = 11, ["steam-turbine"] = 2, ["storage-chest"] = 3, ["transport-belt"] = 6, ["underground-belt"] = 6},
  ["2"] = {["assembling-machine-2"] = 1, ["carbon-fiber"] = 60, ["chemical-plant"] = 2, ["concrete"] = 174, ["construction-robot"] = 50, ["electric-furnace"] = 2, ["electromagnetic-plant"] = 1, ["fast-inserter"] = 2, ["heat-pipe"] = 238, ["holmium-plate"] = 100, ["inserter"] = 22, ["logistic-robot"] = 50, ["long-handed-inserter"] = 1, ["medium-electric-pole"] = 11, ["passive-provider-chest"] = 8, ["pipe"] = 97, ["pipe-to-ground"] = 58, ["processing-unit"] = 60, ["recycler"] = 1, ["refined-concrete"] = 80, ["repair-pack"] = 50, ["requester-chest"] = 6, ["roboport"] = 2, ["rocket-fuel"] = 300, ["steam-turbine"] = 2, ["storage-chest"] = 4, ["superconductor"] = 160, ["transport-belt"] = 35, ["tungsten-carbide"] = 20, ["tungsten-plate"] = 60, ["underground-belt"] = 6},
  ["3"] = {["concrete"] = 401, ["heat-pipe"] = 249, ["holmium-plate"] = 100, ["medium-electric-pole"] = 25, ["pipe"] = 220, ["pipe-to-ground"] = 8, ["processing-unit"] = 260, ["pumpjack"] = 4, ["refined-concrete"] = 320, ["roboport"] = 2, ["superconductor"] = 260, ["speed-module-2"] = 11},
  ["4"] = {["assembling-machine-2"] = 1, ["concrete"] = 1000, ["electric-engine-unit"] = 300, ["fast-inserter"] = 3, ["low-density-structure"] = 200, ["passive-provider-chest"] = 1, ["pipe"] = 100, ["processing-unit"] = 400, ["requester-chest"] = 2, ["rocket-fuel"] = 200, ["steel-plate"] = 1400, ["cargo-bay"] = 6},
  ["launches"] = {["low-density-structure"] = 1800, ["rocket-fuel"] = 1800, ["processing-unit"] = 2800}, ["stay"] = {["carbon-fiber"] = 1300, ["holmium-plate"] = 600, ["low-density-structure"] = 600, ["processing-unit"] = 1700, ["refined-concrete"] = 100, ["rocket-fuel"] = 600, ["superconductor"] = 1800, ["tungsten-carbide"] = 1000, ["tungsten-plate"] = 450}, ["keep"] = {["carbon-fiber"] = 1300, ["holmium-plate"] = 600, ["low-density-structure"] = 600, ["processing-unit"] = 1700, ["refined-concrete"] = 100, ["rocket-fuel"] = 600, ["superconductor"] = 1800, ["tungsten-carbide"] = 1000, ["tungsten-plate"] = 450},
  ["own"] = {["firearm-magazine"] = 50, ["gun-turret"] = 2, ["iron-plate"] = 2000, ["repair-pack"] = 20, ["transport-belt"] = 20},
  ["far"] = {["copper-cable"] = 200, ["explosives"] = 500, ["fast-inserter"] = 5, ["fast-transport-belt"] = 30, ["gun-turret"] = 4, ["inserter"] = 5, ["iron-plate"] = 1000, ["medium-electric-pole"] = 5, ["repair-pack"] = 50, ["rocket-turret"] = 2, ["space-platform-foundation"] = 100, ["speed-module"] = 8, ["steel-plate"] = 100, ["uranium-fuel-cell"] = 20},
  ["edge"] = {["assembling-machine-3"] = 2, ["copper-cable"] = 600, ["explosives"] = 800, ["fast-inserter"] = 5, ["fast-transport-belt"] = 30, ["gun-turret"] = 4, ["inserter"] = 10, ["iron-plate"] = 1500, ["medium-electric-pole"] = 5, ["railgun-turret"] = 7, ["repair-pack"] = 50, ["rocket-turret"] = 2, ["space-platform-foundation"] = 100, ["speed-module"] = 12, ["steel-plate"] = 300, ["uranium-fuel-cell"] = 20},
  ["guns"] = {["railgun-turret"] = 7},
  ["gunlift"] = {["low-density-structure"] = 250, ["processing-unit"] = 250, ["rocket-fuel"] = 250},
  ["left"] = {["assembling-machine-2"] = 2000, ["burner-inserter"] = 2000, ["carbon-fiber"] = 2000, ["cargo-landing-pad"] = 2000, ["chemical-plant"] = 2000, ["concrete"] = 2000, ["construction-robot"] = 2000, ["cryogenic-science-pack"] = 2000, ["electric-engine-unit"] = 2000, ["electric-furnace"] = 2000, ["electromagnetic-plant"] = 2000, ["heat-exchanger"] = 2000, ["heat-pipe"] = 2000, ["heating-tower"] = 2000, ["holmium-plate"] = 2000, ["logistic-robot"] = 2000, ["long-handed-inserter"] = 2000, ["low-density-structure"] = 2000, ["offshore-pump"] = 2000, ["passive-provider-chest"] = 2000, ["pipe"] = 2000, ["pipe-to-ground"] = 2000, ["processing-unit"] = 2000, ["pumpjack"] = 2000, ["recycler"] = 2000, ["refined-concrete"] = 2000, ["requester-chest"] = 2000, ["roboport"] = 2000, ["rocket-fuel"] = 2000, ["solar-panel"] = 2000, ["steam-turbine"] = 2000, ["storage-chest"] = 2000, ["superconductor"] = 2000, ["transport-belt"] = 2000, ["tungsten-carbide"] = 2000, ["tungsten-plate"] = 2000, ["underground-belt"] = 2000}}
local FROM = {["foundry"] = "vulcanus", ["big-mining-drill"] = "vulcanus", ["tungsten-carbide"] = "nauvis", ["tungsten-plate"] = "nauvis", ["metallurgic-science-pack"] = "vulcanus", ["holmium-plate"] = "fulgora", ["superconductor"] = "fulgora", ["electromagnetic-plant"] = "fulgora", ["recycler"] = "fulgora", ["electromagnetic-science-pack"] = "fulgora", ["biochamber"] = "gleba", ["carbon-fiber"] = "gleba", ["agricultural-science-pack"] = "gleba", ["lithium-plate"] = "aquilo", ["quantum-processor"] = "aquilo", ["railgun-turret"] = "aquilo", ["cryogenic-science-pack"] = "aquilo", ["carbon"] = "aboard"}
-- One list, as the hub's and the landing pad's own request screens set it (out/cargo_PLANET.lua has PLANET, TRIPS and FROM above this).
--   hub=PLATFORM trip=N      the platform asks the planets that make them for the trip's items: Nauvis, or what FROM names
--   pad=X,Y trip=N           the planet's landing pad asks what flies over for it, and still for what trips 1 to N-1 brought: what is
--                            left of them aboard comes down and leaves its slots to the next
--   trip=0                   and for nothing
--   on=PLANET                another planet's pad than this list's own
--   as=NAME                  in a section of this name (the trips share one, "trip"), so a standing list lives beside the trips
-- N may be a word: trip=keep is what the planet goes on needing; a pad with it asks for all the trips' things too, for a hold full of what nobody asks for
-- any more has no slot for carbon, and a ship without carbon drifts till it is eaten. With only=yes the pad of a planet that is done asks for its standing list alone:
-- with the rest it took the robots, the chests and the landing pad out of a hold on its way to the next planet.
local kv = ARGS.kv
local list = kv.trip ~= "0" and TRIPS[kv.trip] or {}
if kv.trip ~= "0" and not TRIPS[kv.trip] then rcon.print("no trip " .. kv.trip) return end
if kv.pad and not kv.only and (tonumber(kv.trip) or kv.trip == "keep") then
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
  e = game.surfaces[kv.on or PLANET].find_entities_filtered{name = "cargo-landing-pad", position = {tonumber(x), tonumber(y)}, radius = 3}[1]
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
      f.import_from, f.minimum_delivery_count = FROM[item] or "nauvis", (FROM[item] and count <= 5) and 1 or math.ceil(math.min(count % whole > 0 and count % whole or whole, math.ceil(whole / 2)) / 2)
    end
    sec.set_slot(i, f)
  end
end
rcon.print((kv.hub or "pad") .. " asks for " .. (kv.trip == "0" and "nothing" or kv.trip .. " to " .. PLANET) .. ": " .. i .. " items")

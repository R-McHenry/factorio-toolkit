local PLANET = "aquilo"
local TRIPS = {
  ["1"] = {["assembling-machine-2"] = 1, ["burner-inserter"] = 2, ["carbon-fiber"] = 60, ["cargo-landing-pad"] = 1, ["chemical-plant"] = 5, ["concrete"] = 285, ["construction-robot"] = 100, ["electric-furnace"] = 2, ["electromagnetic-plant"] = 1, ["fast-inserter"] = 5, ["heat-exchanger"] = 2, ["heat-pipe"] = 480, ["heating-tower"] = 2, ["holmium-plate"] = 100, ["inserter"] = 26, ["logistic-robot"] = 100, ["long-handed-inserter"] = 1, ["medium-electric-pole"] = 41, ["offshore-pump"] = 1, ["passive-provider-chest"] = 9, ["pipe"] = 129, ["pipe-to-ground"] = 80, ["processing-unit"] = 60, ["pumpjack"] = 1, ["recycler"] = 1, ["refined-concrete"] = 80, ["repair-pack"] = 50, ["requester-chest"] = 11, ["roboport"] = 3, ["rocket-fuel"] = 250, ["solar-panel"] = 15, ["steam-turbine"] = 4, ["storage-chest"] = 4, ["superconductor"] = 160, ["transport-belt"] = 48, ["tungsten-carbide"] = 20, ["tungsten-plate"] = 60, ["underground-belt"] = 8},
  ["2"] = {["concrete"] = 342, ["heat-pipe"] = 217, ["medium-electric-pole"] = 23, ["pipe"] = 202, ["pipe-to-ground"] = 2, ["pumpjack"] = 2},
  ["3"] = {},
  ["4"] = {["assembling-machine-2"] = 1, ["concrete"] = 1000, ["electric-engine-unit"] = 200, ["fast-inserter"] = 3, ["low-density-structure"] = 100, ["passive-provider-chest"] = 1, ["pipe"] = 100, ["processing-unit"] = 300, ["requester-chest"] = 2, ["rocket-fuel"] = 100, ["steel-plate"] = 1000},
  ["keep"] = {["carbon-fiber"] = 100, ["holmium-plate"] = 200, ["low-density-structure"] = 100, ["processing-unit"] = 200, ["refined-concrete"] = 200, ["rocket-fuel"] = 100, ["superconductor"] = 200, ["tungsten-carbide"] = 50, ["tungsten-plate"] = 100},
  ["own"] = {["firearm-magazine"] = 500, ["repair-pack"] = 20}}
local FROM = {["foundry"] = "vulcanus", ["big-mining-drill"] = "vulcanus", ["tungsten-carbide"] = "vulcanus", ["tungsten-plate"] = "vulcanus", ["metallurgic-science-pack"] = "vulcanus", ["holmium-plate"] = "fulgora", ["superconductor"] = "fulgora", ["electromagnetic-plant"] = "fulgora", ["recycler"] = "fulgora", ["electromagnetic-science-pack"] = "fulgora", ["biochamber"] = "gleba", ["carbon-fiber"] = "gleba", ["agricultural-science-pack"] = "gleba", ["lithium-plate"] = "aquilo", ["quantum-processor"] = "aquilo", ["cryogenic-science-pack"] = "aquilo", ["carbon"] = "aboard"}
-- One list, as the hub's and the landing pad's own request screens set it (out/cargo_PLANET.lua has PLANET, TRIPS and FROM above this).
--   hub=PLATFORM trip=N      the platform asks the planets that make them for the trip's items: Nauvis, or what FROM names
--   pad=X,Y trip=N           the planet's landing pad asks what flies over for it
--   trip=0                   and for nothing
--   as=NAME                  in a section of this name (the trips share one, "trip"), so a standing list lives beside the trips
-- N may be a word: trip=keep is what the planet goes on needing.
local kv = ARGS.kv
local list = kv.trip ~= "0" and TRIPS[kv.trip] or {}
if kv.trip ~= "0" and not TRIPS[kv.trip] then rcon.print("no trip " .. kv.trip) return end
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
    if kv.hub then f.import_from = FROM[item] or "nauvis" end
    sec.set_slot(i, f)
  end
end
rcon.print((kv.hub or "pad") .. " asks for " .. (kv.trip == "0" and "nothing" or kv.trip .. " to " .. PLANET) .. ": " .. i .. " items")

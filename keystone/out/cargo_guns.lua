local PLANET = "aquilo"
local TRIPS = {["raw"] = {["steel-plate"] = 1600, ["copper-cable"] = 4000, ["explosives"] = 1500, ["iron-plate"] = 2500, ["copper-plate"] = 800}, ["rest"] = {["steel-plate"] = 1000, ["copper-cable"] = 1000, ["explosives"] = 500, ["iron-plate"] = 500, ["copper-plate"] = 100}, ["own"] = {["uranium-fuel-cell"] = 40, ["calcite"] = 350, ["iron-ore"] = 300, ["carbon"] = 300, ["ice"] = 2800}, ["spares"] = {["repair-pack"] = 400, ["space-platform-foundation"] = 2500, ["gun-turret"] = 50, ["rocket-turret"] = 30, ["stone-wall"] = 800, ["fast-transport-belt"] = 300, ["inserter"] = 50, ["bulk-inserter"] = 20, ["cargo-bay"] = 7, ["thruster"] = 4, ["fast-underground-belt"] = 20, ["fast-splitter"] = 8, ["railgun-turret"] = 10, ["medium-electric-pole"] = 20}, ["guns"] = {["railgun-turret"] = 30, ["ice"] = 3500}, ["left"] = {["steel-plate"] = 9999, ["copper-cable"] = 9999, ["explosives"] = 9999, ["iron-plate"] = 9999, ["copper-plate"] = 9999}}
local FROM = {["foundry"] = "vulcanus", ["big-mining-drill"] = "vulcanus", ["tungsten-carbide"] = "vulcanus", ["tungsten-plate"] = "vulcanus", ["metallurgic-science-pack"] = "vulcanus", ["holmium-plate"] = "fulgora", ["superconductor"] = "fulgora", ["electromagnetic-plant"] = "fulgora", ["recycler"] = "fulgora", ["electromagnetic-science-pack"] = "fulgora", ["biochamber"] = "gleba", ["carbon-fiber"] = "gleba", ["agricultural-science-pack"] = "gleba", ["lithium-plate"] = "aquilo", ["quantum-processor"] = "aquilo", ["ice"] = "aquilo", ["railgun-turret"] = "aquilo", ["cryogenic-science-pack"] = "aquilo", ["carbon"] = "aboard"}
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

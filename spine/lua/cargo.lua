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

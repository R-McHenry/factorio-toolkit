-- where the demolishers near the landing are. ARGS: territory numbers to show
local s = game.surfaces.vulcanus
local o = {}
for _, w in ipairs(ARGS.words) do local q = s.get_territories()[tonumber(w)] if q then for _, k in pairs(q.get_segmented_units()) do local p = k.segments[1].position
  o[#o + 1] = string.format("%s %s at %d,%d hp %d mode %s", k.prototype.name:sub(1, 6), w, p.x, p.y, k.health, tostring(k.activity_mode)) end end end
local sp = s.find_entities_filtered{type = "spider-vehicle"}[1]
rcon.print(string.format("%.2f", game.tick / 3600) .. " spider " .. (sp and math.floor(sp.position.x) .. "," .. math.floor(sp.position.y) .. " hp " .. math.floor(sp.health) or "gone") .. " mines " .. s.count_entities_filtered{name = "land-mine"} .. " chests " .. s.count_entities_filtered{name = "iron-chest"} .. " | " .. table.concat(o, "; "))

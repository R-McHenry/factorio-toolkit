-- reading: nests and worms round a place, in clusters of 40 cells, with their distance; our turrets there with rounds; and units. ARGS X,Y [r=220]
local s = game.surfaces.nauvis local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y) local R = tonumber(ARGS.kv.r or 220)
local function group(l, q, val) local g = {} for _, e in pairs(l) do local k = math.floor(e.position.x / q) .. "," .. math.floor(e.position.y / q) g[k] = g[k] or {0, 0, 0, 0} local v = g[k] v[1] = v[1] + 1 v[2] = v[2] + e.position.x v[3] = v[3] + e.position.y v[4] = v[4] + (val and val(e) or 0) end
  local o = {} for _, v in pairs(g) do local a, b = v[2] / v[1], v[3] / v[1] o[#o + 1] = {((a - x) ^ 2 + (b - y) ^ 2) ^ .5, a, b, v[1], v[4]} end table.sort(o, function(a, b) return a[1] < b[1] end) return o end
local A = {{x - R, y - R}, {x + R, y + R}}
for _, v in pairs(group(s.find_entities_filtered{type = {"unit-spawner"}, area = A}, 40)) do rcon.print(string.format("nests %d at %d,%d, %d off", v[4], v[2], v[3], v[1])) end
for _, v in pairs(group(s.find_entities_filtered{type = {"turret"}, force = "enemy", area = A}, 40)) do rcon.print(string.format("worms %d at %d,%d, %d off", v[4], v[2], v[3], v[1])) end
for _, v in pairs(group(s.find_entities_filtered{name = "gun-turret", area = A}, 12, function(e) return e.get_inventory(defines.inventory.turret_ammo).get_item_count() end)) do rcon.print(string.format("turrets %d at %d,%d with %d rounds", v[4], v[2], v[3], v[5])) end
for _, v in pairs(group(s.find_entities_filtered{type = "unit", force = "enemy", area = A}, 40)) do rcon.print(string.format("biters %d at %d,%d", v[4], v[2], v[3])) end

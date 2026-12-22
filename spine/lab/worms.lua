-- every worm near ARGS X,Y (within R): where it is, its health, what it is at; and turrets standing
local s = game.surfaces.vulcanus
local x, y = ARGS.words[1]:match("^(-?%d+),(-?%d+)$") local r = tonumber(ARGS.words[2] or 250)
local o = {}
for _, u in pairs(s.get_segmented_units()) do local b = u.get_body_nodes()[1] local bx, by = b.x or b[1], b.y or b[2]
  if math.abs(bx - x) < r and math.abs(by - y) < r then local a = u.get_ai_state() o[#o + 1] = string.format("%d,%d hp %d ai %d wp %s mode %s", bx, by, u.health, a.type, tostring(a.waypoint), tostring(u.activity_mode)) end end
local n, a = 0, 0 for _, t in pairs(s.find_entities_filtered{name = "gun-turret"}) do n = n + 1 a = a + t.get_inventory(defines.inventory.turret_ammo).get_item_count() end
rcon.print(string.format("%.2f min turrets %d rounds %d | ", game.tick / 3600, n, a) .. table.concat(o, " | "))

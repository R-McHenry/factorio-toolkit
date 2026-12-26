-- reading: where an assembler can stand beside a belt that carries all the ITEMs: hand, 3 by 3, second hand and chest in one line, everything free, a pole in reach of the hands and a roboport over it. ARGS ITEM ... [n=8] [x0,y0,x1,y1]
local s, f, want, box = game.surfaces.nauvis, game.forces.player, {}, nil
for _, w in ipairs(ARGS.words) do if w:find(",") then local a = {} for v in w:gmatch("-?%d+") do a[#a + 1] = tonumber(v) end box = {{a[1], a[2]}, {a[3], a[4]}} else want[#want + 1] = w end end
local n = tonumber(ARGS.kv.n or 8)
local D = {{0, -1, "S", "S"}, {1, 0, "W", "W"}, {0, 1, "N", "N"}, {-1, 0, "E", "E"}}
local function free(x, y) return s.can_place_entity{name = "steel-chest", position = {x + .5, y + .5}, force = f, build_check_type = defines.build_check_type.manual} and s.count_entities_filtered{area = {{x + .1, y + .1}, {x + .9, y + .9}}, type = {"entity-ghost"}} == 0 and s.count_entities_filtered{area = {{x + .1, y + .1}, {x + .9, y + .9}}, force = f} == 0 end
local function pole(x, y) for _, p in pairs(s.find_entities_filtered{type = "electric-pole", position = {x, y}, radius = 9}) do local r = p.prototype.get_supply_area_distance("normal") if math.abs(p.position.x - x) <= r + .4 and math.abs(p.position.y - y) <= r + .4 then return true end end end
local seen, k = {}, 0
for _, b in pairs(s.find_entities_filtered{type = "transport-belt", force = f, area = box}) do
  if k >= n then break end
  local all = true for _, w in pairs(want) do if b.get_transport_line(1).get_item_count(w) + b.get_transport_line(2).get_item_count(w) == 0 then all = false end end
  local x, y = math.floor(b.position.x), math.floor(b.position.y)
  if all and s.find_logistic_network_by_position(b.position, f) then for _, d in pairs(D) do
    local ok = true local function at(i, j) return x + d[1] * i + d[2] * j, y + d[2] * i + d[1] * j end
    if not free(at(1, 0)) or not free(at(5, 0)) or not free(at(6, 0)) then ok = false end
    if ok then for i = 2, 4 do for j = -1, 1 do if not free(at(i, j)) then ok = false end end end end
    local hx, hy = at(1, 0) local ox, oy = at(5, 0) local mx, my = at(3, 0) local cx, cy = at(6, 0)
    local key = math.floor(mx / 6) .. "," .. math.floor(my / 6)
    if ok and #s.find_logistic_networks_by_construction_area({mx, my}, f) > 0 and not seen[key] then seen[key] = true k = k + 1
      rcon.print(string.format("belt %d,%d hand %d,%d %s machine %d,%d hand %d,%d chest %d,%d  power %s %s", x, y, hx, hy, d[3], mx, my, ox, oy, cx, cy, tostring(pole(hx + .5, hy + .5) or false), tostring(pole(mx + .5, my + .5) or false))) end end end
end

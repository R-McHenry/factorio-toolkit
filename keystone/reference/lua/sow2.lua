-- As sow.lua, and nothing laid where a farm tower's trees stand or could: the ring round Gleba's works put a mine into every free plot, four trees of seventeen were left, and at hour 78 the farm starved. What lies on such a plot is taken up.
-- A player's look and click, once per call: ghosts of landmines. Robots bring them from stock, twenty and more at once.
--   nest port=X,Y [reach=55] [each=4] [most=200]     beside every nest and worm in the port's reach, the nearest to it first
--   all [each=4] [most=300]                         the same for every port there is, one look over the whole edge
--   field X0,Y0,X1,Y1 [step=4]                       a field: one every STEP cells, on ground a roboport reaches, clear of what stands and of the ways between
--   sown REGION|all                                    the open ground of a region (out/sown.lua, written by make_mines.py, has SOWN above this)
--   ring X0,Y0,X1,Y1 [in=6] [out=24] [step=3]       all round what stands in the box, IN to OUT cells away from it
--   every one takes surface=PLANET (Nauvis if nothing is said)
local kv, F, W = ARGS.kv, game.forces.player, ARGS.words local s = game.surfaces[kv.surface or "nauvis"]
local PLOT = {}
for _, t in pairs(s.find_entities_filtered{type = "agricultural-tower", force = F}) do
  for i = -3, 3 do for j = -3, 3 do local x, y, g = math.floor(t.position.x) + 3 * i, math.floor(t.position.y) + 3 * j, 0
    for a = -1, 1 do for b = -1, 1 do local n = s.get_tile(x + a, y + b).name if n:find("^natural%-.*soil$") then g = g + 1 end end end
    if g == 9 then for a = -1, 1 do for b = -1, 1 do PLOT[(x + a) * 10000 + y + b] = true end end
      for _, e in pairs(s.find_entities_filtered{name = "entity-ghost", ghost_name = "land-mine", area = {{x - 1, y - 1}, {x + 2, y + 2}}}) do e.destroy() end
      for _, e in pairs(s.find_entities_filtered{name = "land-mine", force = F, area = {{x - 1, y - 1}, {x + 2, y + 2}}}) do if not e.to_be_deconstructed() then e.order_deconstruction(F) end end end end end
end
local n = 0
local function put(x, y)
  if PLOT[math.floor(x) * 10000 + math.floor(y)] then return end
  if s.can_place_entity{name = "land-mine", position = {x, y}, force = F, build_check_type = defines.build_check_type.manual_ghost} and s.count_entities_filtered{name = "entity-ghost", position = {x, y}, radius = 1} == 0 and #s.find_logistic_networks_by_construction_area({x, y}, F) > 0 then
    s.create_entity{name = "entity-ghost", inner_name = "land-mine", position = {x, y}, force = F, expires = false} n = n + 1 return true end
end
if W[1] == "all" then local seen, foes, each, most = {}, 0, tonumber(kv.each or 4), tonumber(kv.most or 300)
  for _, p in pairs(s.find_entities_filtered{name = "roboport", force = F}) do local q = p.position
    for _, f in pairs(s.find_entities_filtered{type = {"turret", "unit-spawner"}, force = "enemy", area = {{q.x - 58, q.y - 58}, {q.x + 58, q.y + 58}}}) do if not seen[f.unit_number] then seen[f.unit_number] = true foes = foes + 1
      local k, b = 0, f.bounding_box for r = 1, 3 do for a = 0, 15 do if k < each and n < most then local x, y = f.position.x + ((b.right_bottom.x - b.left_top.x) / 2 + r * .7) * math.cos(a * math.pi / 8 * 5), f.position.y + ((b.right_bottom.y - b.left_top.y) / 2 + r * .7) * math.sin(a * math.pi / 8 * 5) if put(math.floor(x) + .5, math.floor(y) + .5) then k = k + 1 end end end end end end end
  rcon.print(foes .. " worms and nests in reach; " .. n .. " mines ordered") return end
if W[1] == "nest" then
  local px, py = kv.port:match("(-?%d+),(-?%d+)") px, py = tonumber(px), tonumber(py) local R, each, most = tonumber(kv.reach or 55), tonumber(kv.each or 4), tonumber(kv.most or 200)
  local foes = s.find_entities_filtered{type = {"turret", "unit-spawner"}, force = "enemy", area = {{px - R - 4, py - R - 4}, {px + R + 4, py + R + 4}}}
  table.sort(foes, function(a, b) return (a.position.x - px) ^ 2 + (a.position.y - py) ^ 2 < (b.position.x - px) ^ 2 + (b.position.y - py) ^ 2 end)
  for _, f in pairs(foes) do local k, b = 0, f.bounding_box
    for r = 1, 3 do for a = 0, 15 do if k < each and n < most then local x, y = f.position.x + ((b.right_bottom.x - b.left_top.x) / 2 + r * .7) * math.cos(a * math.pi / 8 * 5), f.position.y + ((b.right_bottom.y - b.left_top.y) / 2 + r * .7) * math.sin(a * math.pi / 8 * 5) if put(math.floor(x) + .5, math.floor(y) + .5) then k = k + 1 end end end end end
  rcon.print(#foes .. " worms and nests in reach; " .. n .. " mines ordered") return
end
if W[1] == "sown" then local foes = s.find_entities_filtered{type = {"turret", "unit-spawner"}, force = "enemy", area = {{-250, -400}, {800, 480}}}      -- not beside a living nest: its own idlers eat them
  local function far(x, y) for _, f in pairs(foes) do local a, b = f.position.x - x, f.position.y - y if a * a + b * b < 1225 then return false end end return true end
  for r, d in pairs(SOWN) do if W[2] == "all" or r == W[2] then for y, xs in pairs(d) do for _, x in pairs(xs) do if far(x, y) then put(x + .5, y + .5) end end end end end rcon.print(n .. " mines ordered") return end
if W[1] == "ring" then local a, b, c, d = W[2]:match("(-?%d+),(-?%d+),(-?%d+),(-?%d+)") local I, O, step = tonumber(kv["in"] or 6), tonumber(kv.out or 24), tonumber(kv.step or 3) local D = {}
  for _, e in pairs(s.find_entities_filtered{area = {{tonumber(a), tonumber(b)}, {tonumber(c), tonumber(d)}}, force = F}) do local n = e.name
    if n ~= "land-mine" and not (n == "entity-ghost" and e.ghost_name == "land-mine") and not e.type:find("robot") and e.type ~= "cargo-pod" and not e.type:find("spider") then local q = e.bounding_box
      for x = math.floor((q.left_top.x - O) / step), math.floor((q.right_bottom.x + O) / step) do for y = math.floor((q.left_top.y - O) / step), math.floor((q.right_bottom.y + O) / step) do local X, Y = x * step + .5, y * step + .5
        local u, v = math.max(q.left_top.x - X, 0, X - q.right_bottom.x), math.max(q.left_top.y - Y, 0, Y - q.right_bottom.y) local r = u * u + v * v if r <= O * O then local k = x * 10000 + y if not D[k] or r < D[k][1] then D[k] = {r, X, Y} end end end end end end
  for _, q in pairs(D) do if q[1] >= I * I then put(q[2], q[3]) end end rcon.print(n .. " mines ordered") return end
local x0, y0, x1, y1 = W[2]:match("(-?%d+),(-?%d+),(-?%d+),(-?%d+)") local step = tonumber(kv.step or 4)
for x = tonumber(x0), tonumber(x1), step do for y = tonumber(y0), tonumber(y1), step do put(x + .5, y + .5) end end rcon.print(n .. " mines ordered")

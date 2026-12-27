-- the bench only: one platform to count asteroid chunks on. Foundation W x L, collectors on its sides, free power.
-- ARGS: name=ID at=PLANET | at=CONNECTION d=FRACTION; w= l= n= s= e= wc= (collectors on north, south, east, west edge)
--       q=quality guns=0|1 (turrets fed for nothing) thrust=N fuel=PERCENT
local kv, F = ARGS.kv, game.forces.player
local function n(k, d) return tonumber(kv[k] or d) end
local conn = prototypes.space_connection[kv.at]
local planet = conn and conn.from.name or kv.at
local away = not game.planets[planet] and planet      -- the edge is no planet: made at home and set there
if away then planet = "nauvis" end
local p = F.create_space_platform{name = kv.name, planet = planet, starter_pack = "space-platform-starter-pack"}
p.apply_starter_pack()
local s, W, L = p.surface, n("w", 30), n("l", 30)
local x0, y0 = -math.floor(W / 2), -math.floor(L / 2)
local x1, y1 = x0 + W, y0 + L                       -- tiles x0..x1-1
local t = {} for x = x0, x1 - 1 do for y = y0, y1 - 1 do t[#t + 1] = {name = "space-platform-foundation", position = {x, y}} end end
s.set_tiles(t)
local refused = 0
local function make(name, x, y, d, q) local e = s.create_entity{name = name, position = {x, y}, direction = d or 0, force = F, quality = q}
  if e then e.destructible = false else refused = refused + 1 end return e end
local function along(count, a, len, f) for i = 1, count do f(math.floor(a + 1.5 + (count == 1 and (len - 3) / 2 or (len - 3) * (i - 1) / (count - 1))) - 0.5 + 0) end end
local q = kv.q or "normal"
local got = 0
local function col(x, y, d) if make("asteroid-collector", x, y, d, q) then got = got + 1 end end
along(n("n", 0), x0, W, function(x) col(x, y0 + 0.5, 0) end)
along(n("s", 0), x0, W, function(x) col(x, y1 - 0.5, 8) end)
along(n("e", 0), y0 + 3, L - 6, function(y) col(x1 - 0.5, y, 4) end)
along(n("wc", 0), y0 + 3, L - 6, function(y) col(x0 + 0.5, y, 12) end)
-- thrusters on the south edge, fuel out of endless pipes (as keystone/reference/lua/rig.lua)
local k = n("thrust", 0)
for i = 1, k do local x = math.floor(x0 + W * (i - 0.5) / k)
  local h = make("thruster", x, y1 - 1.5)
  if h then local tt = {} for a = -2, 1 do for b = 3, 8 do tt[#tt + 1] = {name = "empty-space", position = {x + a, y1 - 2 + b}} end end s.set_tiles(tt)
    for j, f in ipairs{"thruster-fuel", "thruster-oxidizer"} do local pipe = make("infinity-pipe", h.position.x + (j == 1 and 2.5 or -2.5), h.position.y)
      if pipe then pipe.set_infinity_pipe_filter{name = f, percentage = n("fuel", 100) / 100, mode = "exactly"} end end end end
-- turrets, each with an endless chest and a hand
if n("guns", 0) == 1 then
  local function armed(name, x, y, half, dx, dy, item, sizes)
    local e = make(name, x, y, dx == 1 and 12 or dx == -1 and 4 or dy == -1 and 8 or 0) if not e then return end
    local i = 1 for _, z in ipairs(sizes) do for _, kind in ipairs{"metallic", "carbonic", "oxide"} do e.set_priority_target(i, z .. "-" .. kind .. "-asteroid") i = i + 1 end end
    e.ignore_unprioritised_targets = true
    local hx, hy = x + dx * (half + 0.5), y + dy * (half + 0.5)
    make("bulk-inserter", hx, hy, dx == 1 and 4 or dx == -1 and 12 or dy == 1 and 8 or 0)
    local c = make("infinity-chest", hx + dx, hy + dy) if c then c.set_infinity_container_filter(1, {name = item, count = 100, mode = "at-least"}) end end
  local big, huge = kv.at:find("aquilo") or kv.at:find("edge"), kv.at:find("edge")
  -- a row along the front and one along the back (dy: towards the middle), then the flanks
  for _, side in ipairs(n("thrust", 0) > 0 and {{y0, 1}} or {{y0, 1}, {y1, -1}}) do local b, dy = side[1], side[2]
    for x = x0 + 4, x1 - 4, 6 do armed("gun-turret", x, b + dy * 6, 1, 0, dy, "uranium-rounds-magazine", {"small", "medium"}) end
    if big then
      for x = x0 + 4, x1 - 4, 6 do armed("rocket-turret", x + 0.5, b + dy * 11.5, 1.5, 0, dy, "rocket", {"big", "medium"}) end
      for x = x0 + 4, x1 - 4, 8 do armed("railgun-turret", x + 0.5, b + dy * 18.5, 2.5, 0, dy, "railgun-ammo", {"huge", "big"}) end
    end end
  for y = y0 + 25, y1 - 25, 6 do
    armed("gun-turret", x0 + 4, y, 1, 1, 0, "uranium-rounds-magazine", {"small", "medium"})
    armed("gun-turret", x1 - 4, y, 1, -1, 0, "uranium-rounds-magazine", {"small", "medium"}) end
end
-- power: substations over all of it, each with its own endless source
local xs, ys = {}, {}
for x = x0 + 6, x1 - 7, 15 do xs[#xs + 1] = x end xs[#xs + 1] = x1 - 6
for y = y0 + 8, y1 - 9, 15 do ys[#ys + 1] = y end ys[#ys + 1] = y1 - 8
for i, x in ipairs(xs) do for j, y in ipairs(ys) do if n("guns", 0) == 1 or i == 1 or i == #xs or j == 1 or j == #ys then   -- unarmed: only the edges use power
  local at = s.find_non_colliding_position("substation", {x, y}, 6, 1, true)
  if at then local sub = s.create_entity{name = "substation", position = at, force = F} if sub then sub.destructible = false end
    local b = s.find_non_colliding_position("electric-energy-interface", {x, y}, 8, 1, true)
    if b then local e = s.create_entity{name = "electric-energy-interface", position = b, force = F} e.destructible = false
      e.power_production = 1e9 / 60 e.electric_buffer_size = 1e10 e.energy = 1e10 end end end end end
if s.find_entities_filtered{name = "space-platform-hub"}[1] then s.find_entities_filtered{name = "space-platform-hub"}[1].destructible = false end
if away then if conn then else p.space_location = away end end
if conn then p.space_connection = conn p.distance = n("d", 0.5)
  -- the thrusters burn only for a platform that has somewhere to go
  local rest = kv.loop and {{type = "time", compare_type = "and", ticks = 60}} or {{type = "inactivity", compare_type = "and", ticks = 360000}}
  local records = {{station = conn.to.name, wait_conditions = rest}}
  if kv.loop then records[2] = {station = conn.from.name, wait_conditions = rest} end
  p.schedule = {current = 1, records = records}
  p.paused = false end
rcon.print(kv.name .. " collectors " .. got .. " refused " .. refused .. " weight " .. p.weight)

-- the bench only: a bare hull to measure what a leg demands. Ammunition, power and fuel are endless; what is measured is how much of each is used.
-- ARGS: name=N from=PLANET to=PLANET w=WIDTH l=LENGTH rail=N flank=N rocket=N gun=N laser=N thrust=N ammo=ITEM rocketammo=ITEM
local kv, F = ARGS.kv, game.forces.player
local function n(k, d) return tonumber(kv[k] or d) end
for _, p in pairs(F.platforms) do p.destroy(1) end
local p = F.create_space_platform{name = kv.name or "rig", planet = kv.from or "aquilo", starter_pack = "space-platform-starter-pack"}
p.apply_starter_pack()
local s, W, L = p.surface, n("w", 40), n("l", 50)
local x0, x1, y0, y1 = -W / 2, W / 2 - 1, -L / 2, L / 2 - 1
local t = {} for x = x0, x1 do for y = y0, y1 do t[#t + 1] = {name = "space-platform-foundation", position = {x, y}} end end s.set_tiles(t)
local put, why = {}, {}
local function make(name, x, y, d, more) local a = {name = name, position = {x, y}, direction = d or 0, force = F} for k, v in pairs(more or {}) do a[k] = v end
  local e = s.create_entity(a) if e then put[name] = (put[name] or 0) + 1 else why[name] = (why[name] or 0) + 1 end return e end
local function aim(e, sizes) local i = 1 for _, z in ipairs(sizes) do for _, k in ipairs{"metallic", "carbonic", "oxide"} do e.set_priority_target(i, z .. "-" .. k .. "-asteroid") i = i + 1 end end e.ignore_unprioritised_targets = true end
-- a turret with an endless chest and a hand behind it (dx, dy: towards the ship's middle)
local function armed(name, x, y, d, dx, dy, half, item, sizes)
  local e = make(name, x, y, d) if not e then return end if sizes then aim(e, sizes) end
  if item then local hx, hy = x + dx * (half + 0.5), y + dy * (half + 0.5)
    make("bulk-inserter", hx, hy, dx == 1 and 4 or dx == -1 and 12 or dy == 1 and 8 or 0)
    local c = make("infinity-chest", hx + dx, hy + dy) if c then c.set_infinity_container_filter(1, {name = item, count = 200, mode = "at-least"}) end end end
local function row(count, f) for i = 1, count do f(x0 + W * (i - 0.5) / count) end end
local R, G = kv.rocketammo or "rocket", kv.ammo or "piercing-rounds-magazine"
row(n("rail", 8), function(x) armed("railgun-turret", math.floor(x) + 0.5, y0 + 2.5, 0, 0, 1, 2.5, "railgun-ammo", kv.rails == "all" and {"huge", "big", "medium"} or {"huge", "big"}) end)
row(n("gun", 10), function(x) armed("gun-turret", math.floor(x), y0 + 9, 0, 0, 1, 1, G, {"small", "medium"}) end)
row(n("rocket", 6), function(x) armed("rocket-turret", math.floor(x) + 0.5, y0 + 13.5, 0, 0, 1, 1.5, R, (kv.rockets == "medium" and {"medium"} or {"medium", "big"})) end)
row(n("laser", 0), function(x) local e = make("laser-turret", math.floor(x), y0 + 18, 0) if e then aim(e, {"small"}) end end)
for i = 1, n("flank", 2) do local y = math.floor(y0 + 20 + (L - 28) * (i - 0.5) / n("flank", 2)) + 0.5
  armed("railgun-turret", x0 + 2.5, y, 12, 1, 0, 2.5, "railgun-ammo", {"huge", "big"}) armed("railgun-turret", x1 + 1 - 2.5, y, 4, -1, 0, 2.5, "railgun-ammo", {"huge", "big"})
  armed("gun-turret", x0 + 1, y + 5, 12, 1, 0, 1, G, {"small", "medium"}) armed("gun-turret", x1, y + 5, 4, -1, 0, 1, G, {"small", "medium"}) end
local e = make("electric-energy-interface", 10, 10) e.power_production = 1e9 / 60 e.electric_buffer_size = 1e10 e.energy = 1e10
for x = x0 + 4, x1 - 3, 15 do for y = y0 + 8, y1 - 6, 15 do s.create_entity{name = "substation", position = {math.floor(x), y}, force = F} end end
local k = n("thrust", 4) row(k, function(x) local h = make("thruster", math.floor(x), y1 - 0.5 + 0, 0)
  if h then local tt = {} for a = -2, 1 do for b = 3, 8 do tt[#tt + 1] = {name = "empty-space", position = {math.floor(x) + a, y1 - 1 + b}} end end s.set_tiles(tt)
    for i, f in ipairs{"thruster-fuel", "thruster-oxidizer"} do local q = s.create_entity{name = "infinity-pipe", position = {h.position.x + (i == 1 and 2.5 or -2.5), h.position.y}, force = F}
      if q then q.set_infinity_pipe_filter{name = f, percentage = n("fuel", 100) / 100, mode = "exactly"} end end end end)
p.schedule = {current = 1, records = {{station = kv.to or "solar-system-edge", wait_conditions = {{type = "inactivity", compare_type = "and", ticks = 3600}}}}} p.paused = false
rcon.print(s.name .. " placed " .. serpent.line(put) .. " refused " .. serpent.line(why) .. " weight " .. p.weight)

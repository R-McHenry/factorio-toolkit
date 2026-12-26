-- The land bench's order, given again and again: clear what the builders reach, step one port further out, sow. Everything as ghosts, out of the base's own store.
-- ARGS [most=300] mines a look for nests  [ports=4] sites open at once  [step=6] one mine to STEP x STEP cells of new ground  [near=42] no port nearer to a worm or nest than this (a big worm shoots 38)  [at=200,0] the middle the land grows round
local kv, F, s = ARGS.kv, game.forces.player, game.surfaces.nauvis
local look = tonumber(kv.look or 45)      -- how far ahead of a site the ground must have been seen
local most, open, step, near = tonumber(kv.most or 300), tonumber(kv.ports or 4), tonumber(kv.step or 6), tonumber(kv.near or 42)
local cx, cy = (kv.at or "200,0"):gsub('"', ""):match("(-?%d+),(-?%d+)") cx, cy = tonumber(cx), tonumber(cy)
local manual = defines.build_check_type.manual_ghost
local P, wait = {}, 0
for _, p in pairs(s.find_entities_filtered{name = "roboport", force = F}) do P[#P + 1] = {x = p.position.x, y = p.position.y, built = true, e = p} end
for _, p in pairs(s.find_entities_filtered{name = "entity-ghost", ghost_name = "roboport", force = F}) do P[#P + 1] = {x = p.position.x, y = p.position.y} wait = wait + 1 end
local X0, Y0, X1, Y1 = 1e9, 1e9, -1e9, -1e9 for _, q in pairs(P) do X0, Y0, X1, Y1 = math.min(X0, q.x), math.min(Y0, q.y), math.max(X1, q.x), math.max(Y1, q.y) end
local foes = s.find_entities_filtered{type = {"turret", "unit-spawner"}, force = "enemy", area = {{X0 - 110, Y0 - 110}, {X1 + 110, Y1 + 110}}}
local function dist(x, y, f) return math.max(math.abs(f.position.x - x), math.abs(f.position.y - y)) end
local function foe(x, y, r) for _, f in pairs(foes) do if (f.position.x - x) ^ 2 + (f.position.y - y) ^ 2 < r * r then return true end end end
local mines = 0
local function mine(x, y)
  if s.can_place_entity{name = "land-mine", position = {x, y}, force = F, build_check_type = manual} and s.count_entities_filtered{name = {"entity-ghost", "land-mine"}, position = {x, y}, radius = 1} == 0 then
    s.create_entity{name = "entity-ghost", inner_name = "land-mine", position = {x, y}, force = F, expires = false} mines = mines + 1 return true end
end
-- 1. nests in reach, the nearest first, each by enough at once
local free, store, cells = 0, 0, 0 for _, w in pairs(F.logistic_networks[s.name] or {}) do if #w.cells > cells then cells = #w.cells free = w.available_construction_robots store = w.get_item_count("land-mine") end end
local L = {} for _, f in pairs(foes) do local d = 1e9 for _, q in pairs(P) do if q.built then d = math.min(d, dist(q.x, q.y, f)) end end if d <= 54 then L[#L + 1] = {d, f} end end
table.sort(L, function(a, b) return a[1] < b[1] end)
local left, struck = math.min(most, free * .8, store), 0
for _, q in ipairs(L) do local f = q[2] local r = f.prototype.resistances and f.prototype.resistances.explosion or {}
  local each = math.ceil(f.max_health / ((250 * (1 + F.get_ammo_damage_modifier("landmine")) - (r.decrease or 0)) * (1 - (r.percent or 0)))) + 1
  if left < each then break end local k, b = 0, f.bounding_box
  for r = 1, 3 do for a = 0, 15 do if k < each and mine(math.floor(f.position.x + ((b.right_bottom.x - b.left_top.x) / 2 + r * .7) * math.cos(a * math.pi / 8 * 5)) + .5, math.floor(f.position.y + ((b.right_bottom.y - b.left_top.y) / 2 + r * .7) * math.sin(a * math.pi / 8 * 5)) + .5) then k = k + 1 end end end
  left, struck = left - k, struck + 1 end
-- the rest wait for the next look, and no builder flies to a mine in their shadow: one by one they die there (land_bench, 26 December: three hundred builders to none in half an hour with two thousand mines in store)
local hit, called, wait2 = {}, 0, 0 for k = 1, struck do hit[L[k][2].unit_number] = true end
for _, f in pairs(foes) do if not hit[f.unit_number] then local near = 0 for _, g in pairs(s.find_entities_filtered{name = "entity-ghost", ghost_name = "land-mine", position = f.position, radius = 34}) do local mineof = false
  for k = 1, struck do local p = L[k][2].position if (p.x - g.position.x) ^ 2 + (p.y - g.position.y) ^ 2 < 36 then mineof = true break end end if not mineof then g.destroy() called = called + 1 end end end end
local calm = struck == #L and free >= tonumber(kv.free or 120) and store >= 300
-- 2. a port further out where nothing lives within NEAR cells of it, the one that brings most new ground first (a cell of 8 x 8 for ten cells of way)
local net for _, w in pairs(F.logistic_networks[s.name] or {}) do if not net or #w.cells > #net.cells then net = w end end local have, poles = net and net.get_item_count("roboport") or 0, net and net.get_item_count("big-electric-pole") or 0
local G, gone = {}, {} for _, q in pairs(P) do for a = math.ceil((q.x - 54) / 8), math.floor((q.x + 54) / 8) do for b = math.ceil((q.y - 54) / 8), math.floor((q.y + 54) / 8) do G[a * 10000 + b] = true end end end
local function gain(x, y) local n = 0 for a = math.ceil((x - 54) / 8), math.floor((x + 54) / 8) do for b = math.ceil((y - 54) / 8), math.floor((y + 54) / 8) do if not G[a * 10000 + b] and not s.get_tile(a * 8, b * 8).collides_with("player") then n = n + 1 end end end return n end
local C, sites, why = {}, 0, {water = 0, foe = 0, dark = 0}
if calm and wait < open and have > wait then
  for _, q in pairs(P) do if q.built then for _, d in pairs{{1, 0}, {-1, 0}, {0, 1}, {0, -1}} do for _, r in ipairs{48, 36, 24} do
    local x, y = math.floor(q.x + d[1] * r), math.floor(q.y + d[2] * r) local ok = true
    for _, o in pairs(P) do if math.max(math.abs(o.x - x), math.abs(o.y - y)) < r - 8 then ok = false break end end
    if ok then if not F.is_chunk_charted(s, {math.floor((x + d[1] * look) / 32), math.floor((y + d[2] * look) / 32)}) then why.dark = why.dark + 1 elseif foe(x, y, near) then why.foe = why.foe + 1 else local g = gain(x, y) if g >= tonumber(kv.gain or 30) then C[#C + 1] = {((x - cx) ^ 2 + (y - cy) ^ 2) ^ .5 / 10 - g, x, y, q} end break end end end end end end
  table.sort(C, function(a, b) return a[1] < b[1] end)
end
local function spot(name, x, y, r, ok) local b, bd for a = -r, r do for c = -r, r do local d = a * a + c * c if (not bd or d < bd) and (not ok or ok(x + a, y + c)) and s.can_place_entity{name = name, position = {x + a, y + c}, force = F, build_check_type = manual, forced = true} and s.count_entities_filtered{force = F, area = {{x + a - 2, y + c - 2}, {x + a + 2, y + c + 2}}, name = "land-mine", invert = true, limit = 1} == 0 then b, bd = {x + a, y + c}, d end end end return b end
local W = defines.wire_connector_id.pole_copper
for _, c in ipairs(C) do if wait >= open or have <= wait then break end local x, y, q = c[2], c[3], c[4] local fresh = true
  for _, o in pairs(P) do if math.max(math.abs(o.x - x), math.abs(o.y - y)) < 20 then fresh = false end end
  if fresh then local p = spot("roboport", x, y, 8, function(a, b) return math.abs(a - q.x) <= 49 and math.abs(b - q.y) <= 49 end)
    local src, sd for _, e in pairs(s.find_entities_filtered{type = "electric-pole", position = {q.x, q.y}, radius = 22, force = F}) do if p and e.name ~= "small-electric-pole" then local d = (e.position.x - p[1]) ^ 2 + (e.position.y - p[2]) ^ 2 if not sd or d < sd then src, sd = e, d end end end
    if p and src then local N, lx, ly, reach, good = {}, src.position.x, src.position.y, src.name == "big-electric-pole" and 28 or 8, false
      local ex, ey = p[1] + (p[1] > lx and -3 or 3), p[2]
      for _ = 1, 8 do local dx, dy = ex - lx, ey - ly local d = (dx * dx + dy * dy) ^ .5 local f = math.min(1, (reach - 1) / math.max(d, 1))
        local z = spot("big-electric-pole", math.floor(lx + dx * f + .5), math.floor(ly + dy * f + .5), f == 1 and 1 or 6, function(a, b) return (a - lx) ^ 2 + (b - ly) ^ 2 <= reach * reach and not (math.abs(a - p[1]) < 3 and math.abs(b - p[2]) < 3) end)
        if not z then break end N[#N + 1] = z lx, ly, reach = z[1], z[2], 29 if f == 1 then good = true break end end
      if good then local prev = src
        for _, z in ipairs(N) do local g = s.create_entity{name = "entity-ghost", inner_name = "big-electric-pole", position = z, force = F, expires = false} if g then g.get_wire_connector(W, true).connect_to(prev.get_wire_connector(W, true)) prev = g end end
        s.create_entity{name = "entity-ghost", inner_name = "roboport", position = p, force = F, expires = false} P[#P + 1] = {x = p[1], y = p[2]} wait, sites = wait + 1, sites + 1 else why.water = why.water + 1 end else why.water = why.water + 1 end end end
-- 3. new ground is sown where no nest is near; the ground of the ports that stood at the start is sown already
local fields = 0
for _, q in pairs(P) do if calm and q.built and q.e.energy > 0 and store - mines > 300 and fields < 3 and not foe(q.x, q.y, 60) then local n0 = mines
  if s.count_entities_filtered{name = {"land-mine"}, position = {q.x, q.y}, radius = 36} + s.count_entities_filtered{name = "entity-ghost", ghost_name = "land-mine", position = {q.x, q.y}, radius = 36} < 20 then
    for a = -36, 36, step do for b = -36, 36, step do local x, y = math.floor((q.x + a) / step) * step + .5, math.floor((q.y + b) / step) * step + .5 if s.count_entities_filtered{force = F, position = {x, y}, radius = 3, type = {"land-mine", "entity-ghost", "logistic-robot", "construction-robot"}, invert = true, limit = 1} == 0 then mine(x, y) end end end
    if mines > n0 then fields = fields + 1 end end end end
rcon.print(string.format("%d in reach, %d struck, %d mines ordered (%d in store), %d builders free, %d sites opened of %d (%d waiting, %d ports in store), %d fields, %d called off; no site: water %d foe %d dark %d", #L, struck, mines, store, free, sites, #C, wait, have, fields, called, why.water, why.foe, why.dark))

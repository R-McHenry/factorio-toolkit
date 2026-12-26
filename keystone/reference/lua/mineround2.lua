-- lua/mineround.lua as it is from the day the eastern copper's ports stand: round those only what sits within 42 cells is struck. Three groups of a dozen nests lay 45 to 57 off, harmless there, and struck all the same: three hundred builders were forty-five in three hours.
-- The hourly look over the held ground, as a player at the map would: mines beside every nest and worm in any port's reach, and what was laid beside one that is gone taken up again if it lies outside the field (more than FIELD cells from every port): left there it is laid anew for ever, for the next nests' idlers.
-- A nest is struck by many at once or not at all. Every kind gets the mines its hit points take and one over (a big worm ten: with four it lived, each mine that went off called for one builder more, and every one flew alone into its fire: a thousand in an hour and a half, eight left).
-- So: the nearest to a port first, as many as the builders at home carry in one flight; and round those that must wait no mine is ordered, and what lies ordered there is called off.
-- ARGS [surface=PLANET] [most=300] [field=38]
local kv, F = ARGS and ARGS.kv or {}, game.forces.player local s = game.surfaces[kv.surface or "nauvis"] local most, field = tonumber(kv.most or 300), tonumber(kv.field or 38)
local AX, AY = (kv.ahead or ""):match("(-?%d+),(-?%d+)") AX, AY = tonumber(AX), tonumber(AY)      -- ahead=X,Y: and what sits where the next port is to stand
local P, seen, foes, n, up = {}, {}, {}, 0, 0
for _, p in pairs(s.find_entities_filtered{name = "roboport", force = F}) do P[#P + 1] = p.position end
local function put(x, y)
  if s.can_place_entity{name = "land-mine", position = {x, y}, force = F, build_check_type = defines.build_check_type.manual_ghost} and s.count_entities_filtered{name = "entity-ghost", position = {x, y}, radius = 1} == 0 and #s.find_logistic_networks_by_construction_area({x, y}, F) > 0 then
    s.create_entity{name = "entity-ghost", inner_name = "land-mine", position = {x, y}, force = F, expires = false} n = n + 1 return true end
end
for _, q in pairs(P) do for _, f in pairs(s.find_entities_filtered{type = {"turret", "unit-spawner"}, force = "enemy", area = {{q.x - 58, q.y - 58}, {q.x + 58, q.y + 58}}}) do
  local dx, dy = math.abs(f.position.x - q.x), math.abs(f.position.y - q.y) local R = q.x > 620 and not (AX and math.abs(f.position.x - AX) <= 42 and math.abs(f.position.y - AY) <= 42) and 42 or 57 if not seen[f.unit_number] and dx <= R and dy <= R then seen[f.unit_number] = true foes[#foes + 1] = f end end end
local function by(p, r) for _, f in pairs(foes) do if (f.position.x - p.x) ^ 2 + (f.position.y - p.y) ^ 2 < r * r then return true end end end
local function inside(p) for _, q in pairs(P) do if math.abs(p.x - q.x) <= field and math.abs(p.y - q.y) <= field then return true end end end
if not kv.surface then
  for _, e in pairs(s.find_entities_filtered{name = "entity-ghost", ghost_name = "land-mine"}) do if not inside(e.position) and not by(e.position, 7) then e.destroy() up = up + 1 end end
  for _, e in pairs(s.find_entities_filtered{name = "land-mine", force = F}) do if not inside(e.position) and not by(e.position, 7) and not e.to_be_deconstructed() then e.order_deconstruction(F) up = up + 1 end end
end
-- What lies in the shadow of a nest nobody can reach is given up: its idlers set the mines off all day, and the builders who laid them anew died faster than they were made, 270 an hour, from three hundred to nineteen in five hours.
if not kv.surface and #P > 0 then
  local X0, Y0, X1, Y1 = 1e9, 1e9, -1e9, -1e9 for _, q in pairs(P) do X0, Y0, X1, Y1 = math.min(X0, q.x), math.min(Y0, q.y), math.max(X1, q.x), math.max(Y1, q.y) end
  for _, f in pairs(s.find_entities_filtered{type = {"turret", "unit-spawner"}, force = "enemy", area = {{X0 - 100, Y0 - 100}, {X1 + 100, Y1 + 100}}}) do if not seen[f.unit_number] then
    for _, e in pairs(s.find_entities_filtered{name = "entity-ghost", ghost_name = "land-mine", position = f.position, radius = 34}) do e.destroy() up = up + 1 end
    for _, e in pairs(s.find_entities_filtered{name = "land-mine", position = f.position, radius = 34}) do if not e.to_be_deconstructed() and not by(e.position, 7) then e.order_deconstruction(F) up = up + 1 end end end end
end
local free = 0 for _, w in pairs(F.logistic_networks[s.name] or {}) do free = math.max(free, math.min(w.available_construction_robots, w.get_item_count("land-mine"))) end
local function takes(f) local r = f.prototype.resistances and f.prototype.resistances.explosion or {} local hit = (250 * (1 + F.get_ammo_damage_modifier("landmine")) - (r.decrease or 0)) * (1 - (r.percent or 0)) return math.ceil(f.max_health / hit) + 1 end
local function off(f) local d = 1e9 for _, q in pairs(P) do d = math.min(d, math.max(math.abs(f.position.x - q.x), math.abs(f.position.y - q.y))) end return d end
local L = {} for _, f in pairs(foes) do L[#L + 1] = {off(f), f, takes(f)} end table.sort(L, function(a, b) return a[1] < b[1] end)
local left, struck, wait = math.min(most, free * .8), 0, {}
for _, q in ipairs(L) do local f, each = q[2], q[3] if left < each then wait[#wait + 1] = f else local k, b = 0, f.bounding_box
  for r = 1, 3 do for a = 0, 15 do if k < each then local x, y = f.position.x + ((b.right_bottom.x - b.left_top.x) / 2 + r * .7) * math.cos(a * math.pi / 8 * 5), f.position.y + ((b.right_bottom.y - b.left_top.y) / 2 + r * .7) * math.sin(a * math.pi / 8 * 5) if put(math.floor(x) + .5, math.floor(y) + .5) then k = k + 1 end end end end
  left, struck = left - k, struck + 1 end end
for _, f in pairs(wait) do for _, e in pairs(s.find_entities_filtered{name = "entity-ghost", ghost_name = "land-mine", position = f.position, radius = 32}) do e.destroy() up = up + 1 end end
rcon.print(#foes .. " worms and nests in reach, " .. struck .. " struck with " .. n .. " mines by " .. free .. " builders, " .. up .. " taken up or called off")

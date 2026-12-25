-- The hourly look over the held ground, as a player at the map would: mines beside every nest and worm in any port's reach, and what was laid beside one that is gone taken up again if it lies outside the field (more than FIELD cells from every port): left there it is laid anew for ever, for the next nests' idlers.
-- ARGS [surface=PLANET] [each=4] [most=300] [field=38]
local kv, F = ARGS and ARGS.kv or {}, game.forces.player local s = game.surfaces[kv.surface or "nauvis"] local each, most, field = tonumber(kv.each or 4), tonumber(kv.most or 300), tonumber(kv.field or 38)
local P, seen, foes, n, up = {}, {}, {}, 0, 0
for _, p in pairs(s.find_entities_filtered{name = "roboport", force = F}) do P[#P + 1] = p.position end
local function put(x, y)
  if s.can_place_entity{name = "land-mine", position = {x, y}, force = F, build_check_type = defines.build_check_type.manual_ghost} and s.count_entities_filtered{name = "entity-ghost", position = {x, y}, radius = 1} == 0 and #s.find_logistic_networks_by_construction_area({x, y}, F) > 0 then
    s.create_entity{name = "entity-ghost", inner_name = "land-mine", position = {x, y}, force = F, expires = false} n = n + 1 return true end
end
for _, q in pairs(P) do for _, f in pairs(s.find_entities_filtered{type = {"turret", "unit-spawner"}, force = "enemy", area = {{q.x - 58, q.y - 58}, {q.x + 58, q.y + 58}}}) do
  local dx, dy = math.abs(f.position.x - q.x), math.abs(f.position.y - q.y) if not seen[f.unit_number] and dx <= 57 and dy <= 57 then seen[f.unit_number] = true foes[#foes + 1] = f end end end
local function by(p, r) for _, f in pairs(foes) do if (f.position.x - p.x) ^ 2 + (f.position.y - p.y) ^ 2 < r * r then return true end end end
local function inside(p) for _, q in pairs(P) do if math.abs(p.x - q.x) <= field and math.abs(p.y - q.y) <= field then return true end end end
if not kv.surface then
  for _, e in pairs(s.find_entities_filtered{name = "entity-ghost", ghost_name = "land-mine"}) do if not inside(e.position) and not by(e.position, 7) then e.destroy() up = up + 1 end end
  for _, e in pairs(s.find_entities_filtered{name = "land-mine", force = F}) do if not inside(e.position) and not by(e.position, 7) and not e.to_be_deconstructed() then e.order_deconstruction(F) up = up + 1 end end
end
for _, f in pairs(foes) do local k, b = 0, f.bounding_box
  for r = 1, 3 do for a = 0, 15 do if k < each and n < most then local x, y = f.position.x + ((b.right_bottom.x - b.left_top.x) / 2 + r * .7) * math.cos(a * math.pi / 8 * 5), f.position.y + ((b.right_bottom.y - b.left_top.y) / 2 + r * .7) * math.sin(a * math.pi / 8 * 5) if put(math.floor(x) + .5, math.floor(y) + .5) then k = k + 1 end end end end end
rcon.print(#foes .. " worms and nests in reach; " .. n .. " mines ordered, " .. up .. " outside the field taken up")

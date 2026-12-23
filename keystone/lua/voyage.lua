-- one line of JSON on a ship: where, how fast, what it holds, what is hurt. ARGS: surface
local s = game.surfaces[ARGS.words[1]]
if not (s and s.valid and s.platform and s.platform.hub) then rcon.print('{"lost":true,"tick":' .. game.tick .. '}') return end
local p, h = s.platform, s.platform.hub
local o = {tick = game.tick, d = p.distance, v = p.speed * 60, at = p.space_location and p.space_location.name, way = p.space_connection and p.space_connection.name,
  hub = h.health, hurt = 0, pieces = 0, hold = {}, tank = {}, near = {}, low = 0}
for _, i in pairs(h.get_inventory(defines.inventory.hub_main).get_contents()) do o.hold[i.name] = i.count end
for _, e in pairs(s.find_entities_filtered{force = "player"}) do
  if e.is_entity_with_health then o.pieces = o.pieces + 1 if e.get_health_ratio() < 1 then o.hurt = o.hurt + 1 end end
  if e.type == "ammo-turret" and e.get_inventory(defines.inventory.turret_ammo).get_item_count() < 3 then o.low = o.low + 1 end
  if e.type == "storage-tank" then for k, v in pairs(e.get_fluid_contents()) do o.tank[k] = math.floor((o.tank[k] or 0) + v) end end
end
for _, e in pairs(s.find_entities_filtered{type = "asteroid"}) do local k = e.name:match("^(%a+)") o.near[k] = (o.near[k] or 0) + 1 end
o.ghosts = #s.find_entities_filtered{type = "entity-ghost"}
rcon.print(helpers.table_to_json(o))

-- the bench only: every big and huge asteroid within 60 cells of the bow, by unit number: kind, place, health; and the bow railguns' energy, state
local s for _, p in pairs(game.forces.player.platforms) do s = p.surface end local o = {t = game.tick, v = s.platform.speed * 60, hub = s.platform.hub and s.platform.hub.health, a = {}, r = {}}
for _, e in pairs(s.find_entities_filtered{type = "asteroid", area = {{-60, -95}, {60, 60}}}) do if e.name:match("^[bh]") then o.a[#o.a + 1] = {e.unit_number, e.name:sub(1, 6), math.floor(e.position.x * 10) / 10, math.floor(e.position.y * 10) / 10, math.floor(e.health)} end end
for _, e in pairs(s.find_entities_filtered{name = "railgun-turret"}) do o.r[#o.r + 1] = {math.floor(e.position.x), math.floor(e.energy / 1e5) / 10, e.kills, e.shooting_target and e.shooting_target.unit_number or 0} end
rcon.print(helpers.table_to_json(o))

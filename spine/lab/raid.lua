-- Gleba, who is near the works and what stands: python -m fk game --file lab/raid.lua [X,Y RADIUS]
local x, y = (ARGS.words[1] or "-84,-300"):match("^(-?[%d.]+),(-?[%d.]+)$") x, y = tonumber(x), tonumber(y)
local s, r, n, o = game.surfaces.gleba, tonumber(ARGS.words[2] or 70), {}, {}
for _, e in pairs(s.find_entities_filtered{position = {x, y}, radius = r, force = "enemy", type = {"unit", "spider-unit", "unit-spawner"}}) do
  local d = math.sqrt((e.position.x - x) ^ 2 + (e.position.y - y) ^ 2)
  local k = n[e.name] or {0, 1e9} k[1] = k[1] + 1
  if d < k[2] then k[2], k[3] = d, e.position end n[e.name] = k
end
for k, v in pairs(n) do o[#o + 1] = string.format("%s %d nearest %.0f (%.0f,%.0f)", k, v[1], v[2], v[3].x, v[3].y) end
local t, a, l = 0, 0, 0
for _, e in pairs(s.find_entities_filtered{force = "player", type = "ammo-turret"}) do t = t + 1 a = a + e.get_inventory(1).get_item_count() end
local w = "gone" for _, e in pairs(s.find_entities_filtered{name = "spidertron"}) do w = string.format("%.0f,%.0f hp %.0f", e.position.x, e.position.y, e.health) end
rcon.print(string.format("%.0f s | guns %d rounds %d mines %d things %d | spider %s | %s", game.tick / 60, t, a, s.count_entities_filtered{force = "player", name = "land-mine"}, s.count_entities_filtered{force = "player"}, w, table.concat(o, "; ")))

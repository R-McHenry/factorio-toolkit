-- The worm nearest X,Y and the turrets round there: python -m fk game --file lab/fight.lua X,Y
local x, y = ARGS.words[1]:match("^(-?[%d.]+),(-?[%d.]+)$") x, y = tonumber(x), tonumber(y)
local s = game.surfaces.vulcanus
local best, bd
for _, t in ipairs(s.get_territories()) do for _, w in pairs(t.get_segmented_units()) do
  local b = w.get_body_nodes()[1] local d = math.sqrt((b.x - x) ^ 2 + (b.y - y) ^ 2)
  if not bd or d < bd then best, bd = w, d end end end
local n, r, hurt = 0, 0, 0
for _, e in pairs(s.find_entities_filtered{name = "gun-turret", position = {x, y}, radius = 30}) do
  n = n + 1 hurt = hurt + (e.get_health_ratio() < 1 and 1 or 0)
  r = r + e.get_inventory(defines.inventory.turret_ammo).get_item_count()
end
local b = best and best.get_body_nodes()[1]
local sp = s.find_entities_filtered{type = "spider-vehicle"}[1]
rcon.print(string.format("t %.1f s | worm %s at %s | turrets %d hurt %d rounds %d ghosts %d | spider %s", game.tick / 60, best and math.floor(best.health) or "-", b and math.floor(b.x) .. "," .. math.floor(b.y) or "-", n, hurt, r,
  s.count_entities_filtered{name = "entity-ghost", position = {x, y}, radius = 30}, sp and math.floor(sp.position.x) .. "," .. math.floor(sp.position.y) .. " " .. math.floor(100 * sp.get_health_ratio()) or "gone"))

-- Rounds ordered into every turret of a box, ghosts and standing ones, as a blueprint with its ammunition in it does:
-- a standing one is filled up when it is down to a third. ARGS surface=S X0,Y0,X1,Y1 ITEM=N
local kv, s = ARGS.kv, game.surfaces[ARGS.kv.surface or "nauvis"]
local x0, y0, x1, y1 = ARGS.words[1]:match("^(-?%d+),(-?%d+),(-?%d+),(-?%d+)$")
local area = {{tonumber(x0), tonumber(y0)}, {tonumber(x1) + 1, tonumber(y1) + 1}}
local item, count for k, v in pairs(kv) do if prototypes.item[k] then item, count = k, tonumber(v) end end
local function plan(inv, has) return {{id = {name = item}, items = {in_inventory = {{inventory = inv, stack = 0, count = count - (has or 0)}}}}} end
local g, t = 0, 0
for _, e in pairs(s.find_entities_filtered{area = area, name = "entity-ghost", ghost_type = {"ammo-turret"}}) do
  e.insert_plan = plan(defines.inventory.turret_ammo) g = g + 1
end
for _, e in pairs(s.find_entities_filtered{area = area, type = "ammo-turret", force = game.forces.player}) do
  local has = e.get_inventory(defines.inventory.turret_ammo).get_item_count()
  if has <= count / 3 and not s.find_entities_filtered{name = "item-request-proxy", position = e.position}[1] then
    s.create_entity{name = "item-request-proxy", position = e.position, force = e.force, target = e, modules = plan(defines.inventory.turret_ammo, has)} t = t + 1
  end
end
rcon.print(count .. " " .. item .. " ordered into " .. g .. " ghosts and " .. t .. " turrets")

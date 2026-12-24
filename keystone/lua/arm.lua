-- Rounds ordered into every turret of a box, ghosts and standing ones, as a blueprint with its ammunition in it does:
-- ARGS surface=S X0,Y0,X1,Y1 ITEM=N [below=M]     (standing turrets: only empty ones, or with below= those that hold fewer than M, up to N)
local kv, s = ARGS.kv, game.surfaces[ARGS.kv.surface or "nauvis"]
local x0, y0, x1, y1 = ARGS.words[1]:match("^(-?%d+),(-?%d+),(-?%d+),(-?%d+)$")
local area = {{tonumber(x0), tonumber(y0)}, {tonumber(x1) + 1, tonumber(y1) + 1}}
local item, count for k, v in pairs(kv) do if prototypes.item[k] then item, count = k, tonumber(v) end end
local function plan(inv) return {{id = {name = item}, items = {in_inventory = {{inventory = inv, stack = 0, count = count}}}}} end
local g, t = 0, 0
for _, e in pairs(s.find_entities_filtered{area = area, name = "entity-ghost", ghost_type = {"ammo-turret"}}) do
  e.insert_plan = plan(defines.inventory.turret_ammo) g = g + 1
end
for _, e in pairs(s.find_entities_filtered{area = area, type = "ammo-turret", force = game.forces.player}) do
  local held = e.get_inventory(defines.inventory.turret_ammo).get_item_count()
  if held < tonumber(kv.below or 1) and held < count and not s.find_entities_filtered{name = "item-request-proxy", position = e.position}[1] then
    s.create_entity{name = "item-request-proxy", position = e.position, force = e.force, target = e, modules = {{id = {name = item}, items = {in_inventory = {{inventory = defines.inventory.turret_ammo, stack = 0, count = count - held}}}}}} t = t + 1
  end
end
rcon.print(count .. " " .. item .. " ordered into " .. g .. " ghosts and " .. t .. " turrets")

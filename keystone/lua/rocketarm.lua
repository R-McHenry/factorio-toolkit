-- Rockets ordered into every rocket turret of a planet, standing ones and ghosts, as a blueprint with its ammunition in it does. ARGS surface=S rocket=N [below=M]: those that hold fewer than M, up to N
local s, N, M = game.surfaces[ARGS.kv.surface], tonumber(ARGS.kv.rocket), tonumber(ARGS.kv.below or 10) local g, t, inv = 0, 0, defines.inventory.turret_ammo
local function plan(n) return {{id = {name = "rocket"}, items = {in_inventory = {{inventory = inv, stack = 0, count = n}}}}} end
for _, e in pairs(s.find_entities_filtered{name = "entity-ghost", ghost_name = "rocket-turret"}) do e.insert_plan = plan(N) g = g + 1 end
for _, e in pairs(s.find_entities_filtered{name = "rocket-turret", force = game.forces.player}) do local has = e.get_inventory(inv).get_item_count()
  if has < M and not s.find_entities_filtered{name = "item-request-proxy", position = e.position}[1] then s.create_entity{name = "item-request-proxy", position = e.position, force = e.force, target = e, modules = plan(N - has)} t = t + 1 end end
rcon.print(N .. " rockets ordered into " .. g .. " ghosts and " .. t .. " turrets")

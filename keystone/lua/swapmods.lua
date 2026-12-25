-- Modules changed for others, as the upgrade planner's module row does it: robots take the old ones out and put the new ones in.   swapmods.lua MODULE [recipe=R] [name=ENTITY] [surface=nauvis]
-- Only machines of that recipe or name that are not already full of it, as many as the stock serves.
local kv, item = ARGS.kv, ARGS.words[1] local s, left, n, seen = game.surfaces[kv.surface or "nauvis"], 0, 0, 0
for _, w in pairs(game.forces.player.logistic_networks[s.name] or {}) do left = math.max(left, w.get_item_count(item)) end
for _, e in pairs(s.find_entities_filtered{force = "player", type = {"assembling-machine", "furnace", "rocket-silo", "lab"}, name = kv.name}) do
  local r = e.type ~= "lab" and e.get_recipe and e.get_recipe() local v = e.get_module_inventory()
  if v and #v > 0 and (not kv.recipe or r and r.name == kv.recipe) and v.get_item_count(item) < #v and not s.find_entities_filtered{name = "item-request-proxy", position = e.position}[1] then seen = seen + 1
    if left >= #v then local put, take = {}, {}
      for k = 1, #v do local at = {inventory = v.index, stack = k - 1, count = 1}
        if v[k].valid_for_read and v[k].name ~= item then take[#take + 1] = {id = {name = v[k].name}, items = {in_inventory = {at}}} end
        if not (v[k].valid_for_read and v[k].name == item) then put[#put + 1] = at end end
      s.create_entity{name = "item-request-proxy", position = e.position, force = e.force, target = e, modules = {{id = {name = item}, items = {in_inventory = put}}}, removal_plan = take} left = left - #v n = n + 1 end end end
rcon.print(item .. " ordered into " .. n .. " of " .. seen .. "; " .. left .. " left in stock")

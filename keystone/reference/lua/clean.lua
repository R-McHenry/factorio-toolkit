-- Modules ordered into machines that have none, the way the upgrade planner does it with "empty slot": ARGS MODULE ENTITY ENTITY ...   in that order, each kind nearest to home first, no more than lie in stock.
-- A machine with any module in it, or with one on its way, is left as it is.
local s, w = game.surfaces[ARGS.kv and ARGS.kv.surface or "nauvis"], ARGS.words local item, left, out = w[1], 0, {} w[#w + 1] = "foundry" w[#w + 1] = "electromagnetic-plant" w[#w + 1] = "biochamber" w[#w + 1] = "centrifuge"      -- the last ones always, so that the order in the plan stays as it is
for _, n in pairs(game.forces.player.logistic_networks[s.name] or {}) do left = math.max(left, n.get_item_count(item)) end
for _, p in pairs(s.find_entities_filtered{name = "item-request-proxy"}) do for _, r in pairs(p.item_requests) do if r.name == item then left = left - r.count end end end
for i = 2, #w do local L = s.find_entities_filtered{name = w[i], force = "player"} table.sort(L, function(a, b) return a.position.x ^ 2 + a.position.y ^ 2 < b.position.x ^ 2 + b.position.y ^ 2 end)
  for _, e in pairs(L) do local v, r = e.get_module_inventory(), e.type ~= "mining-drill" and e.type ~= "furnace" and e.get_recipe and e.get_recipe()
    local idle = e.type == "mining-drill" and e.status == defines.entity_status.no_minable_resources
    if v and #v > 0 and v.is_empty() and not idle and left >= #v and not s.find_entities_filtered{name = "item-request-proxy", position = e.position}[1] then local at = {}
      for k = 1, #v do at[k] = {inventory = v.index, stack = k - 1, count = 1} end
      s.create_entity{name = "item-request-proxy", position = e.position, force = e.force, target = e, modules = {{id = {name = item}, items = {in_inventory = at}}}} left = left - #v out[w[i]] = (out[w[i]] or 0) + 1 end end end
local r = {} for k, n in pairs(out) do r[#r + 1] = n .. " " .. k end rcon.print(item .. " ordered into " .. (#r == 0 and "nothing" or table.concat(r, ", ")) .. "; " .. left .. " left in stock")

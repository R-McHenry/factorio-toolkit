-- the bench only: the ship unloads (the hub emptied of the four goods, and what was there printed), so that it asks again
local hub for _, q in pairs(game.forces.player.platforms) do hub = q.hub end
local inv, o = hub.get_inventory(defines.inventory.hub_main), {}
for _, n in ipairs{"calcite", "metallurgic-science-pack", "foundry", "big-mining-drill"} do
  local k = inv.get_item_count(n) if k > 0 then inv.remove{name = n, count = k} end o[#o + 1] = n .. " " .. k end
rcon.print("hub unloaded: " .. table.concat(o, ", "))

-- every storage chest and what it holds: lab/stores.lua SURFACE
local s = game.surfaces[ARGS.words[1] or "nauvis"]
for _, e in pairs(s.find_entities_filtered{name = "storage-chest"}) do
  local inv, t = e.get_inventory(defines.inventory.chest), {}
  for _, i in pairs(inv.get_contents()) do t[#t + 1] = i.name .. " " .. i.count end
  rcon.print(math.floor(e.position.x) .. "," .. math.floor(e.position.y) .. (e.logistic_network and "" or " (no network)") .. " free " .. inv.count_empty_stacks() .. ": " .. table.concat(t, ", "))
end

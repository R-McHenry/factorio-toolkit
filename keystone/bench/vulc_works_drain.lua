-- the bench only: what a yard would fly away is taken out of the pack chest and the works' two chests, so nothing stands
-- full; the counts taken are printed
local s, o = game.planets.vulcanus.surface, {}
for _, p in pairs{{-65.5, 28.5}, {44.5, 108.5}, {43.5, 129.5}} do
  local c = s.find_entities_filtered{name = "passive-provider-chest", position = p, radius = 1}[1]
  local inv = c.get_inventory(defines.inventory.chest)
  for _, x in pairs(inv.get_contents()) do o[#o + 1] = x.name .. " " .. x.count end
  inv.clear() end
rcon.print("taken: " .. table.concat(o, ", "))

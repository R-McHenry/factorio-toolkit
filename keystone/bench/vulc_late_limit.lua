-- the limit button on the works' two chests
for _, p in pairs{{44.5, 108.5}, {43.5, 129.5}} do
  local c = game.planets.vulcanus.surface.find_entities_filtered{name = "passive-provider-chest", position = p, radius = 1}[1]
  if c then c.get_inventory(defines.inventory.chest).set_bar(2) rcon.print("limited " .. c.position.x .. "," .. c.position.y) else rcon.print("no chest at " .. p[1]) end
end

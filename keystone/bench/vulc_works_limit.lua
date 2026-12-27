-- what a hand at the screen does: the base's carbide chest limited to one stack, so the carbide the packs leave goes on
-- down its belt to the works
local c = game.planets.vulcanus.surface.find_entities_filtered{name = "passive-provider-chest", position = {-65.5, 8.5}, radius = 1}[1]
c.get_inventory(defines.inventory.chest).set_bar(2)
rcon.print("carbide chest limited; holds " .. c.get_item_count("tungsten-carbide"))

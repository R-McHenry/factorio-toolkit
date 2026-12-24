local n=0 for _,l in pairs(game.surfaces[1].find_entities_filtered{type="lab"}) do n=n+l.get_inventory(defines.inventory.lab_input).get_item_count("space-science-pack") end rcon.print("in labs "..n)

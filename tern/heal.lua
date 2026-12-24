for _,s in pairs(game.surfaces) do for _,v in pairs(s.find_entities_filtered{name="spidertron"}) do v.health=3000 end end rcon.print("healed")

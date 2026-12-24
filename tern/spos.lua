local e for _,s in pairs(game.surfaces) do for _,v in pairs(s.find_entities_filtered{name='spidertron'}) do e=v end end rcon.print(math.floor(e.position.x)..','..math.floor(e.position.y))

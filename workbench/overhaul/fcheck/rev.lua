local s=game.surfaces[1]; local n=0 for _,e in pairs(s.find_entities_filtered{name="entity-ghost"}) do e.revive() n=n+1 end rcon.print(n.." ghosts built")

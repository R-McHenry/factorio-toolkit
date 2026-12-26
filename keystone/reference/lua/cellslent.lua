-- the bench only: fuel cells for both reactors, where a rehearsal started before the plan carried enough
for _,e in pairs(game.surfaces.nauvis.find_entities_filtered{type="reactor"}) do e.insert{name="uranium-fuel-cell",count=10} end local c=game.surfaces.nauvis.find_entities_filtered{name="steel-chest",position={-2.5,-12.5}}[1] rcon.print("cells "..c.insert{name="uranium-fuel-cell",count=100})

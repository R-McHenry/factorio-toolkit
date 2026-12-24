-- bench only: ITEM N into the network's chest at 57,40
for _,e in pairs(game.surfaces.nauvis.find_entities_filtered{name='passive-provider-chest',position={57.5,40.5},radius=1}) do rcon.print(e.insert{name=ARGS.words[1],count=tonumber(ARGS.words[2])}) end

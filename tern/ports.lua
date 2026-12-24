local w=ARGS.words local x,y,r=tonumber(w[1]),tonumber(w[2]),tonumber(w[3])
for _,e in pairs(game.surfaces[1].find_entities_filtered{name='roboport',position={x,y},radius=r}) do rcon.print(math.floor(e.position.x)..','..math.floor(e.position.y)..' net '..(e.logistic_network and e.logistic_network.network_id or 0)) end
for _,e in pairs(game.surfaces[1].find_entities_filtered{name='entity-ghost',ghost_name='roboport',position={x,y},radius=r}) do rcon.print('GHOST '..math.floor(e.position.x)..','..math.floor(e.position.y)) end

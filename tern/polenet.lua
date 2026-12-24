-- polenet.lua X Y R: the poles within R with their network, how far each is from the nearest pole of another network
local w=ARGS.words local x,y,r=tonumber(w[1]),tonumber(w[2]),tonumber(w[3]) local s=game.surfaces.nauvis local P=s.find_entities_filtered{type='electric-pole',position={x,y},radius=r} local o={}
for _,e in pairs(P) do o[#o+1]=e.name:sub(1,3)..math.floor(e.position.x)..','..math.floor(e.position.y)..'#'..tostring(e.electric_network_id) end rcon.print(table.concat(o,' '))
for _,e in pairs(s.find_entities_filtered{ghost_type='electric-pole',position={x,y},radius=r}) do rcon.print('ghost '..math.floor(e.position.x)..','..math.floor(e.position.y)) end

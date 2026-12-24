-- what stands within R of X,Y (entities, ghosts, cliffs, trees) and the tile
local w=ARGS.words local x,y,r=tonumber(w[1]),tonumber(w[2]),tonumber(w[3] or 1) local s=game.surfaces.nauvis local o={}
for _,e in pairs(s.find_entities_filtered{area={{x-r,y-r},{x+1+r,y+1+r}}}) do o[#o+1]=(e.name=='entity-ghost' and 'G:'..e.ghost_name or e.name)..'@'..math.floor(e.position.x)..','..math.floor(e.position.y)..(e.force.name=='player' and '' or '('..e.force.name..')') end
rcon.print(s.get_tile(x,y).name..' | '..table.concat(o,' '))

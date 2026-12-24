-- which chunks exist (o) and which are charted (#), 64 tiles a letter, with patches' letters
local s=game.surfaces[1] local f=game.forces.player local g={} local x0,y0,x1,y1=99,99,-99,-99
for c in s.get_chunks() do if s.is_chunk_generated(c) then local X,Y=math.floor(c.x/2),math.floor(c.y/2) local k=X..','..Y local v=f.is_chunk_charted(s,c) and '#' or 'o' if g[k]~='#' then g[k]=v end x0=math.min(x0,X) x1=math.max(x1,X) y0=math.min(y0,Y) y1=math.max(y1,Y) end end
for _,e in pairs(s.find_entities_filtered{type='resource'}) do local k=math.floor(e.position.x/64)..','..math.floor(e.position.y/64) g[k]=({['copper-ore']='C',['iron-ore']='I',coal='K',stone='S',['crude-oil']='O',['uranium-ore']='U'})[e.name] or '?' end
g['0,0']='@' rcon.print('x from '..x0*64 ..' y from '..y0*64)
for y=y0,y1 do local r={} for x=x0,x1 do r[#r+1]=g[x..','..y] or ' ' end rcon.print(string.format('%5d ',y*64)..table.concat(r)) end

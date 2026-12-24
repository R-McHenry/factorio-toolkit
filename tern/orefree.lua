-- per 5x5 box, ore tiles of ARGS.words[1] not under a drill's own field, and how many drills stand on it
local n=ARGS.words[1] local s=game.surfaces.nauvis local x0,y0,x1,y1=tonumber(ARGS.words[2]),tonumber(ARGS.words[3]),tonumber(ARGS.words[4]),tonumber(ARGS.words[5])
local cov={} local dr=0
for _,d in pairs(s.find_entities_filtered{name='electric-mining-drill',area={{x0-3,y0-3},{x1+3,y1+3}}}) do dr=dr+1 for i=-2,2 do for j=-2,2 do cov[(math.floor(d.position.x)+i)..','..(math.floor(d.position.y)+j)]=true end end end
local g={} local tot,free,amt=0,0,0
for _,r in pairs(s.find_entities_filtered{name=n,area={{x0,y0},{x1,y1}}}) do local x,y=math.floor(r.position.x),math.floor(r.position.y) tot=tot+1 amt=amt+r.amount g[x..','..y]=cov[x..','..y] and 'o' or 'F' if not cov[x..','..y] then free=free+1 end end
rcon.print(n..' tiles '..tot..' not under a drill '..free..' ore '..amt..' drills '..dr)
for y=y0,y1 do local r='' for x=x0,x1 do r=r..(g[x..','..y] or '.') end rcon.print(string.format('%4d ',y)..r) end

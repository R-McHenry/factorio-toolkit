-- the ground of an area as run-length rows, one char a tile: ~ water, ^ cliff, t tree, r rock, i c s o u a ores, . ground
local a=ARGS.words local x0,y0,x1,y1=tonumber(a[1]),tonumber(a[2]),tonumber(a[3]),tonumber(a[4])
local s=game.surfaces.nauvis local m={}
local function put(e,c) local b=e.bounding_box for x=math.floor(b.left_top.x+0.1),math.ceil(b.right_bottom.x-0.1)-1 do for y=math.floor(b.left_top.y+0.1),math.ceil(b.right_bottom.y-0.1)-1 do m[y]=m[y] or {} m[y][x]=c end end end
local area={{x0,y0},{x1+1,y1+1}}
for _,t in pairs(s.find_tiles_filtered{area=area,collision_mask="water_tile"}) do m[t.position.y]=m[t.position.y] or {} m[t.position.y][t.position.x]="~" end
for _,e in pairs(s.find_entities_filtered{area=area,type="tree"}) do put(e,"t") end
for _,e in pairs(s.find_entities_filtered{area=area,type="simple-entity"}) do put(e,"r") end
local L={["iron-ore"]="i",["copper-ore"]="c",stone="s",coal="o",["uranium-ore"]="u",["crude-oil"]="a"}
for _,e in pairs(s.find_entities_filtered{area=area,type="resource"}) do put(e,L[e.name] or "x") end
for _,e in pairs(s.find_entities_filtered{area=area,type="cliff"}) do put(e,"^") end
for _,e in pairs(s.find_entities_filtered{area=area,force="enemy"}) do put(e,"E") end
local out={}
for y=y0,y1 do local r=m[y] or {} local l={} local last,n=nil,0
 for x=x0,x1 do local c=r[x] or "." if c==last then n=n+1 else if last then l[#l+1]=n..last end last=c n=1 end end l[#l+1]=n..last out[#out+1]=table.concat(l) end
helpers.write_file("ground.txt",table.concat(out,"\n"),false)
rcon.print("wrote")

-- ter.lua X0 Y0 X1 Y1 STEP: terrain picture, one character a STEP-square: ~ water, ^ cliff, T trees, o resource
local a=ARGS.words; local x0,y0,x1,y1,k=tonumber(a[1]),tonumber(a[2]),tonumber(a[3]),tonumber(a[4]),tonumber(a[5])
local s=game.surfaces[1]; local out={}
for y=y0,y1,k do local r=string.format("%5d ",y) for x=x0,x1,k do local b={{x,y},{x+k,y+k}}
 local c="." if s.count_entities_filtered{area=b,type="tree"}>0 then c="t" end
 if s.count_entities_filtered{area=b,type="simple-entity"}>0 then c="r" end
 if s.count_entities_filtered{area=b,type="resource"}>0 then c="o" end
 if s.count_entities_filtered{area=b,type="cliff"}>0 then c="^" end
 if s.count_tiles_filtered{area=b,collision_mask="water_tile"}>0 then c="~" end
 r=r..c end out[#out+1]=r end
rcon.print(table.concat(out,"\n"))

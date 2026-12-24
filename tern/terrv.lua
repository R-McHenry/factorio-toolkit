local s=game.surfaces.vulcanus
local o={}
for _,t in pairs(s.get_territories()) do local c=t.get_chunks() local x0,y0,x1,y1=1e9,1e9,-1e9,-1e9
 for _,p in pairs(c) do x0=math.min(x0,p.x*32) y0=math.min(y0,p.y*32) x1=math.max(x1,p.x*32+32) y1=math.max(y1,p.y*32+32) end
 local u=t.get_segmented_units() local n={} for _,q in pairs(u) do n[#n+1]=(function() local r=q.prototype.name.." hp"..math.floor(q.health) local ok,b=pcall(function() local seg=q.segments[1] return " at "..math.floor(seg.position.x)..","..math.floor(seg.position.y).." segs "..#q.segments end) return r..tostring(b) end)() end
 o[#o+1]=#c.." chunks "..x0..","..y0..".."..x1..","..y1.." "..table.concat(n,";") end
table.sort(o) rcon.print(table.concat(o,"\n"):sub(1,3000))
local g={} for y=-320,256,32 do local r=string.format("%5d ",y) for x=-256,384,32 do local t=s.get_territory_for_chunk({x/32,y/32}) r=r..(t and "D" or ".") end g[#g+1]=r end rcon.print(table.concat(g,"\n"))
for _,n in pairs{"small-demolisher","medium-demolisher"} do local p=prototypes.entity[n] rcon.print(n.." "..serpent.line({p.get_max_health and p.get_max_health(), p.resistances}):sub(1,900)) end

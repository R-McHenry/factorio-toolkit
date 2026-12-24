local s=game.surfaces[1]; local out={}
local rs=s.find_entities_filtered{type="resource"}
local seen={}
local function key(e) return e.name..":"..math.floor(e.position.x)..":"..math.floor(e.position.y) end
local grid={}
for _,e in pairs(rs) do grid[key(e)]=e end
for k,e in pairs(grid) do if not seen[k] then
 local st={e}; seen[k]=true; local n,a,x0,y0,x1,y1=0,0,1e9,1e9,-1e9,-1e9
 while #st>0 do local c=table.remove(st); n=n+1;a=a+c.amount
  local x,y=math.floor(c.position.x),math.floor(c.position.y)
  x0=math.min(x0,x);y0=math.min(y0,y);x1=math.max(x1,x);y1=math.max(y1,y)
  local r=(c.name=="crude-oil") and 12 or 2
  for dx=-r,r do for dy=-r,r do local kk=c.name..":"..(x+dx)..":"..(y+dy); if grid[kk] and not seen[kk] then seen[kk]=true; st[#st+1]=grid[kk] end end end
 end
 out[#out+1]=string.format("%s n=%d amt=%dk box %d,%d..%d,%d",e.name,n,a/1000,x0,y0,x1,y1)
end end
table.sort(out)
local en={}
for _,e in pairs(s.find_entities_filtered{type={"unit-spawner","turret"},force="enemy"}) do local k=math.floor(e.position.x/32)*32 ..","..math.floor(e.position.y/32)*32; en[k]=(en[k] or 0)+1 end local e2={} for k,v in pairs(en) do e2[#e2+1]=k.."x"..v end en=e2
rcon.print(table.concat(out,"\n").."\nenemies "..#en.."\n"..table.concat(en,"; "))

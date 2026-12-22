-- resource patches (joined within 6 tiles by an 8-tile grid), as "name x0,y0,x1,y1 cells amount". ARGS: surface
local s=game.surfaces[ARGS and ARGS.words[1] or "nauvis"] local G=8 local g={}
for _,e in pairs(s.find_entities_filtered{type="resource"}) do
  local k=e.name g[k]=g[k] or {} local cx,cy=math.floor(e.position.x/G),math.floor(e.position.y/G)
  local kk=cx..","..cy local c=g[k][kk] if not c then c={cx=cx,cy=cy,n=0,a=0,x0=1e9,y0=1e9,x1=-1e9,y1=-1e9} g[k][kk]=c end
  c.n=c.n+1 c.a=c.a+e.amount c.x0=math.min(c.x0,e.position.x) c.x1=math.max(c.x1,e.position.x) c.y0=math.min(c.y0,e.position.y) c.y1=math.max(c.y1,e.position.y)
end
local out={}
for name,cells in pairs(g) do for kk,c in pairs(cells) do if not c.seen then
  local st={c} c.seen=true local p={n=0,a=0,x0=1e9,y0=1e9,x1=-1e9,y1=-1e9}
  while #st>0 do local q=table.remove(st) p.n=p.n+q.n p.a=p.a+q.a p.x0=math.min(p.x0,q.x0) p.x1=math.max(p.x1,q.x1) p.y0=math.min(p.y0,q.y0) p.y1=math.max(p.y1,q.y1)
    local R=((name=="crude-oil" or name:find("geyser") or name:find("vent"))) and 3 or 1
    for dx=-R,R do for dy=-R,R do local w=cells[(q.cx+dx)..","..(q.cy+dy)] if w and not w.seen then w.seen=true st[#st+1]=w end end end end
  local mx,my=(p.x0+p.x1)/2,(p.y0+p.y1)/2
  out[#out+1]={math.sqrt(mx*mx+my*my),string.format("%-12s %d,%d,%d,%d cells %d amount %dk",name,p.x0,p.y0,p.x1,p.y1,p.n,p.a/1000)}
end end end
table.sort(out,function(a,b) return a[1]<b[1] end)
for _,o in ipairs(out) do rcon.print(o[2]) end

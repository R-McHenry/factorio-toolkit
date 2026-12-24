-- every ore patch of the generated ground, by 32-tile cells joined: what, thousands, box
local s=game.surfaces.nauvis local cell={} 
for _,e in pairs(s.find_entities_filtered{type='resource'}) do local k=math.floor(e.position.x/32)..','..math.floor(e.position.y/32) local c=cell[e.name..'|'..k] if not c then c={n=e.name,x=math.floor(e.position.x/32),y=math.floor(e.position.y/32),a=0,t=0,x0=1e9,y0=1e9,x1=-1e9,y1=-1e9} cell[e.name..'|'..k]=c end c.a=c.a+e.amount c.t=c.t+1 c.x0=math.min(c.x0,e.position.x) c.x1=math.max(c.x1,e.position.x) c.y0=math.min(c.y0,e.position.y) c.y1=math.max(c.y1,e.position.y) end
local seen={} local out={}
for k,c in pairs(cell) do if not seen[k] then seen[k]=true local st={c} local g={n=c.n,a=0,t=0,x0=1e9,y0=1e9,x1=-1e9,y1=-1e9} while #st>0 do local q=table.remove(st) g.a=g.a+q.a g.t=g.t+q.t g.x0=math.min(g.x0,q.x0) g.x1=math.max(g.x1,q.x1) g.y0=math.min(g.y0,q.y0) g.y1=math.max(g.y1,q.y1) for dx=-1,1 do for dy=-1,1 do local kk=c.n..'|'..(q.x+dx)..','..(q.y+dy) if cell[kk] and not seen[kk] then seen[kk]=true st[#st+1]=cell[kk] end end end end out[#out+1]=g end end
table.sort(out,function(a,b) if a.n~=b.n then return a.n<b.n end return (a.x0+a.x1)^2+(a.y0+a.y1)^2<(b.x0+b.x1)^2+(b.y0+b.y1)^2 end)
for _,g in ipairs(out) do rcon.print(string.format('%s %dk %d tiles  %d,%d .. %d,%d  dist %d',g.n,g.a/1000,g.t,g.x0,g.y0,g.x1,g.y1,(((g.x0+g.x1)/2)^2+((g.y0+g.y1)/2)^2)^.5)) end
rcon.print('nests '..s.count_entities_filtered{type='unit-spawner'})

-- the ground's ore by patches of a charted map: middle, box, ore left, drills on it
local s=game.surfaces[1] local want=ARGS.words[1] local seen={} local all=s.find_entities_filtered{name=want}
local at={} for _,e in pairs(all) do at[math.floor(e.position.x)..','..math.floor(e.position.y)]=e end
for k,e in pairs(at) do if not seen[k] then local st={k} seen[k]=true local n,a,x0,y0,x1,y1=0,0,1e9,1e9,-1e9,-1e9 while #st>0 do local q=table.remove(st) local o=at[q] n=n+1 a=a+o.amount local x,y=math.floor(o.position.x),math.floor(o.position.y) x0=math.min(x0,x) x1=math.max(x1,x) y0=math.min(y0,y) y1=math.max(y1,y) for dx=-2,2 do for dy=-2,2 do local p=(x+dx)..','..(y+dy) if at[p] and not seen[p] then seen[p]=true st[#st+1]=p end end end end
local d=s.count_entities_filtered{type='mining-drill',area={{x0,y0},{x1+1,y1+1}}} rcon.print(want..' '..x0..','..y0..' to '..x1..','..y1..' tiles '..n..' ore '..math.floor(a/1000)..'k drills '..d) end end

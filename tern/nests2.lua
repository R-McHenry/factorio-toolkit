local s=game.surfaces[1]
for x=-14,17 do for y=-17,15 do s.request_to_generate_chunks({x*32+16,y*32+16},0) end end s.force_generate_chunk_requests()
local g={} for _,e in pairs(s.find_entities_filtered{force='enemy',type={'unit-spawner','turret'}}) do local k=math.floor(e.position.x/48)..','..math.floor(e.position.y/48) local q=g[k] or {n=0,w=0,x=0,y=0} if e.type=='turret' then q.w=q.w+1 else q.n=q.n+1 end q.x=q.x+e.position.x q.y=q.y+e.position.y g[k]=q end
local o={} for _,q in pairs(g) do local n=q.n+q.w local x,y=q.x/n,q.y/n o[#o+1]={math.sqrt((x-40)^2+(y-10)^2),string.format('(%d,%d) nests %d worms %d',x,y,q.n,q.w)} end table.sort(o,function(a,b) return a[1]<b[1] end)
for i=1,math.min(#o,70) do rcon.print(math.floor(o[i][1])..' '..o[i][2]) end

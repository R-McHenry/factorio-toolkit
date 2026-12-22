-- enemy bases: spawners and worms grouped on a 40-tile grid, nearest first
local s=game.surfaces.nauvis local g={}
for _,e in pairs(s.find_entities_filtered{force='enemy',type={'unit-spawner','turret'}}) do
 local k=math.floor(e.position.x/40)..','..math.floor(e.position.y/40) local q=g[k] or {n=0,w=0,x=0,y=0}
 if e.type=='turret' then q.w=q.w+1 else q.n=q.n+1 end q.x=q.x+e.position.x q.y=q.y+e.position.y g[k]=q end
local o={} for _,q in pairs(g) do local n=q.n+q.w local x,y=q.x/n,q.y/n o[#o+1]={math.sqrt(x*x+y*y),string.format('(%d,%d) nests %d worms %d',x,y,q.n,q.w)} end
table.sort(o,function(a,b) return a[1]<b[1] end)
for i=1,math.min(#o,tonumber(ARGS.words[1] or 40)) do rcon.print(math.floor(o[i][1])..' '..o[i][2]) end

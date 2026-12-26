-- reading: every enemy thing within R of X,Y, nearest first. ARGS X,Y [R]
local x,y=ARGS.words[1]:match("(-?%d+),(-?%d+)") x,y=tonumber(x),tonumber(y) local r=tonumber(ARGS.words[2] or 60) local t={}
for _,e in pairs(game.surfaces.nauvis.find_entities_filtered{force="enemy",position={x,y},radius=r}) do t[#t+1]={math.sqrt((e.position.x-x)^2+(e.position.y-y)^2),e.name.." "..math.floor(e.position.x)..","..math.floor(e.position.y)} end
table.sort(t,function(a,b) return a[1]<b[1] end) local o={} for i=1,math.min(#t,30) do o[#o+1]=string.format("%d %s",t[i][1],t[i][2]) end rcon.print(#t.." within "..r..": "..table.concat(o,"; "))

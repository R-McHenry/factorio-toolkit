-- the bench only: turrets for free on a planet, round what stands. ARGS SURFACE NAME AMMO=N X,Y ...   one at each place, nearest spot that is free
local s=game.surfaces[ARGS.words[1]] local name=ARGS.words[2] local n=0
for i=3,#ARGS.words do local x,y=ARGS.words[i]:match("(-?%d+),(-?%d+)") local p=s.find_non_colliding_position(name,{tonumber(x),tonumber(y)},12,1) local e=p and s.create_entity{name=name,position=p,force="player"} if e then n=n+1 for a,c in pairs(ARGS.kv) do e.insert{name=a,count=tonumber(c)} end end end rcon.print(n.." "..name)

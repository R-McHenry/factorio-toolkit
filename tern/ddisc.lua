-- BENCH ONLY: a disc of mines of radius R (words[1]) at 1-tile pitch, D (words[2]) tiles from the demolisher's head, a chest in it
local s=game.surfaces.vulcanus local R,D=tonumber(ARGS.words[1]),tonumber(ARGS.words[2])
local best,ter for _,t in pairs(s.get_territories()) do for _,q in pairs(t.get_segmented_units()) do local p=q.segments[1].position if math.abs(p.x)<120 and p.y>-260 and p.y<-100 then best=q ter=t end end end
local p=best.segments[1].position local c
for a=0,15 do local q={x=p.x+D*math.cos(a*0.3927),y=p.y+D*math.sin(a*0.3927)} local t=s.get_territory_for_chunk{math.floor(q.x/32),math.floor(q.y/32)} if t and t==ter then
 local n=0 for x=-R,R do for y=-R,R do if x*x+y*y<=R*R and s.can_place_entity{name="land-mine",position={q.x+x,q.y+y},force="player"} then n=n+1 end end end if not c or n>c.n then c={x=q.x,y=q.y,n=n} end end end
for x=-R,R do for y=-R,R do if x*x+y*y<=R*R and s.can_place_entity{name="land-mine",position={c.x+x,c.y+y},force="player"} then s.create_entity{name="land-mine",position={c.x+x,c.y+y},force="player"} end end end
rcon.print("disc "..c.n.." at "..math.floor(c.x)..","..math.floor(c.y).." head "..math.floor(p.x)..","..math.floor(p.y))

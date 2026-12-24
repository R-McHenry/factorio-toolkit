-- BENCH ONLY: a block of mines (pitch 1) W wide and L long starting D ahead of the demolisher's head, along its heading
local s=game.surfaces.vulcanus local W,L,D=tonumber(ARGS.words[1]),tonumber(ARGS.words[2]),tonumber(ARGS.words[3])
local best for _,t in pairs(s.get_territories()) do for _,q in pairs(t.get_segmented_units()) do local p=q.segments[1].position if math.abs(p.x)<120 and p.y>-260 and p.y<-100 then best=q end end end
local a,b=best.segments[1].position,best.segments[4].position local dx,dy=a.x-b.x,a.y-b.y local l=math.sqrt(dx*dx+dy*dy) dx,dy=dx/l,dy/l local n=0
for i=0,L-1 do for j=-W/2,W/2 do local q={a.x+dx*(D+i)-dy*j,a.y+dy*(D+i)+dx*j} if s.can_place_entity{name="land-mine",position=q,force="player"} then if s.create_entity{name="land-mine",position=q,force="player"} then n=n+1 end end end end
rcon.print("block "..n.." seg gap "..string.format("%.2f",l/3).." hp "..math.floor(best.health))

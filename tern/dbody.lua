-- BENCH ONLY: N mines (words[1]) under the body of the demolisher near the tungsten, segments from words[2]
local s=game.surfaces.vulcanus local n=tonumber(ARGS.words[1]) local a=tonumber(ARGS.words[2] or "1") local b=tonumber(ARGS.words[3] or "42")
local best for _,t in pairs(s.get_territories()) do for _,q in pairs(t.get_segmented_units()) do local p=q.segments[1].position if math.abs(p.x)<120 and p.y>-260 and p.y<-100 then best=q end end end
if not best then rcon.print("DEAD") return end
local k=0 for r=1,8 do for i=a,b do if k<n then local p=best.segments[i].position local ang=r*2.4+i local q={p.x+0.8*r^0.5*math.cos(ang),p.y+0.8*r^0.5*math.sin(ang)} local ok=s.can_place_entity{name="land-mine",position=q,force="player"} if ok and s.create_entity{name="land-mine",position=q,force="player"} then k=k+1 end end end end
rcon.print("hp "..math.floor(best.health).." set "..k)

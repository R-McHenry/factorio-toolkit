-- BENCH ONLY: N mines around the small demolisher near (-22,-184), armed, and its health after
local s=game.surfaces.vulcanus local n=tonumber(ARGS.words[1] or "0")
local best for _,t in pairs(s.get_territories()) do for _,q in pairs(t.get_segmented_units()) do local p=q.segments[1].position if math.abs(p.x)<120 and p.y>-240 and p.y<-100 then best=q end end end
if not best then rcon.print("none left there") return end
local p=best.segments[1].position
rcon.print(best.prototype.name.." hp "..math.floor(best.health).." at "..math.floor(p.x)..","..math.floor(p.y).." mines "..#s.find_entities_filtered{name="land-mine"})
if n>0 then local k=0 local r=0 for i=1,n*3 do local a=i*2.4 local d=6+2.2*math.sqrt(i) local q={p.x+d*math.cos(a),p.y+d*math.sin(a)} if s.can_place_entity{name="land-mine",position=q,force="player"} then local m=s.create_entity{name="land-mine",position=q,force="player"} if m then k=k+1 end end if k>=n then break end end rcon.print("set "..k) end

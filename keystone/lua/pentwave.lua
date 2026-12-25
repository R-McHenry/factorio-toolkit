-- the bench only: a wave on Gleba. ARGS X,Y (where it starts) TX,TY (what it walks to) NAME=N ...
local s=game.surfaces.gleba local function xy(w) local a,b=w:match("(-?%d+),(-?%d+)") return tonumber(a),tonumber(b) end local x,y=xy(ARGS.words[1]) local tx,ty=xy(ARGS.words[2]) local n=0
local g=s.create_unit_group{position={x,y},force="enemy"} for k,c in pairs(ARGS.kv) do for i=1,tonumber(c) do local p=s.find_non_colliding_position(k,{x,y},40,2) local e=p and s.create_entity{name=k,position=p,force="enemy"} if e then g.add_member(e) n=n+1 end end end
g.set_command{type=defines.command.attack_area,destination={tx,ty},radius=40,distraction=defines.distraction.by_anything} g.start_moving() rcon.print(n.." walk")

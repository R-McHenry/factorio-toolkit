for _,s in pairs(game.surfaces) do if s.name:find("#") or s.name=="probe" then game.delete_surface(s) end end
local s=game.surfaces["extract"] or game.create_surface("extract",{width=1200,height=1200}); s.generate_with_lab_tiles=true
s.request_to_generate_chunks({0,0},14); s.force_generate_chunk_requests()
local rnd=game.create_random_generator(5); local out={}; local seen={}
local function rel(l,b) return string.format("%g,%g,%d",l.position.x-b.position.x,l.position.y-b.position.y,l.direction) end
for w=1,60 do
  local r=s.create_entity{name="straight-rail",position={2*rnd(-250,250)+1,2*rnd(-250,250)+1},direction=rnd(0,1)*4,force="player"}
  if r then local e=r.get_rail_end(defines.rail_direction.front)
    for i=1,30 do
      local b=e.location; local k=b.direction.." "..e.rail.name
      local alt=e.alternative_out_signal_location; local alti=e.alternative_in_signal_location
      local line="END "..k.." out "..rel(e.out_signal_location,b).." in "..rel(e.in_signal_location,b).." aout "..(alt and rel(alt,b) or "-").." ain "..(alti and rel(alti,b) or "-")
      if not seen[line] then seen[line]=true; out[#out+1]=line end
      local ex={}
      for _,x in pairs(e.get_rail_extensions("rail")) do if x.goal.rail_layer==b.rail_layer and x.name~="rail-ramp" then
        local t=(x.goal.direction-b.direction)%16; ex[#ex+1]={x=x,t=t}
        local l=string.format("EXT %d %d %s %g,%g,%d %s",b.direction,t,x.name,x.position.x-b.position.x,x.position.y-b.position.y,x.direction,rel(x.goal,b))
        if not seen[l] then seen[l]=true; out[#out+1]=l end end end
      local p=ex[rnd(1,#ex)]
      local ent=s.create_entity{name=p.x.name,position=p.x.position,direction=p.x.direction,force="player"}
      if not ent or not e.move_forward(defines.rail_connection_direction[p.t==0 and "straight" or p.t==15 and "left" or "right"]) then break end
    end end end
table.sort(out); rcon.print(table.concat(out,"\n"))

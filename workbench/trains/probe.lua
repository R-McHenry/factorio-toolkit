local s=game.create_surface("probe",{width=600,height=400}); s.generate_with_lab_tiles=true
s.request_to_generate_chunks({0,0},8); s.force_generate_chunk_requests()
local out={}
local r=s.create_entity{name="straight-rail",position={1,1},direction=defines.direction.north,force="player"}
for _,d in pairs{"front","back"} do local e=r.get_rail_end(defines.rail_direction[d]); out[#out+1]=d.." loc "..serpent.line(e.location).." out "..serpent.line(e.out_signal_location).." in "..serpent.line(e.in_signal_location)
 for _,x in pairs(e.get_rail_extensions("rail")) do out[#out+1]="  "..x.name.." "..serpent.line(x.position).." dir "..x.direction.." goal "..serpent.line(x.goal) end end
-- quarter turn to the left from the back (south) end
local e=r.get_rail_end(defines.rail_direction.back)
for i=1,4 do for _,x in pairs(e.get_rail_extensions("rail")) do if (x.goal.direction-e.location.direction)%16==15 and not x.name:find("elevated") and not x.name:find("ramp") then
  s.create_entity{name=x.name,position=x.position,direction=x.direction,force="player"}; e.move_forward(defines.rail_connection_direction.left); out[#out+1]="turn "..i.." "..x.name.." now "..serpent.line(e.location); break end end end
rcon.print(table.concat(out,"\n"))

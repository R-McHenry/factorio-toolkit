local N={} for k,v in pairs(defines.train_state) do N[v]=k end; local o={}
for _,s in pairs(game.surfaces) do if s.name:find("#") then local T,V,P=0,0,1
 for _,e in pairs(s.find_entities_filtered{type={"arithmetic-combinator","decider-combinator"}}) do if e.status~=defines.entity_status.working then P=0 end
  local n=e.get_circuit_network(defines.wire_connector_id.combinator_output_red); if n and e.type=="arithmetic-combinator" then T=math.max(T,n.get_signal{type="virtual",name="signal-T"}); V=math.max(V,n.get_signal{type="virtual",name="signal-V"}) end end
 local ts=game.train_manager.get_trains{surface=s.name}; table.sort(ts,function(a,b) return a.id<b.id end); local r={}
 for _,t in ipairs(ts) do local c=t.carriages[1].position; r[#r+1]=string.format("%s,%.0f,%.1f,%.1f",N[t.state],t.path_end_stop and t.path_end_stop.position.x or 0,c.x,c.y) end
 o[#o+1]=s.name.."|"..T.."|"..V.."|"..P.."|"..table.concat(r,";") end end rcon.print(table.concat(o,"\n"))
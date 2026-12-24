local s=game.surfaces.aquilo
local p=s.find_entities_filtered{type="electric-pole",force="player"}
local st=p[1].electric_network_statistics
local a,b={},{}
for k,v in pairs(st.input_counts) do local f=st.get_flow_count{name=k,category="input",precision_index=defines.flow_precision_index.one_minute}*60/1e6 if f>0.05 then a[#a+1]=string.format("%s %.2f",k,f) end end
for k,v in pairs(st.output_counts) do local f=st.get_flow_count{name=k,category="output",precision_index=defines.flow_precision_index.one_minute}*60/1e6 if f>0.05 then b[#b+1]=string.format("%s %.2f",k,f) end end
rcon.print("eats MW "..table.concat(a,", ")) rcon.print("gives MW "..table.concat(b,", "))
for _,t in pairs(s.find_entities_filtered{name={"steam-turbine","heat-exchanger","heating-tower"}}) do local c="" for k,v in pairs(t.get_fluid_contents()) do c=c..k.."="..math.floor(v).." " end local q for n,v in pairs(defines.entity_status) do if v==t.status then q=n end end rcon.print(t.name.." "..t.position.x..","..t.position.y.." "..q.." "..c..(t.temperature and " T"..math.floor(t.temperature) or "").." fuel "..t.get_item_count("solid-fuel").."/"..t.get_item_count("rocket-fuel")) end

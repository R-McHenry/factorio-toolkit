local f=game.forces.player; local s=game.surfaces[1]; local st=f.get_item_production_statistics(s); local o={} 
for _,n in pairs{"iron-ore","iron-plate","copper-plate","steel-plate","coal","electronic-circuit","iron-gear-wheel","transport-belt","inserter","automation-science-pack","logistic-science-pack","chemical-science-pack","advanced-circuit","plastic-bar","sulfur","battery","processing-unit","construction-robot","land-mine","pipe"} do 
 local a=st.get_input_count(n); if a>0 then o[#o+1]=n.." "..math.floor(st.get_flow_count{name=n,category="input",precision_index=defines.flow_precision_index.one_minute}).."/min (-"..math.floor(st.get_flow_count{name=n,category="output",precision_index=defines.flow_precision_index.one_minute})..") "..a end end 
o[#o+1]=tostring(f.current_research and f.current_research.name).." "..math.floor(f.research_progress*100).."%" 
local n,w=0,{} for _,l in pairs(s.find_entities_filtered{name="lab"}) do n=n+1 for k,v in pairs(defines.entity_status) do if v==l.status then w[k]=(w[k] or 0)+1 end end end o[#o+1]="labs "..n.." "..serpent.line(w)
for _,t in pairs{"stone-furnace","electric-mining-drill"} do w={} for _,l in pairs(s.find_entities_filtered{name=t}) do for k,v in pairs(defines.entity_status) do if v==l.status then w[k]=(w[k] or 0)+1 end end end o[#o+1]=t.." "..serpent.line(w) end
rcon.print(table.concat(o,"\n"))

-- the bench only: the chains' counters; "feed" keeps the collectors full, "drain" empties magazines and the
-- thrusters' pipes so that each chain runs as fast as it can. ARGS: surface [feed] [drain]
local s=game.surfaces[ARGS.words[1]]
local F=game.forces.player local p=s.platform
local feed,drain=false,false
for i=2,#ARGS.words do if ARGS.words[i]=="feed" then feed=true end if ARGS.words[i]=="drain" then drain=true end end
if feed then for i,e in ipairs(s.find_entities_filtered{name="asteroid-collector"}) do local inv=e.get_inventory(defines.inventory.chest)
    local k={"metallic","carbonic","metallic","oxide","metallic","carbonic"}
    for j=1,12 do if inv.count_empty_stacks()==0 then break end inv.insert{name=k[(i+j)%6+1].."-asteroid-chunk",count=1} end end end
local o={tick=game.tick}
if drain then
  local n=0
  for _,b in pairs(s.find_entities_filtered{type={"transport-belt","underground-belt"}}) do
    local y=b.position.y+67-0.5 local x=b.position.x+12-0.5
    if y==4 or y==9 then for l=1,b.get_max_transport_line_index() do n=n+b.get_transport_line(l).remove_item{name="firearm-magazine",count=100} end end
  end
  for _,e in pairs(s.find_entities_filtered{type={"pipe","pipe-to-ground"}}) do local y=e.position.y+67-0.5 if y>=83 then e.clear_fluid_inside() end end
  o.drained=n
end
local st=F.get_item_production_statistics(s)
for _,n in ipairs{"iron-ore","iron-plate","firearm-magazine","ice","carbon"} do o[n]=st.input_counts[n] or 0 end
local fl=F.get_fluid_production_statistics(s)
for _,n in ipairs{"thruster-fuel","thruster-oxidizer","water"} do o[n]=fl.input_counts[n] or 0 end
local states={}
for _,e in pairs(s.find_entities_filtered{type={"assembling-machine","furnace"}}) do local st_="?" for k,v in pairs(defines.entity_status) do if v==e.status then st_=k end end local key=e.name..":"..st_ states[key]=(states[key] or 0)+1 end
o.states=states
local pole=s.find_entities_filtered{name="medium-electric-pole"}[1]
local es=pole.electric_network_statistics local d=0 for n in pairs(es.input_counts) do d=d+es.get_flow_count{name=n,category="input",precision_index=defines.flow_precision_index.five_seconds,count=false} end
o.mw=d*60/1000000
rcon.print(helpers.table_to_json(o))

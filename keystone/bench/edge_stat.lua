-- one reading of the ship. ARGS: surface [feed] [drain]
local s=game.surfaces[ARGS.words[1]] local F=game.forces.player
local feed,drain=false,false
for i=2,#ARGS.words do if ARGS.words[i]=="feed" then feed=true end if ARGS.words[i]=="drain" then drain=true end end
if feed then for i,e in ipairs(s.find_entities_filtered{name="asteroid-collector"}) do local inv=e.get_inventory(defines.inventory.chest)
    local k={"metallic","carbonic","metallic","oxide","carbonic","oxide","carbonic","metallic"}
    for j=1,16 do if inv.count_empty_stacks()==0 then break end inv.insert{name=k[(i+j)%8+1].."-asteroid-chunk",count=1} end end end
local o={tick=game.tick}
if drain then
  for _,b in pairs(s.find_entities_filtered{type={"transport-belt","underground-belt"}}) do
    local y=b.position.y+111-0.5 local x=b.position.x+13-0.5
    if (y==64 and x>=16 and x<=21) or (y==74 and x>=12 and x<=18) then for l=1,b.get_max_transport_line_index() do
      local t=b.get_transport_line(l) t.remove_item{name="firearm-magazine",count=100} t.remove_item{name="rocket",count=100} end end end
  for _,e in pairs(s.find_entities_filtered{name="storage-tank"}) do e.clear_fluid_inside() end
end
local st=F.get_item_production_statistics(s)
for _,n in ipairs{"iron-ore","iron-plate","firearm-magazine","rocket","explosives","coal","carbon","sulfur","ice","calcite"} do o[n]=st.input_counts[n] or 0 end
local fl=F.get_fluid_production_statistics(s)
for _,n in ipairs{"molten-iron","water","steam","thruster-fuel","thruster-oxidizer"} do o[n]=math.floor(fl.input_counts[n] or 0) end
o.states={}
for _,e in pairs(s.find_entities_filtered{type={"assembling-machine","furnace"}}) do local st_="?" for k,v in pairs(defines.entity_status) do if v==e.status then st_=k end end
  local r=e.get_recipe() local key=(r and r.name or e.name)..":"..st_ o.states[key]=(o.states[key] or 0)+1 end
local pole=s.find_entities_filtered{name="medium-electric-pole"}[1]
if pole then local es=pole.electric_network_statistics local d,m=0,0
  for n in pairs(es.input_counts) do d=d+es.get_flow_count{name=n,category="input",precision_index=defines.flow_precision_index.five_seconds,count=false} end
  for n in pairs(es.output_counts) do m=m+es.get_flow_count{name=n,category="output",precision_index=defines.flow_precision_index.five_seconds,count=false} end
  o.mw=d*60/1e6 o.made_mw=m*60/1e6 end
local low=1 for _,e in pairs(s.find_entities_filtered{type={"assembling-machine","inserter"}}) do local st=e.status if st==defines.entity_status.low_power or st==defines.entity_status.no_power then low=0 end end o.lowpower=1-low
local m,k=0,0
for _,b in pairs(s.find_entities_filtered{type={"transport-belt","underground-belt","splitter"}}) do for l=1,b.get_max_transport_line_index() do local t=b.get_transport_line(l) m=m+t.get_item_count("firearm-magazine") k=k+t.get_item_count("rocket") end end
o.belt_mags=m o.belt_rkts=k
local re=s.find_entities_filtered{name="nuclear-reactor"}[1] o.temp=re and math.floor(re.temperature) o.cells=s.platform.hub.get_inventory(defines.inventory.hub_main).get_item_count("uranium-fuel-cell")
o.tank={} for _,t in pairs(s.find_entities_filtered{name="storage-tank"}) do for kk,v in pairs(t.get_fluid_contents()) do o.tank[kk]=math.floor(v) end end
rcon.print(helpers.table_to_json(o))

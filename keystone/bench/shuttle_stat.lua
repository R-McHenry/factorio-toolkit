-- the bench only: the chains' counters; "feed" keeps the collectors full, "drain" empties magazines, calcite and tanks. ARGS: surface [feed] [drain]
-- ARGS words: surface [feed] [drain]
local s=game.surfaces[ARGS.words[1]]
local F=game.forces.player
local p=s.platform
local feed, drain = false,false
for i=2,#ARGS.words do if ARGS.words[i]=="feed" then feed=true end if ARGS.words[i]=="drain" then drain=true end end
if feed then for i,e in ipairs(s.find_entities_filtered{name="asteroid-collector"}) do local inv=e.get_inventory(defines.inventory.chest)
    local k={"metallic","carbonic","metallic","oxide","metallic","carbonic"}
    for j=1,12 do if inv.count_empty_stacks()==0 then break end inv.insert{name=k[(i+j)%6+1].."-asteroid-chunk",count=1} end end end
local o={tick=game.tick}
if drain then
  for _,t in pairs(s.find_entities_filtered{name="storage-tank"}) do t.clear_fluid_inside() end
  local h=p.hub.get_inventory(defines.inventory.hub_main) h.remove{name="calcite",count=100000}
  local n=0
  for _,b in pairs(s.find_entities_filtered{type={"transport-belt","underground-belt","splitter"},area={{-12,-71},{15,-69}}}) do
    for l=1,b.get_max_transport_line_index() do local tl=b.get_transport_line(l) n=n+tl.remove_item{name="firearm-magazine",count=100} end end
  o.drained=n
end
local st=F.get_item_production_statistics(s)
for _,n in ipairs{"iron-ore","iron-plate","firearm-magazine","calcite","ice","carbon","metallic-asteroid-chunk","carbonic-asteroid-chunk","oxide-asteroid-chunk"} do o[n]=st.input_counts[n] or 0 o["use_"..n]=st.output_counts[n] or 0 end
local fl=F.get_fluid_production_statistics(s)
for _,n in ipairs{"thruster-fuel","thruster-oxidizer","water"} do o[n]=fl.input_counts[n] or 0 end
local states={}
for _,e in pairs(s.find_entities_filtered{type={"assembling-machine","furnace"}}) do local st="?" for k,v in pairs(defines.entity_status) do if v==e.status then st=k end end local key=e.name..":"..st states[key]=(states[key] or 0)+1 end
o.states=states
local h=p.hub.get_inventory(defines.inventory.hub_main)
o.hub={} for _,i in pairs(h.get_contents()) do o.hub[i.name]=i.count end o.slots=#h o.free=h.count_empty_stacks()
o.v=p.speed*60 o.weight=p.weight o.loc=p.space_location and p.space_location.name o.d=p.space_connection and p.distance or -1
local tank={} for _,t in pairs(s.find_entities_filtered{name="storage-tank"}) do for k,v in pairs(t.get_fluid_contents()) do tank[k]=math.floor(v) end end o.tank=tank
local lane={} for _,b in pairs(s.find_entities_filtered{type={"transport-belt"},position={-9.5,-46.5}}) do end
rcon.print(helpers.table_to_json(o))

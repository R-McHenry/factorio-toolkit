local s=game.surfaces.nauvis
local a={minute=game.tick/3600,ports={},belt={},east={},north={},iron={},second={},steel={},copper={},plants={},missing={},oil={},fuel={}}
local function status(e)
 for k,v in pairs(defines.entity_status) do if v==e.status then return k end end
end
local function count(t,e)
 local k=status(e) or 'unknown'
 t[k]=(t[k] or 0)+1
 if e.type=='furnace' then t.total=(t.total or 0)+e.products_finished end
end
for _,e in pairs(s.find_entities_filtered{force='player',type={'roboport','mining-drill','furnace','assembling-machine','entity-ghost','storage-tank','oil-refinery','nuclear-reactor'}}) do
 local x,y=math.floor(e.position.x),math.floor(e.position.y)
 local k=x..','..y
 if e.type=='roboport' then a.ports[k]=e.logistic_cell.transmitting
 elseif e.type=='nuclear-reactor' then a.fuel[k]={e.temperature,status(e)}
 elseif e.type=='mining-drill' then
  if x>260 then count(a.east,e) elseif y< -180 then count(a.north,e) end
 elseif e.type=='furnace' and y>=34 and y<=57 then
  if x==88 or x==93 then count(a.iron,e) elseif x==103 or x==108 then count(a.copper,e) elseif x==117 then count(a.steel,e) elseif x==131 or x==136 then count(a.second,e) end
 elseif e.type=='assembling-machine' and (x>=116 and x<=230 and y>=68 and y<=104 or x==22 and y>=41 or x==94 or x==0 or y==16 or x==20 and y==32) then
  local z={e.get_recipe() and e.get_recipe().name or '?',status(e),e.products_finished}
  for _,i in pairs(e.get_inventory(defines.inventory.crafter_input).get_contents()) do z[i.name]=i.count end
  a.plants[k]=z
 elseif e.type=='entity-ghost' and (e.ghost_name=='roboport' or e.ghost_name=='splitter') then a.missing[k]=e.ghost_name
 elseif (e.type=='storage-tank' or e.type=='oil-refinery') and x>100 then a.oil[k]=e.get_fluid_contents() end
end
for _,p in pairs({{280,-61},{280,-53},{260,-53},{245,-10},{200,-4},{130,-4},{50,26},{52,26},{81,26},{119,26},{124,26},{133,26},{133,58},{90,20},{85,34},{95,34},{90,55},{96,60},{115,60},{115,63},{115,66},{142,60},{142,63},{142,66},{142,55},{153,13},{154,13},{188,13},{189,13},{154,43},{189,43},{206,54},{263,52},{174,57},{109,102},{140,46},{208,51},{210,51},{235,46},{212,53},{214,68},{218,68},{222,68},{228,68},{215,75},{221,97},{223,96},{230,74},{198,55},{198,57},{198,59},{198,60},{198,63},{198,66},{30,-180},{105,22},{105,48},{132,69},{50,16}}) do
 local e=s.find_entity('transport-belt',{p[1]+.5,p[2]+.5})
 local z={}
 if e then
  for i=1,2 do
   for _,v in pairs(e.get_transport_line(i).get_contents()) do z[v.name]=(z[v.name] or 0)+v.count end
  end
 end
 a.belt[p[1]..','..p[2]]=e and z or 'absent'
end
rcon.print(helpers.table_to_json({kilnway=a}))

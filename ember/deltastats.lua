local s=game.surfaces.nauvis
local f=game.forces.player
local a={tick=game.tick,q={},drills={},plants={},ports={},oil={},targets={},furnaces={}}
for _,t in pairs(f.research_queue or {}) do table.insert(a.q,t.name) end
for _,e in pairs(s.find_entities_filtered{force='player',type={'mining-drill','furnace','assembling-machine','roboport','oil-refinery','storage-tank'}}) do
 local x,y=math.floor(e.position.x),math.floor(e.position.y)
 local p=x..','..y
 local st=''
 for k,v in pairs(defines.entity_status) do if e.status==v then st=k end end
 if e.type=='roboport' and e.logistic_cell.transmitting then table.insert(a.ports,{x,y})
 elseif e.type=='mining-drill' then a.drills[p]={st,e.mining_target and e.mining_target.amount}
 elseif e.type=='furnace' then a.furnaces[p]={st,e.products_finished}
 elseif e.type=='storage-tank' or e.type=='oil-refinery' then a.oil[p]=e.get_fluid_contents()
 elseif e.type=='assembling-machine' and e.get_recipe() then a.plants[p]={e.get_recipe().name,st,e.products_finished} end
end
for _,e in pairs(s.find_entities_filtered{force='enemy',area={{-400,-350},{400,350}},type={'unit-spawner','turret'}}) do
 local x,y=math.floor(e.position.x),math.floor(e.position.y)
 if f.is_chunk_charted(s,{math.floor(x/32),math.floor(y/32)}) then table.insert(a.targets,{x,y,e.name}) end
end
rcon.print(helpers.table_to_json(a))

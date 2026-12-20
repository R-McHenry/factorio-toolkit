local s=game.surfaces.nauvis
local a={tick=game.tick,belts={},machines={},ghosts={}}
for _,e in pairs(s.find_entities_filtered{area={{80,25},{97,59}},force="player"}) do
 local x,y=math.floor(e.position.x),math.floor(e.position.y)
 if e.name=='transport-belt' or e.name=='splitter' then
 local l={}
 for i=1,e.get_max_transport_line_index() do local b=e.get_transport_line(i); l[i]=#b>0 and b[1].name or '-' end
 if y==32 or y==31 or x==85 and y%4==1 then a.belts[x..','..y]=l end
 elseif e.type=='entity-ghost' then table.insert(a.ghosts,{e.ghost_name,x,y}) end
end
for _,p in pairs({{167,72},{179,72},{90,58},{90,95},{155,95},{170,110},{85,35},{86,35},{88,35},{89,35},{163,90},{28,32},{-4,-4},{-4,2},{0,-4},{0,2},{12,31}}) do
 for _,e in pairs(s.find_entities_filtered{position={p[1]+.5,p[2]+.5},force="player"}) do
 local t={e.name}
 for k,v in pairs(defines.entity_status) do if e.status==v then t[2]=k end end
 if e.type=='furnace' or e.type=='assembling-machine' then t[3]=e.products_finished;for _,z in pairs(e.get_inventory(defines.inventory.crafter_input).get_contents()) do table.insert(t,z.name..z.count) end end
 a.machines[p[1]..','..p[2]]=t
 end
end
rcon.print(helpers.table_to_json(a))
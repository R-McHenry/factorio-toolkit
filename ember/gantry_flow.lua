local s=game.surfaces.nauvis
local r={tick=game.tick}
for _,p in ipairs({{50,26},{80,26},{84,31},{96,31},{85,33},{95,33},{90,30},{90,58},{10,57},{10,68},{14,68},{18,68},{-18,56},{-15,55},{-16,61},{280,-53},{280,-61},{180,-4},{105,-4}}) do
 local b=s.find_entity("transport-belt",{p[1]+.5,p[2]+.5})
 if b then local a={};for i=1,2 do local l=b.get_transport_line(i);a[i]=#l>0 and l[1].name or '-' end;r[p[1]..','..p[2]]=a end
end
for _,p in ipairs({{17,65},{13,65},{17,63},{0,2},{-4,-4},{-4,2},{28,32},{12,31},{8,31},{51,26}}) do
 for _,e in pairs(s.find_entities_filtered{position={p[1]+.5,p[2]+.5},force='player'}) do
 local t={e.name,e.type=="assembling-machine" and e.products_finished or 0}
 for n,v in pairs(defines.entity_status) do if v==e.status then t[3]=n end end
 if e.type=='assembling-machine' then
 for _,v in pairs(e.get_inventory(defines.inventory.crafter_input).get_contents()) do t[#t+1]=v.name..v.count end
 end
 r[p[1]..','..p[2]]=t
 end
end
rcon.print(helpers.table_to_json(r))

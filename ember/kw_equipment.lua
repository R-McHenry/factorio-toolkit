local s=game.surfaces.nauvis
local a={}
for _,e in pairs(s.find_entities_filtered{force='player',area={{15,29},{155,85}}}) do
 local x,y=math.floor(e.position.x),math.floor(e.position.y)
 local k=x..','..y
 if (x==22 and y>=50 or x>130 or x==94 or x==82) and (e.type=='furnace' or e.type=='assembling-machine') then
 local t={e.get_recipe() and e.get_recipe().name or e.name,e.products_finished}
 for n,v in pairs(defines.entity_status) do if e.status==v then t[3]=n end end
 for _,z in pairs(e.get_inventory(defines.inventory.crafter_input).get_contents()) do table.insert(t,z.name..z.count) end
 a[k]=t
 elseif (x==25 or x>130 or x==97) and e.type=='logistic-container' then
 local z={};for _,v in pairs(e.get_inventory(defines.inventory.chest).get_contents()) do z[v.name]=v.count end;a[k]=z end
end
rcon.print(helpers.table_to_json(a))
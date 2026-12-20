local s=game.surfaces.nauvis
local a={}
for _,e in pairs(s.find_entities_filtered{force='player',type={'assembling-machine','roboport','nuclear-reactor'}}) do
 local x,y=math.floor(e.position.x),math.floor(e.position.y)
 local k=x..','..y
 if e.type=='roboport' then a[k]=e.logistic_cell.transmitting
 elseif e.type=='nuclear-reactor' then a[k]=e.temperature
 elseif (x==22 and y>=41 or y==32 or x==0 or x==94 or y==16 or x==137) then
 local t={e.get_recipe() and e.get_recipe().name or e.name,e.products_finished}
 for n,v in pairs(defines.entity_status) do if e.status==v then t[3]=n end end
 for _,z in pairs(e.get_inventory(defines.inventory.crafter_input).get_contents()) do table.insert(t,z.name..z.count) end
 a[k]=t end
end
rcon.print(helpers.table_to_json({workshop=a}))

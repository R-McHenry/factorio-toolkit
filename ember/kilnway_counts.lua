local s=game.surfaces.nauvis
local a={}
for _,e in pairs(s.find_entities_filtered{area={{70,56},{109,84}},force='player'}) do
 local k=math.floor(e.position.x)..','..math.floor(e.position.y)
 if e.type=='assembling-machine' or e.type=='furnace' then
  local t={e.get_recipe() and e.get_recipe().name or e.name,e.products_finished}
  for n,v in pairs(defines.entity_status) do if e.status==v then t[3]=n end end
  for _,z in pairs(e.get_inventory(defines.inventory.crafter_input).get_contents()) do table.insert(t,z.name..z.count) end
  a[k]=t
 elseif e.type=='logistic-container' or e.type=='container' then a[k]=e.get_inventory(defines.inventory.chest).get_contents() end
end
rcon.print(helpers.table_to_json(a))
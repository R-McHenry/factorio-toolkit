local s=game.surfaces.nauvis
local a={tick=game.tick}
for _,e in pairs(s.find_entities_filtered{area={{2,21},{26,58}},type='assembling-machine',force='player'}) do
local t={e.get_recipe().name,e.products_finished}
for n,v in pairs(defines.entity_status) do if e.status==v then t[3]=n end end
for _,v in pairs(e.get_inventory(defines.inventory.crafter_input).get_contents()) do t[#t+1]=v.name..v.count end
a[math.floor(e.position.x)..','..math.floor(e.position.y)]=t
end
rcon.print(helpers.table_to_json(a))

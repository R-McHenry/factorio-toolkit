-- Read live turret inventories and the hub instead of counting orders as guns.
local f=game.forces.player
local ship
for _,p in pairs(f.platforms) do if p.name=='Kilnway' then ship=p break end end
local store=ship.hub.get_inventory(defines.inventory.hub_main)
local ammo='piercing-rounds-magazine'
local result={tick=game.tick,guns=0,armed=0,inGuns=0,reserve=store.get_item_count(ammo),minLoad=0,free=store.count_empty_stacks()}
for _,e in pairs(ship.surface.find_entities_filtered{force=f,name='gun-turret'}) do
  local n=e.get_inventory(defines.inventory.turret_ammo).get_item_count(ammo)
  result.guns=result.guns+1
  if n>=2 then result.armed=result.armed+1 end
  result.inGuns=result.inGuns+n
  if result.guns==1 or n<result.minLoad then result.minLoad=n end
end
local silo=game.surfaces.nauvis.find_entity('rocket-silo',{297.5,76.5})
result.inSilo=silo.get_item_count(ammo)
result.onGround=game.surfaces.nauvis.find_logistic_network_by_position(silo.position,f).get_item_count(ammo)
result.priority={}
local point=ship.hub.get_logistic_point(defines.logistic_member_index.space_platform_hub_requester)
for _,sec in pairs(point.sections) do
  if sec.is_manual then
    for i=1,sec.filters_count do
      local z=sec.get_slot(i)
      if z and z.value then
        result.priority[z.value.name]={z.min,z.minimum_delivery_count}
      end
    end
  end
end
rcon.print(helpers.table_to_json(result))

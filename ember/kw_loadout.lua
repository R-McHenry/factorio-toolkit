-- Replace the two-item stores order once the repairs have arrived.
-- Size every dispatch from the modded item weight and the actual magazine count.
local f=game.forces.player
local ship
for _,p in pairs(f.platforms) do if p.name=='Kilnway' then ship=p break end end
local silo=game.surfaces.nauvis.find_entity('rocket-silo',{297.5,76.5})
local stock=ship.hub.get_inventory(defines.inventory.hub_main)
local point=ship.hub.get_logistic_point(defines.logistic_member_index.space_platform_hub_requester)
local ammo='piercing-rounds-magazine'
local amount=stock.get_item_count(ammo)
local cap=math.floor(1000000/prototypes.item[ammo].weight)
local order={tick=game.tick,cap=cap,reserve=amount,loaded=silo.get_item_count(ammo),parts=silo.rocket_parts,
             ground=game.surfaces.nauvis.find_logistic_network_by_position(silo.position,f).get_item_count(ammo)}
for k,v in pairs(defines.rocket_silo_status) do if v==silo.rocket_silo_status then order.silo=k end end
local own
for _,sec in pairs(point.sections) do
  if sec.is_manual and sec.filters_count>0 then
    local a=sec.get_slot(1)
    if a and a.value and a.value.name==ammo then own=sec break end
  end
end
if own and own.filters_count==2 and stock.get_item_count('repair-pack')>=10 then
  local second=own.get_slot(2)
  if second and second.value and second.value.name=='repair-pack' then own.clear_slot(2) end
end
if not own and amount<600 then own=point.add_section() end
if own and amount<600 then
  local lot=math.min(cap,640-amount)
  local target=amount+lot
  local a=own.get_slot(1)
  if not a or not a.value or a.min~=target or a.minimum_delivery_count~=math.min(20,lot) then
    own.set_slot(1,{value={type='item',name=ammo,quality='normal',comparator='='},
                   min=target,minimum_delivery_count=math.min(20,lot),import_from='nauvis'})
    order.requested=target
  end
elseif own and amount>=600 then
  own.clear_slot(1)
  order.finished=true
end
rcon.print(helpers.table_to_json(order))

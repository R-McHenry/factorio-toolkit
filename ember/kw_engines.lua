-- One manual section for the drive kit. Leave magazines and other orders alone.
-- Native construction still places every building in orbit from delivered cargo.
local f=game.forces.player
local ship
for _,p in pairs(f.platforms) do if p.name=='Kilnway' then ship=p break end end
local cargo=ship.hub.get_inventory(defines.inventory.hub_main)
local point=ship.hub.get_logistic_point(defines.logistic_member_index.space_platform_hub_requester)
local needs={}
for _,e in pairs(ship.surface.find_entities_filtered{force=f,type={'entity-ghost','tile-ghost'}}) do
  needs[e.ghost_name]=(needs[e.ghost_name] or 0)+1
end
local known={'thruster','chemical-plant','storage-tank','pipe'}
local out={tick=game.tick,needs=needs,orders={}}
for _,key in ipairs(known) do
  local own
  for _,sec in pairs(point.sections) do
    if sec.is_manual and sec.filters_count==1 then
      local slot=sec.get_slot(1)
      if slot and slot.value and slot.value.name==key then own=sec break end
    end
  end
  local count=needs[key] or 0
  if count<=cargo.get_item_count(key) or ARGS.words[1]=='finish' then
    if own then own.clear_slot(1) end
  elseif not own then
    local sec
    for _,candidate in pairs(point.sections) do
      if candidate.is_manual and candidate.filters_count==0 then sec=candidate break end
    end
    sec=sec or point.add_section()
    if sec and sec.is_manual then
      local capacity=math.floor(1000000/prototypes.item[key].weight)
      sec.set_slot(1,{value={type='item',name=key,quality='normal',comparator='='},
        min=count,minimum_delivery_count=math.min(capacity,count-cargo.get_item_count(key)),import_from='nauvis'})
      out.orders[key]=count
    end
  end
end
rcon.print(helpers.table_to_json(out))

-- Fulfil actual orbital construction jobs with ordinary Nauvis launches.
-- The hub auto-request stays on. If the silo waits at 50 parts for a full
-- shipment, request a smaller lot. One slot, withdrawn after the launch.
local f=game.forces.player
local ship
for _,p in pairs(f.platforms) do if p.name=='Kilnway' then ship=p break end end
local hub,s=ship.hub,ship.surface
local silo=game.surfaces.nauvis.find_entity('rocket-silo',{297.5,76.5})
local point=hub.get_logistic_point(defines.logistic_member_index.space_platform_hub_requester)
local store=hub.get_inventory(defines.inventory.hub_main)
local items={'space-platform-foundation','assembling-machine-2','transport-belt','long-handed-inserter','inserter','gun-turret','fast-inserter','solar-panel'}
local info={tick=game.tick,parts=silo.rocket_parts,needs={},stock={},ready={},weight=ship.weight,collectors={}}
for k,v in pairs(defines.rocket_silo_status) do if silo.rocket_silo_status==v then info.status=k end end
for _,e in pairs(s.find_entities_filtered{name='asteroid-collector',force=f}) do
  local inv=e.get_inventory(defines.inventory.asteroid_collector_output)
  local t={x=e.position.x,filters=e.filter_slot_count,inventoryFilters=inv.supports_filters(),items={}}
  for _,a in pairs(inv.get_contents()) do t.items[a.name]=a.count end
  info.collectors[#info.collectors+1]=t
end
for _,e in pairs(s.find_entities_filtered{type={'tile-ghost','entity-ghost'},force=f}) do
  info.needs[e.ghost_name]=(info.needs[e.ghost_name] or 0)+1
end
for _,a in pairs(store.get_contents()) do info.stock[a.name]=a.count end
local function want(k) return (info.needs[k] or 0)-(info.stock[k] or 0) end
local manual
local known={}
for _,k in ipairs(items) do known[k]=true end
for _,sec in pairs(point.sections) do
  if sec.is_manual and sec.filters_count==1 then
    local z=sec.get_slot(1)
    if z and z.value and known[z.value.name] then
      info.pending=z.value.name
      manual=sec
      break
    end
  end
end
local mode=ARGS.words[1]
if manual and (mode=='close' or info.parts<50 or want(info.pending)<=0) then
  manual.clear_slot(1)
  info.released=info.pending
  manual=nil
end
if not manual and mode=='load' and info.parts==50 and info.status=='rocket_ready' then
  local net=game.surfaces.nauvis.find_logistic_network_by_position(silo.position,f)
  for _,k in ipairs(items) do
    local amount=math.min(want(k),math.floor(1000000/prototypes.item[k].weight))
    local held=net and net.get_item_count(k) or 0
    info.ready[k]=held
    if amount>0 and held>=amount then
      local section
      for _,sec in pairs(point.sections) do
        if sec.is_manual and sec.filters_count==0 then section=sec break end
      end
      section=section or point.add_section()
      if section and section.is_manual then
        section.set_slot(1,{value={type='item',name=k,quality='normal',comparator='='},
          min=amount+(info.stock[k] or 0),minimum_delivery_count=amount,import_from='nauvis'})
        info.ordered={k,amount}
      end
      break
    end
  end
end
rcon.print(helpers.table_to_json(info))

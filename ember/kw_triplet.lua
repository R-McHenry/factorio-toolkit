-- One manual hub request for the already-built set, delivered by silo.
-- After arrival clear just this order so the hub does not request a second set.
local f=game.forces.player
local p
for _,v in pairs(f.platforms) do if v.name=='Kilnway' then p=v break end end
local item='asteroid-collector'
local h=p.hub
local stock=h.get_inventory(defines.inventory.hub_main)
local report={tick=game.tick,mounted=p.surface.count_entities_filtered{name=item,force=f},
  waiting=p.surface.count_entities_filtered{ghost_name=item,force=f},
  inHub=stock.get_item_count(item),weight=prototypes.item[item].weight}
local silo=game.surfaces.nauvis.find_entity('rocket-silo',{297.5,76.5})
if silo then
  report.parts=silo.rocket_parts
  for name,code in pairs(defines.rocket_silo_status) do
    if code==silo.rocket_silo_status then report.silo=name end
  end
end
local point=h.get_logistic_point(defines.logistic_member_index.space_platform_hub_requester)
local own
for _,section in pairs(point.sections) do
  if section.is_manual then
    local slot=section.get_slot(1)
    if slot and slot.value and slot.value.name==item then own=section break end
  end
end
if ARGS.words[1]=='request' and not own and report.waiting==3 then
  local section=point.add_section()
  if section and section.is_manual then
    section.set_slot(1,{value={type="item",name=item,quality="normal",comparator="="},
      min=3,minimum_delivery_count=3,import_from="nauvis"})
    report.ordered=section.filters_count
  end
elseif own and (report.mounted>0 or ARGS.words[1]=='finish') then
  own.clear_slot(1)
  report.released=true
end
rcon.print(helpers.table_to_json(report))

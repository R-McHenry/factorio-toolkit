-- Return crusher byproducts to Nauvis by ordinary landing pad requests.
-- Keep the independent white science slot and every earlier request.
local f=game.forces.player
local ship
for _,p in pairs(f.platforms) do if p.name=='Kilnway' then ship=p break end end
local store=ship.hub.get_inventory(defines.inventory.hub_main)
local pad=game.surfaces.nauvis.find_entity('cargo-landing-pad',{312,92})
local point=pad.get_logistic_point(defines.logistic_member_index.cargo_landing_pad_requester)
local report={tick=game.tick,slots=#store,free=store.count_empty_stacks(),requested={},stock={}}
local mode=ARGS.words[1]
local order={{'metallic-asteroid-chunk',35},{'carbonic-asteroid-chunk',28},{'oxide-asteroid-chunk',25},
             {'iron-plate',450},{'carbon',195}}
local section
for _,sec in pairs(point.sections) do
  if sec.is_manual and sec.filters_count>0 then
    local slot=sec.get_slot(1)
    if slot and slot.value and slot.value.name==order[1][1] then section=sec end
  end
end
-- The first unloading pass recovered the smelting buffer. Leave new iron
-- for the white pack line. Subsequent cargo trips still take spare chunks.
if mode=='relief' and section and section.is_manual then
  local z=section.get_slot(4)
  if z and z.value and z.value.name=='iron-plate' then section.clear_slot(4) end
end
local main=pad.get_inventory(defines.inventory.cargo_landing_pad_main or defines.inventory.chest)
if main then report.padFree=main.count_empty_stacks() report.padSlots=#main end
if mode=='order' and not section then section=point.add_section() end
if mode=='order' and section and section.is_manual then
  for i,p in ipairs(order) do
    local ok,result=pcall(function()
      return section.set_slot(i,{value={type='item',name=p[1],quality='normal',comparator='='},min=p[2]})
    end)
    report.requested[p[1]]=ok and (result or 'ordered') or tostring(result)
  end
end
for _,p in ipairs(order) do report.stock[p[1]]=pad.get_item_count(p[1]) end
rcon.print(helpers.table_to_json(report))

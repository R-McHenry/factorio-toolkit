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
-- Once the science deck is recovered, send its remaining plate inventory
-- to the ground. Keep carbon aboard for the fuel plant and clear stack room.
if mode=='refit' then
  order={{'metallic-asteroid-chunk',20},{'carbonic-asteroid-chunk',14},{'oxide-asteroid-chunk',12},
          {'iron-plate',2800},{'carbon',445}}
  mode='order'
end
-- Keep an oxidizer reserve on board and make room for ice. The first
-- ore drop takes 9 stacks from the full smelting buffer.
if mode=='cruise' then
  order={{'metallic-asteroid-chunk',18},{'carbonic-asteroid-chunk',12},{'oxide-asteroid-chunk',5},
         {'iron-plate',800},{'carbon',450},{'iron-ore',450}}
  mode='order'
end
-- Return the recovered science deck through the pad for a second platform.
-- The three materials at the front preserve the original drop section.
if mode=='freighter' then
  order={{'metallic-asteroid-chunk',15},{'carbonic-asteroid-chunk',12},{'oxide-asteroid-chunk',9},
         {'iron-plate',800},{'carbon',140},{'iron-ore',125},
         {'assembling-machine-2',4},{'pipe',64},{'storage-tank',3},{'chemical-plant',4},
         {'transport-belt',100},{'long-handed-inserter',8},{'gun-turret',8}}
  mode='order'
end
if mode=='ore' then
  order={{'metallic-asteroid-chunk',18},{'carbonic-asteroid-chunk',12},{'oxide-asteroid-chunk',13},
         {'iron-plate',800},{'carbon',575},{'iron-ore',975}}
  mode='order'
end
if mode=='dock' then
  order={{'metallic-asteroid-chunk',20},{'carbonic-asteroid-chunk',22},{'oxide-asteroid-chunk',28},
         {'iron-plate',800},{'carbon',565},{'iron-ore',975}}
  mode='order'
end
-- A docked ship needs space for imports on both sides. Reduce the
-- landing pad targets before sending its accumulated stacks to storage.
if mode=='berth' then
  order={{'metallic-asteroid-chunk',3},{'carbonic-asteroid-chunk',3},{'oxide-asteroid-chunk',3},
         {'iron-plate',155},{'carbon',160},{'iron-ore',250}}
  mode='order'
end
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

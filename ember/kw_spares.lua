-- Minima are sized to the real rocket weight. Use one manual section.
local f=game.forces.player
local ship
for _,p in pairs(f.platforms) do if p.name=='Kilnway' then ship=p break end end
local point=ship.hub.get_logistic_point(defines.logistic_member_index.space_platform_hub_requester)
local inv=ship.hub.get_inventory(defines.inventory.hub_main)
local ammo='piercing-rounds-magazine'
local sec
for _,a in pairs(point.sections) do
  if a.is_manual and a.filters_count>0 then
    local entry=a.get_slot(1)
    if entry and entry.value and entry.value.name==ammo then sec=a break end
  end
end
local out={tick=game.tick,free=inv.count_empty_stacks(),stock={},wanted={}}
local mode=ARGS.words[1]
local mags=821
if mode=='roundtrip' then
  mags=1271
  mode='load'
end
if mode=='load' and not sec then sec=point.add_section() end
for i,p in ipairs{{ammo,mags},{'space-platform-foundation',50},{'fast-inserter',12},{'asteroid-collector',2}} do
  local k,goal=p[1],p[2]
  local n=inv.get_item_count(k)
  out.stock[k]=n
  if mode=='load' and sec and sec.is_manual and goal>n then
    local lot=math.min(goal-n,math.floor(1000000/prototypes.item[k].weight))
    sec.set_slot(i,{value={type='item',name=k,quality='normal',comparator='='},
      min=goal,minimum_delivery_count=lot,import_from='nauvis'})
    out.wanted[k]=lot
  end
end
out.tech={}
for _,k in ipairs{'physical-projectile-damage-1','physical-projectile-damage-2','weapon-shooting-speed-1','weapon-shooting-speed-2'} do
  out.tech[k]=f.technologies[k].researched
end
rcon.print(helpers.table_to_json(out))
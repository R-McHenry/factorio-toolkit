-- every machine and chest in a box with its state and contents: x0 y0 x1 y1
local a={} for i,q in ipairs(ARGS.words) do a[i]=tonumber(q) end local s=game.surfaces[1] local names={}
for k,v in pairs(defines.entity_status) do names[v]=k end
for _,e in pairs(s.find_entities_filtered{area={{a[1],a[2]},{a[3],a[4]}},type={'assembling-machine','entity-ghost','container','logistic-container','furnace','lab','storage-tank','inserter'}}) do
  if e.name=='entity-ghost' then rcon.print('G '..e.ghost_name..' '..e.position.x..','..e.position.y)
  elseif e.type~='inserter' or e.status~=defines.entity_status.waiting_for_source_items then
    local inv={}
    for i=1,e.get_max_inventory_index() or 0 do local v=e.get_inventory(i) if v then for _,c in pairs(v.get_contents()) do inv[#inv+1]=c.name..'='..c.count end end end
    for n,c in pairs(e.get_fluid_contents()) do inv[#inv+1]=n..':'..math.floor(c) end
    local r=e.type=='assembling-machine' and e.get_recipe()
    rcon.print(e.name..' '..math.floor(e.position.x)..','..math.floor(e.position.y)..' '..(r and r.name or '-')..' '..tostring(names[e.status])..' '..table.concat(inv,' '))
  end
end

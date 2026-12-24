-- every asking chest, the machine its hand feeds, what that makes, how many it has made, and whether it runs
local s=game.surfaces[1] local N={} for k,v in pairs(defines.entity_status) do N[v]=k end
for _,c in pairs(s.find_entities_filtered{name={'requester-chest','passive-provider-chest','storage-chest','buffer-chest'}}) do local t={}
 for _,h in pairs(s.find_entities_filtered{type='inserter',position=c.position,radius=1.6}) do local m=(h.pickup_target==c and h.drop_target) or (h.drop_target==c and h.pickup_target) if m and m.type=='assembling-machine' then local r=m.get_recipe() t[#t+1]=(h.pickup_target==c and 'feeds ' or 'from ')..(r and r.name or '-')..' '..m.products_finished..' '..(N[m.status] or '') end end
 local inv=c.get_inventory(defines.inventory.chest).get_contents() local k={} for i=1,math.min(4,#inv) do k[i]=inv[i].name..'='..inv[i].count end
 rcon.print(c.name:sub(1,9)..' '..c.position.x..','..c.position.y..' | '..table.concat(t,' ; ')..' | '..table.concat(k,' ')) end

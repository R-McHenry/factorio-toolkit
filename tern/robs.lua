-- robs.lua: what every robot is at: its orders, cargo, energy
local s=game.surfaces[1] local T={} local en,n=0,0 local ord={} for k,v in pairs(defines.robot_order_type) do ord[v]=k end
local low=0
for _,r in pairs(s.find_entities_filtered{type={'construction-robot','logistic-robot'}}) do
 local q=r.robot_order_queue local c=r.get_inventory(defines.inventory.robot_cargo).get_contents()[1]
 local o=q[1] local d='none' if o then d=(ord[o.type] or '?')..':'..(o.target_item and (o.target_item.name and (o.target_item.name.name or o.target_item.name)) or '')..'@'..(o.target and o.target.name or '') end
 local k=r.name:sub(1,3)..' has '..(c and c.name or '-')..' '..d; T[k]=(T[k] or 0)+1 en=en+r.energy n=n+1 if r.energy<300000 then low=low+1 end end
local o={} for k,v in pairs(T) do o[#o+1]=string.format('%3d %s',v,k) end table.sort(o,function(a,b) return a>b end)
rcon.print('robots flying '..n..' mean energy '..math.floor(en/n/1000)..' kJ, under 300 kJ: '..low..' speed bonus '..game.forces.player.worker_robots_speed_modifier..' cargo '..game.forces.player.worker_robots_storage_bonus) for i=1,math.min(#o,45) do rcon.print(o[i]) end

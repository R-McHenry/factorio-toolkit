-- every silo: status, cargo, rockets made; items on their way to it; platforms
local s=game.surfaces.nauvis for _,e in pairs(s.find_entities_filtered{type='rocket-silo'}) do local st='?' for a,b in pairs(defines.rocket_silo_status) do if b==e.rocket_silo_status then st=a end end local c=e.get_inventory(defines.inventory.rocket_silo_attached_cargo_unit) local t={} if c then for _,i in pairs(c.get_contents()) do t[#t+1]=i.name..'='..i.count end end
rcon.print('silo '..e.position.x..','..e.position.y..' '..st..' parts '..tostring(e.rocket_parts)..' finished '..e.products_finished..' cargo '..table.concat(t,' '))
for _,p in pairs(s.find_entities_filtered{name='item-request-proxy',position=e.position,radius=5}) do for _,r in pairs(p.item_requests) do rcon.print(' proxy '..r.name..' '..r.count) end end end
for _,p in pairs(game.forces.player.platforms) do rcon.print('platform '..p.name..' surface '..tostring(p.surface and p.surface.name)..' hub '..tostring(p.hub~=nil)) end

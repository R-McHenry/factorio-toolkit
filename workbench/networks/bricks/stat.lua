local N={} for k,v in pairs(defines.train_state) do N[v]=k end
local o={"T "..game.tick}
for _,s in pairs(game.surfaces) do if s.name:find("#") then
  for _,t in pairs(game.train_manager.get_trains{surface=s.name}) do local u=0
    for _,side in pairs(t.locomotives) do for _,l in pairs(side) do local inv=0; for _,i in pairs(l.burner.inventory.get_contents()) do inv=inv+i.count end
      u=u+3*1.21e9-inv*1.21e9-l.burner.remaining_burning_fuel end end
    local p=t.carriages[1].position
    o[#o+1]=string.format("%s|%d|%s|%.2f,%.2f|%.1f",s.name,t.id,N[t.state],p.x,p.y,u/1e6) end end end
rcon.print(table.concat(o,"\n"))

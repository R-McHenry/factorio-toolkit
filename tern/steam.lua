local s=game.surfaces[1]
local r=s.find_entities_filtered{name="nuclear-reactor"}[1]; local o="t="..game.tick.." reactor "..math.floor(r.temperature)
for _,h in pairs(s.find_entities_filtered{name="heat-exchanger"}) do o=o.." hx "..math.floor(h.temperature) end
for _,h in pairs(s.find_entities_filtered{name="steam-turbine"}) do local a=0; for _,v in pairs(h.get_fluid_contents()) do a=a+v end o=o.." st "..math.floor(a) end
for _,h in pairs(s.find_entities_filtered{name="roboport"}) do o=o.." port "..math.floor(h.energy/1e5)/10 end
for _,p in pairs(s.find_entities_filtered{name="medium-electric-pole",position={14.5,14.5},radius=1}) do local st=p.electric_network_statistics; o=o.." net"..p.electric_network_id end
rcon.print(o)

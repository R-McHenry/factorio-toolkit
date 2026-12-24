local s=game.surfaces[1]
rcon.print("tick "..game.tick)
for _,e in pairs(s.find_entities_filtered{name='boiler'}) do rcon.print('boiler '..e.position.x..','..e.position.y..' fuel '..e.get_fuel_inventory().get_item_count()..' temp '..tostring(e.temperature)..' '..serpent.line(e.get_fluid_contents())) end
for _,e in pairs(s.find_entities_filtered{name='steam-turbine'}) do local st="" for k,v in pairs(defines.entity_status) do if v==e.status then st=k end end rcon.print('turbine '..e.position.x..','..e.position.y..' net '..tostring(e.electric_network_id)..' '..st..' '..serpent.line(e.get_fluid_contents())) end
for _,e in pairs(s.find_entities_filtered{name='roboport'}) do rcon.print('port '..e.position.x..','..e.position.y..' net '..tostring(e.electric_network_id)..' e '..math.floor(e.energy/1000)) end
for _,e in pairs(s.find_entities_filtered{name='offshore-pump'}) do rcon.print('pump '..e.position.x..','..e.position.y..' '..serpent.line(e.get_fluid_contents())) end
for _,e in pairs(s.find_entities_filtered{type='entity-ghost',area={{-40,-40},{0,0}}}) do rcon.print('ghost '..e.ghost_name..' '..e.position.x..','..e.position.y) end
for _,e in pairs(s.find_entities_filtered{type='item-request-proxy'}) do rcon.print('proxy '..e.proxy_target.name..' '..e.position.x..','..e.position.y) end

-- every hand and belt of platform-1 with what holds it
local s=game.surfaces['platform-1'] local N={} for k,v in pairs(defines.entity_status) do N[v]=k end
for _,e in pairs(s.find_entities_filtered{type='inserter'}) do rcon.print(e.name..' '..math.floor(e.position.x)..','..math.floor(e.position.y)..' d'..e.direction..' '..tostring(N[e.status])..' '..tostring(e.pickup_target and e.pickup_target.name)..'>'..tostring(e.drop_target and e.drop_target.name)) end
for _,e in pairs(s.find_entities_filtered{type='electric-pole'}) do rcon.print('pole '..math.floor(e.position.x)..','..math.floor(e.position.y)..' net '..tostring(e.electric_network_id)) end
for _,e in pairs(s.find_entities_filtered{type='entity-ghost'}) do rcon.print('ghost '..e.ghost_name..' '..math.floor(e.position.x)..','..math.floor(e.position.y)) end

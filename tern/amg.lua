local s=game.surfaces[1]
for _,e in pairs(s.find_entities_filtered{ghost_name={'assembling-machine-1','long-handed-inserter'}}) do rcon.print(e.ghost_name:sub(1,5)..' '..math.floor(e.position.x)..','..math.floor(e.position.y)..' '..tostring(e.is_registered_for_construction())) end
for _,c in pairs(s.find_entities_filtered{name={'storage-chest','passive-provider-chest'}}) do local k=c.get_inventory(1).get_item_count('assembling-machine-1') if k>0 then rcon.print(c.name:sub(1,7)..' '..math.floor(c.position.x)..','..math.floor(c.position.y)..' '..k) end end
local n=s.find_logistic_network_by_position({24,7},'player') rcon.print('cr '..n.all_construction_robots..' avail '..n.available_construction_robots)
local st={} for _,r in pairs(s.find_entities_filtered{name='construction-robot'}) do local o=r.robot_order_queue[1] local k=(o and tostring(o.type) or 'none') st[k]=(st[k] or 0)+1 end rcon.print(serpent.line(st)) rcon.print(serpent.line(defines.robot_order_type))
rcon.print('decon '..#s.find_entities_filtered{to_be_deconstructed=true})

local s=game.surfaces[1] local e=s.find_entities_filtered{name='spidertron'}[1] local c=e.logistic_cell
rcon.print('pos '..serpent.line(e.position)..' transmitting '..tostring(c.transmitting)..' cr '..c.construction_radius..' stationed '..c.stationed_construction_robot_count..' charging '..c.charging_robot_count..' tocharge '..c.to_charge_robot_count)
local n=c.logistic_network rcon.print('net '..(n and (n.available_construction_robots..'/'..n.all_construction_robots..' cells '..#n.cells) or 'nil'))
for _,q in pairs(e.grid.equipment) do rcon.print(q.name..' energy '..math.floor(q.energy/1000)..'kJ / '..math.floor((q.max_energy or 0)/1000)) end
rcon.print(serpent.line(e.get_inventory(defines.inventory.spider_trunk).get_contents()))
rcon.print('enable_logistics '..tostring(e.enable_logistics_while_moving)..' allow '..tostring(e.allow_dispatching_robots))

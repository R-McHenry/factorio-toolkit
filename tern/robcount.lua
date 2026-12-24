-- construction robots: made, in the network's ports, in the spider's trunk and flying from it
local s=game.surfaces[1] local f=game.forces.player local st=f.get_item_production_statistics(s)
local sp=s.find_entities_filtered{type='spider-vehicle'}[1] local t=''
if sp then local inv=sp.get_inventory(defines.inventory.spider_trunk) local ln=sp.logistic_network
 t='spider '..math.floor(sp.position.x)..','..math.floor(sp.position.y)..' trunk robots '..inv.get_item_count('construction-robot')..' furnaces '..inv.get_item_count('stone-furnace')..' belts '..inv.get_item_count('transport-belt')..' free slots '..inv.count_empty_stacks()
 if sp.logistic_cell then t=t..' cell stationed '..sp.logistic_cell.stationed_construction_robot_count..' out '..#sp.logistic_cell.to_charge_robots end end
rcon.print(t..' | all construction robots '..s.count_entities_filtered{name='construction-robot'}..' flying; made '..st.get_input_count('construction-robot')..' lost '..f.get_entity_build_count_statistics(s).get_output_count('construction-robot')..' | spidertrons '..s.count_entities_filtered{type='spider-vehicle'})

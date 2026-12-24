local s=game.surfaces[1]; local f=game.forces.player
local out={}
for _,net in pairs(f.logistic_networks.nauvis or {}) do out[#out+1]=serpent.line({cells=#net.cells,lr=net.all_logistic_robots,la=net.available_logistic_robots,cr=net.all_construction_robots,ca=net.available_construction_robots,c=net.get_contents and nil}) end
for _,c in pairs(s.find_entities_filtered{type="roboport"}) do local cell=c.logistic_cell; out[#out+1]=c.position.x..","..c.position.y.." charging "..cell.charging_robot_count.." tocharge "..cell.to_charge_robot_count.." statl "..cell.stationed_logistic_robot_count.." statc "..cell.stationed_construction_robot_count.." e "..math.floor(c.energy/1000) end
local h={} for _,r in pairs(s.find_entities_filtered{type="logistic-robot"}) do local inv=r.get_inventory(defines.inventory.robot_cargo); local st=inv and inv[1].valid_for_read and inv[1].name or "-"; local o=(r.robot_order_queue and r.robot_order_queue[1] and r.robot_order_queue[1].type) or "none"; local k=st.." "..tostring(o); h[k]=(h[k] or 0)+1 end
out[#out+1]="logi "..serpent.line(h)
h={} for _,r in pairs(s.find_entities_filtered{type="construction-robot"}) do local inv=r.get_inventory(defines.inventory.robot_cargo); local st=inv and inv[1].valid_for_read and inv[1].name or "-"; local o=(r.robot_order_queue and r.robot_order_queue[1] and r.robot_order_queue[1].type) or "none"; local k=st.." "..tostring(o).." e"..math.floor(r.energy/1000/500)*500; h[k]=(h[k] or 0)+1 end
out[#out+1]="cons "..serpent.line(h)
rcon.print(table.concat(out,"\n"))

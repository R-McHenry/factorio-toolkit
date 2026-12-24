local s=game.surfaces[1]; local h={}; local q={}
local inv={} for k,v in pairs(defines.robot_order_type) do inv[v]=k end
for _,r in pairs(s.find_entities_filtered{type="logistic-robot"}) do
 local c=r.get_inventory(defines.inventory.robot_cargo); local st=c and c[1].valid_for_read and c[1].name or "-"
 local o=r.robot_order_queue and r.robot_order_queue[1]; local k=st
 if o then local t=o.target; k=k.." "..tostring(inv[o.type]).." "..(o.target_item and tostring(o.target_item.name or o.target_item) or "").." @"..(t and t.valid and (t.name.." "..math.floor(t.position.x)..","..math.floor(t.position.y)) or "?") end
 k=k..(r.energy<300000 and " LOW" or "")
 h[k]=(h[k] or 0)+1
end
for k,v in pairs(h) do rcon.print(v.." x "..k) end
for _,c in pairs(s.find_entities_filtered{type="roboport"}) do local l=c.logistic_cell; rcon.print("port "..c.position.x..","..c.position.y.." charging "..l.charging_robot_count.." wait "..l.to_charge_robot_count.." home "..l.stationed_logistic_robot_count.."/"..l.stationed_construction_robot_count) end

local s=game.surfaces[1]; local h={}; local inv={} for k,v in pairs(defines.robot_order_type) do inv[v]=k end
for _,r in pairs(s.find_entities_filtered{type="construction-robot"}) do
 local c=r.get_inventory(defines.inventory.robot_cargo); local st=c and c[1].valid_for_read and c[1].name or "-"
 local o=r.robot_order_queue and r.robot_order_queue[1]; local last=r.robot_order_queue and r.robot_order_queue[#r.robot_order_queue]
 local net=r.logistic_network and #r.logistic_network.cells or 0
 local k=(net<3 and "SPIDER " or "")..st
 if last then local t=last.target; k=k.." "..tostring(inv[last.type]).." "..(t and t.valid and ((t.name=="entity-ghost" and "ghost "..t.ghost_name or t.name).." near "..(math.floor(t.position.x/15)*15)..","..(math.floor(t.position.y/15)*15)) or "?") else k=k.." none" end
 h[k]=(h[k] or 0)+1
end
for k,v in pairs(h) do rcon.print(v.." x "..k) end
local g={} for _,e in pairs(s.find_entities_filtered{name="entity-ghost"}) do g[e.ghost_name]=(g[e.ghost_name] or 0)+1 end
rcon.print("ghosts "..serpent.line(g)); local p=0; for _ in pairs(s.find_entities_filtered{name="item-request-proxy"}) do p=p+1 end rcon.print("item proxies "..p)

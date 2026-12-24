local s=game.surfaces[1]; local f=game.forces.player; local o={}
for _,n in pairs(f.logistic_networks[s.name] or {}) do o[#o+1]=#n.cells.."c "..n.available_construction_robots.."/"..n.all_construction_robots.." L"..n.available_logistic_robots.."/"..n.all_logistic_robots end
local g=s.count_entities_filtered{type='entity-ghost',area={{-48,-20},{-35,9}}}
local inr=0; local st={} for _,c in pairs(f.logistic_networks[s.name]) do for _,r in pairs(c.construction_robots) do local q=r.robot_order_queue and r.robot_order_queue[1]; local k=q and tostring(q.type) or 'none'; st[k]=(st[k] or 0)+1 end end
local t={} for k,v in pairs(st) do t[#t+1]=k..'='..v end
rcon.print(game.tick.." "..table.concat(o," | ").." gsmelt "..g.." all "..s.count_entities_filtered{type='entity-ghost'}.." orders "..table.concat(t," "))

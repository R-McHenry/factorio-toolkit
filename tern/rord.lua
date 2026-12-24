-- each flying builder's orders: where it is and where its targets are
local s=game.surfaces[1]
for _,r in pairs(s.find_entities_filtered{type='construction-robot'}) do local t='' for i,o in pairs(r.robot_order_queue) do local e=o.target if i<=5 then t=t..' '..o.type..':'..(o.target_item and (o.target_item.name.name or o.target_item.name) or '')..(e and e.valid and ('@'..math.floor(e.position.x)..','..math.floor(e.position.y)..(e.name=='roboport' and 'PORT' or '')) or '') end end
 rcon.print(math.floor(r.position.x)..','..math.floor(r.position.y)..' e'..string.format('%.2f',r.energy/r.prototype.get_max_energy())..' n'..#r.robot_order_queue..t) end

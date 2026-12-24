local s=game.surfaces[1]; local out={}
local function inv(e,i) local v=e.get_inventory(i); local t={}; if v then for _,c in pairs(v.get_contents()) do t[#t+1]=c.name:gsub("(%a)%a*%-?","%1")..c.count end end return table.concat(t,",") end
for _,p in pairs{{12,-7},{12,-4},{12,-1},{12,3},{12,7},{12,11},{-10,7}} do local x,y=p[1],p[2]
 local m=s.find_entities_filtered{position={x+3.5,y+0.5},type="assembling-machine"}[1]
 local r=s.find_entities_filtered{position={x+0.5,y+0.5},type="logistic-container"}[1]
 local o=s.find_entities_filtered{position={x+6.5,y+0.5},type="logistic-container"}[1]
 if m then local st="?"; for k,v in pairs(defines.entity_status) do if v==m.status then st=k end end
 local rc=m.get_recipe(); out[#out+1]=string.format("%d %s %s in[%s] req[%s] out[%s]",y,rc and rc.name or "-",st,inv(m,defines.inventory.crafter_input or 2),r and inv(r,1) or "",o and inv(o,1) or "") end
end
local n=s.find_logistic_network_by_position({8,8},"player")
rcon.print(string.format("t=%d:%02d robots lr %d/%d cr %d/%d | Fe %d Cu %d gear %d cable %d circ %d stone %d am1 %d",math.floor(game.tick/3600),math.floor(game.tick/60)%60,n.available_logistic_robots,n.all_logistic_robots,n.available_construction_robots,n.all_construction_robots,n.get_item_count("iron-plate"),n.get_item_count("copper-plate"),n.get_item_count("iron-gear-wheel"),n.get_item_count("copper-cable"),n.get_item_count("electronic-circuit"),n.get_item_count("stone"),n.get_item_count("assembling-machine-1")).."\n  "..table.concat(out,"\n  "))

do local sp=s.find_entities_filtered{type="spider-vehicle"}[1] if sp then local i=sp.get_inventory(defines.inventory.spider_trunk) local n,k=0,{} for _,c in pairs(i.get_contents()) do n=n+c.count k[#k+1]=c.name:gsub("(%a)%a*%-?","%1")..c.count end
 local g=0 local a=0 for _,e in pairs(s.find_entities_filtered{type="entity-ghost"}) do a=a+1 if math.abs(e.position.x-sp.position.x)<=15 and math.abs(e.position.y-sp.position.y)<=15 then g=g+1 end end
 local d=s.count_entities_filtered{to_be_deconstructed=true}
 rcon.print(string.format("  spider at %d,%d%s trunk %d [%s] ghosts near %d of %d, to take up %d",math.floor(sp.position.x),math.floor(sp.position.y),sp.autopilot_destination and " walking" or "",n,table.concat(k," "),g,a,d)) end end

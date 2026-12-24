-- where the copper comes from: furnaces with copper, by area, and what they do; drills on copper by status
local s=game.surfaces[1] local N={} for k,v in pairs(defines.entity_status) do N[v]=k end local F,D={},{}
for _,e in pairs(s.find_entities_filtered{type='furnace'}) do local q=e.get_recipe() or e.previous_recipe and e.previous_recipe.name local n=q and (type(q)=='string' and q or q.name) or '-' if type(n)~='string' then n=n.name end if n=='copper-plate' or n=='-' then local k=n..' '..(math.floor(e.position.x/20)*20)..','..(math.floor(e.position.y/20)*20)..' '..tostring(N[e.status]) F[k]=(F[k] or 0)+1 end end
for _,e in pairs(s.find_entities_filtered{type='mining-drill'}) do local t=e.mining_target if t and t.name=='copper-ore' then local k=e.name..' '..(math.floor(e.position.x/20)*20)..','..(math.floor(e.position.y/20)*20)..' '..tostring(N[e.status]) D[k]=(D[k] or 0)+1 end end
for k,v in pairs(F) do rcon.print(k..' x'..v) end for k,v in pairs(D) do rcon.print(k..' x'..v) end

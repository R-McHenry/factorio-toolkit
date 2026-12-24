-- furnaces by what they smelt and their state, by 40-tile box; drills by what they mine and state
local names={} for k,v in pairs(defines.entity_status) do names[v]=k end local s=game.surfaces.nauvis local o={}
for _,e in pairs(s.find_entities_filtered{type='furnace'}) do local r=e.get_recipe() or (e.previous_recipe and e.previous_recipe.name) local n=r and (r.name or r) or 'none' if type(n)~='string' then n=n.name end local k=n..' '..math.floor(e.position.x/40)*40 ..','..math.floor(e.position.y/40)*40 o[k]=o[k] or {} local t=names[e.status] o[k][t]=(o[k][t] or 0)+1 end
for _,e in pairs(s.find_entities_filtered{type='mining-drill'}) do local n=e.mining_target and e.mining_target.name or 'nothing' local k='DRILL '..n..' '..math.floor(e.position.x/40)*40 ..','..math.floor(e.position.y/40)*40 o[k]=o[k] or {} local t=names[e.status] o[k][t]=(o[k][t] or 0)+1 end
local l={} for k,v in pairs(o) do l[#l+1]=k..' '..serpent.line(v) end table.sort(l) rcon.print(table.concat(l,'\n'))

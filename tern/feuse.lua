-- iron furnaces and iron drills: how many work, how many wait, by 40-tile box
local s=game.surfaces.nauvis local N={} for k,v in pairs(defines.entity_status) do N[v]=k end local t={}
for _,e in pairs(s.find_entities_filtered{type={'furnace','mining-drill'}}) do local r=e.type=='furnace' and (e.get_recipe() and e.get_recipe().name or 'none') or (e.mining_target and e.mining_target.name or 'none') local k=e.name..' '..r..' '..math.floor(e.position.x/40)*40 ..','..math.floor(e.position.y/40)*40 ..' '..(N[e.status] or '?') t[k]=(t[k] or 0)+1 end
local o={} for k,v in pairs(t) do o[#o+1]=k..' x'..v end table.sort(o) rcon.print(table.concat(o,'\n'))

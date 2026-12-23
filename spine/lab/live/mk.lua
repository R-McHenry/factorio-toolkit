-- makers in a box: recipe, how many made, status, what is short
local X0,Y0,X1,Y1=table.unpack((function() local t={} for v in ARGS.words[1]:gmatch('-?%d+') do t[#t+1]=tonumber(v) end return t end)())
local s=game.surfaces.nauvis local st={} for k,v in pairs(defines.entity_status) do st[v]=k end
for _,m in pairs(s.find_entities_filtered{type={'assembling-machine','rocket-silo'},area={{X0,Y0},{X1,Y1}}}) do local q=m.get_recipe() if q then
 local miss={} for _,i in pairs(q.ingredients) do local have=i.type=='item' and m.get_item_count(i.name) or m.get_fluid_count(i.name) if have<i.amount then miss[#miss+1]=i.name..' '..math.floor(have)..'/'..i.amount end end
 rcon.print(q.name..' '..m.products_finished..' '..(st[m.status] or '?')..' '..table.concat(miss,', ')) end end

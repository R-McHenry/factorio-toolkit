-- makers of an item by 40-tile square with their state, and who eats it
local s=game.surfaces[1] local it=ARGS.words[1] local o={}
for _,m in pairs(s.find_entities_filtered{type='assembling-machine',force='player'}) do local r=m.get_recipe() if r then
 local st for k,v in pairs(defines.entity_status) do if v==m.status then st=k end end
 local key if r.products[1].name==it then key='MAKE' else for _,g in pairs(r.ingredients) do if g.name==it then key='EAT '..r.name end end end
 if key then key=key..' '..math.floor(m.position.x/40)*40 ..','..math.floor(m.position.y/40)*40 ..' '..st o[key]=(o[key] or 0)+1 end end end
local l={} for k,v in pairs(o) do l[#l+1]=k..' x'..v end table.sort(l) rcon.print(table.concat(l,'\n'))

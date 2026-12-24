-- col.lua: furnaces by column (10 wide x 40 tall bins): product, count, working, no ore, full
local s=game.surfaces[1] local o={}
for _,m in pairs(s.find_entities_filtered{type='furnace'}) do local r=m.previous_recipe local n=r and (type(r.name)=='string' and r.name or r.name.name) or '-' 
 local k=string.format('%s x%d y%d',n,math.floor((m.position.x+4)/11)*11,math.floor((m.position.y+5)/40)*40) local t=o[k] or {n=0,p=0} o[k]=t t.n=t.n+1 t.p=t.p+m.products_finished
 for a,b in pairs(defines.entity_status) do if b==m.status then t[a]=(t[a] or 0)+1 end end end
local l={} for k,t in pairs(o) do l[#l+1]=k..' '..serpent.line(t) end table.sort(l) rcon.print(table.concat(l,'\n'))

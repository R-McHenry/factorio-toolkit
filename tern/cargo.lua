-- what the carriers hold, and what the asking chests are short of, by the machine's product they stand at
local s=game.surfaces[1] local c,n={},0
for _,r in pairs(s.find_entities_filtered{name='logistic-robot'}) do n=n+1 local g=r.get_inventory(defines.inventory.robot_cargo).get_contents() local k=g[1] and g[1].name or '(empty)' c[k]=(c[k] or 0)+1 end
local t={} for k,v in pairs(c) do t[#t+1]={k,v} end table.sort(t,function(a,b) return a[2]>b[2] end) local o={} for _,q in ipairs(t) do o[#o+1]=q[1]..'='..q[2] end
rcon.print('flying '..n..': '..table.concat(o,' '))
local short={} for _,e in pairs(s.find_entities_filtered{type='logistic-container',force='player'}) do if e.name=='requester-chest' or e.name=='buffer-chest' then
 local inv=e.get_inventory(defines.inventory.chest) local p=e.get_logistic_point(defines.logistic_member_index.logistic_container) local w={} if p and p.filters then for _,f in pairs(p.filters) do local have=inv.get_item_count(f.name) if have<f.count then w[#w+1]=f.name..' '..have..'/'..f.count end end end
 if #w>0 then rcon.print(e.position.x..','..e.position.y..': '..table.concat(w,', ')) end end end

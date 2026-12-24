-- reading: drills by 40-cell square with what they dig and how they do, what ore is left under them; then furnaces by square, product and state
local s=game.surfaces.nauvis local st={} for k,v in pairs(defines.entity_status) do st[v]=k end local t,o={}, {}
for _,e in pairs(s.find_entities_filtered{type="mining-drill",force="player"}) do local m=e.mining_target local n="-" local left=0 local r=e.prototype.get_mining_drill_radius and e.prototype.get_mining_drill_radius() or 2.5
 local seen={} for _,x in pairs(s.find_entities_filtered{type="resource",area={{e.position.x-r,e.position.y-r},{e.position.x+r,e.position.y+r}}}) do left=left+x.amount n=x.name end
 local k=math.floor(e.position.x/40)*40 ..","..math.floor(e.position.y/40)*40 .." "..n t[k]=t[k] or {n=0,left=0,s={}} local q=t[k] q.n=q.n+1 q.left=q.left+left q.s[st[e.status]]=(q.s[st[e.status]] or 0)+1 end
for k,q in pairs(t) do o[#o+1]="drills "..k.." "..q.n.." ore in reach "..q.left.." "..serpent.line(q.s) end
local f={} for _,e in pairs(s.find_entities_filtered{type="furnace",force="player"}) do local p=e.get_recipe() or e.previous_recipe local n=p and (p.name.name or p.name) or "-" if type(n)~="string" then n=n.name end local k=math.floor(e.position.x/40)*40 ..","..math.floor(e.position.y/40)*40 .." "..n f[k]=f[k] or {} f[k][st[e.status]]=(f[k][st[e.status]] or 0)+1 end
for k,q in pairs(f) do o[#o+1]="furnaces "..k.." "..serpent.line(q) end table.sort(o) rcon.print(table.concat(o,"\n"))

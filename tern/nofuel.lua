local s=game.surfaces[1]; local g={}
for _,e in pairs(s.find_entities_filtered{name="stone-furnace"}) do local k=math.floor(e.position.x/8)*8 ..","..math.floor(e.position.y/12)*12
 g[k]=g[k] or {} local st="?" for n,v in pairs(defines.entity_status) do if v==e.status then st=n end end g[k][st]=(g[k][st] or 0)+1 end
local o={} for k,v in pairs(g) do o[#o+1]=k.." "..serpent.line(v) end table.sort(o)
o[#o+1]="POLE GHOSTS" for _,e in pairs(s.find_entities_filtered{type="entity-ghost"}) do o[#o+1]=e.ghost_name.."@"..e.position.x..","..e.position.y end
rcon.print(table.concat(o,"\n"))

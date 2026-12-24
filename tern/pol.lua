-- pollution on nests: each spawner cluster with the cloud at it and whether it is charted
local s=game.surfaces.nauvis local g={}
for _,e in pairs(s.find_entities_filtered{type='unit-spawner'}) do local k=math.floor(e.position.x/20)*20 ..','..math.floor(e.position.y/20)*20
 local t=g[k] or {n=0,p=0} t.n=t.n+1 t.p=math.max(t.p,s.get_pollution(e.position)) g[k]=t end
local o={} for k,t in pairs(g) do if t.p>0 then o[#o+1]=string.format('%s n%d %.0f',k,t.n,t.p) end end table.sort(o) rcon.print(table.concat(o,' | '))
rcon.print('evolution '..game.forces.enemy.get_evolution_factor(s))

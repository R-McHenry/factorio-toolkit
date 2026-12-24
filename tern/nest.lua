local s=game.surfaces[1]; local o={} local g={}
for _,e in pairs(s.find_entities_filtered{force="enemy",type={"unit-spawner","turret"}}) do local k=math.floor(e.position.x/48)..","..math.floor(e.position.y/48) local q=g[k] or {n=0,w=0,x=0,y=0} if e.type=="turret" then q.w=q.w+1 else q.n=q.n+1 end q.x=q.x+e.position.x q.y=q.y+e.position.y g[k]=q end
for _,q in pairs(g) do local n=q.n+q.w local x,y=q.x/n,q.y/n o[#o+1]=string.format("(%d,%d) nests %d worms %d pollution %.0f dist0 %d",x,y,q.n,q.w,s.get_pollution({x,y}),math.sqrt(x*x+y*y)) end table.sort(o)
o[#o+1]="evolution "..game.forces.enemy.get_evolution_factor(s).." units "..s.count_entities_filtered{force="enemy",type="unit"}
for _,p in pairs{{28,-212},{30,-150},{30,-100},{30,-60},{100,-60},{0,30},{0,90},{-60,30},{140,0},{180,238},{290,-55},{200,-60}} do o[#o+1]=p[1]..","..p[2].." pol "..math.floor(s.get_pollution(p)) end
rcon.print(table.concat(o,"\n"))

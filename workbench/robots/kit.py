import game
print(game.lua('''local o={} local s=game.surfaces["nauvis"] local c={} for _,e in pairs(s.find_entities_filtered{force="player"}) do c[e.name]=(c[e.name] or 0)+1 end for k,v in pairs(c) do o[#o+1]=k.."="..v end
for _,p in pairs(s.find_entities_filtered{name="roboport",force="player"}) do for i=1,2 do local inv=p.get_inventory(i) if inv then for _,x in pairs(inv.get_contents()) do o[#o+1]="port:"..x.name.."="..x.count end end end end
local n=game.forces.player.logistic_networks["nauvis"] for _,w in pairs(n or {}) do o[#o+1]="net robots c="..w.all_construction_robots.." l="..w.all_logistic_robots for _,x in pairs(w.get_contents()) do o[#o+1]="net:"..x.name.."="..x.count end end
for _,p in pairs(game.players) do o[#o+1]="player "..p.name.." character="..tostring(p.character~=nil) end
rcon.print(table.concat(o,"\\n"))'''))

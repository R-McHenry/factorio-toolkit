local s=game.surfaces[1] local t={} for _,e in pairs(s.find_entities_filtered{force='player'}) do if e.type~='entity-ghost' and not e.type:find('robot') then local k=math.floor(e.position.x/20)*20 ..','..math.floor(e.position.y/20)*20 t[k]=(t[k] or 0)+1 end end
for k,v in pairs(t) do rcon.print(k..' '..v) end
local u={} for _,e in pairs(s.find_entities_filtered{type='unit',force='enemy'}) do local k=e.name..'@'..math.floor(e.position.x/20)*20 ..','..math.floor(e.position.y/20)*20 u[k]=(u[k] or 0)+1 end rcon.print('U '..serpent.line(u)..' evo '..game.forces.enemy.get_evolution_factor(s))

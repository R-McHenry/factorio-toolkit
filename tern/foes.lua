local s=game.surfaces[1] local a={{tonumber(ARGS.words[1]),tonumber(ARGS.words[2])},{tonumber(ARGS.words[3]),tonumber(ARGS.words[4])}}
local o={} for _,e in pairs(s.find_entities_filtered{force='enemy',area=a}) do o[e.name]=(o[e.name] or 0)+1 end
local t={} for _,e in pairs(s.find_entities_filtered{name='gun-turret',area=a}) do t[#t+1]=math.floor(e.health)..':'..e.get_inventory(1).get_item_count() end
local g=s.count_entities_filtered{type='entity-ghost',area=a}; local sp=s.find_entities_filtered{name='spidertron'}[1]
rcon.print(string.format('t %.1f foes %s turrets %s ghosts %d spider hp %d robots %d at %d,%d',game.tick/60,serpent.line(o),table.concat(t,' '),g,sp.health,sp.get_inventory(defines.inventory.spider_trunk).get_item_count('construction-robot'),sp.position.x,sp.position.y))

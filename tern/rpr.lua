-- a roboport asks for robots (its own request, as the panel sets it): SURFACE X Y ITEM=N...
local s=game.surfaces[ARGS.words[1]] local p=s.find_entities_filtered{name='roboport',position={tonumber(ARGS.words[2]),tonumber(ARGS.words[3])},radius=2}[1]
local q=p.get_logistic_sections() local sec=q.sections_count>0 and q.get_section(1) or q.add_section() local i=1
for k,v in pairs(ARGS.kv) do sec.set_slot(i,{value={type='item',name=k,quality='normal'},min=tonumber(v)}) i=i+1 end rcon.print('asks '..serpent.line(sec.filters))

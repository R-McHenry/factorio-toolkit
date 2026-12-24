local s=game.surfaces.nauvis local o={} for _,n in ipairs{"steam-engine","steam-turbine","boiler","heat-exchanger","nuclear-reactor","solar-panel","accumulator"} do local e=s.find_entities_filtered{name=n} o[#o+1]=n.." "..#e..(e[1] and (" at "..math.floor(e[1].position.x)..","..math.floor(e[1].position.y)) or "") end
local p=s.find_entities_filtered{type="electric-pole",limit=1}[1]
for _,e in pairs(s.find_entities_filtered{name="steam-engine"}) do if e.energy_generated_last_tick>0 then o[#o+1]="eng "..math.floor(e.energy_generated_last_tick*60/1000) break end end
for _,e in pairs(s.find_entities_filtered{name="steam-turbine"}) do o[#o+1]="tur "..math.floor(e.energy_generated_last_tick*60/1000).." fl "..math.floor(e.get_fluid_count()) end
for _,e in pairs(s.find_entities_filtered{name="nuclear-reactor"}) do o[#o+1]="reac T "..math.floor(e.temperature) end
rcon.print(table.concat(o,"\n"))

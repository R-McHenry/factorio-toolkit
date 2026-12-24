-- BENCH: the new steam plant after a run: engines' output, boilers' status, fluid
local s=game.surfaces.nauvis local t,n,f=0,0,0 for _,e in pairs(s.find_entities_filtered{name="steam-engine"}) do n=n+1 t=t+e.energy_generated_last_tick*60/1e6 f=f+e.get_fluid_count() end
local st={} for _,b in pairs(s.find_entities_filtered{name="boiler"}) do for k,v in pairs(defines.entity_status) do if v==b.status then st[k]=(st[k] or 0)+1 end end end
rcon.print("engines "..n.." MW "..math.floor(t*10)/10 .." steam "..math.floor(f).." boilers "..serpent.line(st))

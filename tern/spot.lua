-- what stands and what threatens round a place: guns with rounds, drills by status, biters and nests
local w=ARGS.words local x,y,r=tonumber(w[1]),tonumber(w[2]),tonumber(w[3]) local s=game.surfaces[1] local N={} for k,v in pairs(defines.entity_status) do N[v]=k end
local g={} for _,e in pairs(s.find_entities_filtered{type='ammo-turret',position={x,y},radius=r,force='player'}) do local i=e.get_inventory(1) g[#g+1]=math.floor(e.position.x)..','..math.floor(e.position.y)..'='..i.get_item_count()..'k'..e.kills end
local d={} for _,e in pairs(s.find_entities_filtered{type='mining-drill',position={x,y},radius=r,force='player'}) do local k=N[e.status] d[k]=(d[k] or 0)+1 end
local n={} for _,e in pairs(s.find_entities_filtered{type={'unit-spawner','turret'},force='enemy',position={x,y},radius=r+160}) do local k=e.type:sub(1,4)..' '..math.floor(e.position.x/20)*20 ..','..math.floor(e.position.y/20)*20 n[k]=(n[k] or 0)+1 end
local gh={} for _,e in pairs(s.find_entities_filtered{type='entity-ghost',position={x,y},radius=r}) do gh[e.ghost_name]=(gh[e.ghost_name] or 0)+1 end
rcon.print('guns '..table.concat(g,' ')..' | drills '..serpent.line(d)..' | biters '..s.count_entities_filtered{type='unit',force='enemy',position={x,y},radius=r+60}..' | nests '..serpent.line(n)..' | ghosts '..serpent.line(gh))

-- ghosts of a box by kind with places (first 12) and what the network holds of each
local w=ARGS.words local s=game.surfaces.nauvis local o={} for _,e in pairs(s.find_entities_filtered{type='entity-ghost',area={{tonumber(w[1]),tonumber(w[2])},{tonumber(w[3]),tonumber(w[4])}}}) do local k=e.ghost_name o[k]=o[k] or {} table.insert(o[k],math.floor(e.position.x)..','..math.floor(e.position.y)) end
local n for _,q in pairs(game.forces.player.logistic_networks.nauvis) do if not n or q.all_logistic_robots>n.all_logistic_robots then n=q end end
for k,v in pairs(o) do rcon.print(k..' x'..#v..' stock '..n.get_item_count(k)..': '..table.concat(v,' ',1,math.min(12,#v))) end

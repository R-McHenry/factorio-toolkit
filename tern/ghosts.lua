-- ghosts by name and place that are not mines, within X0 Y0 X1 Y1
local w=ARGS.words local s=game.surfaces[1] local t={}
for _,g in pairs(s.find_entities_filtered{type='entity-ghost',area={{tonumber(w[1]),tonumber(w[2])},{tonumber(w[3]),tonumber(w[4])}}}) do if g.ghost_name~='land-mine' then local k=g.ghost_name t[k]=(t[k] or '')..' '..g.position.x..','..g.position.y end end
for k,v in pairs(t) do rcon.print(k..':'..v:sub(1,420)) end

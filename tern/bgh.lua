-- every belt ghost in ten-tile boxes, and the networks over them
local s=game.surfaces[1] local r={} for _,e in pairs(s.find_entities_filtered{type='entity-ghost'}) do if e.ghost_name=='transport-belt' then local k=math.floor(e.position.x/10)*10 ..','..math.floor(e.position.y/10)*10 r[k]=(r[k] or 0)+1 end end
local t={} for k,v in pairs(r) do t[#t+1]=k..'='..v end table.sort(t) rcon.print(#t..' '..table.concat(t,' '))

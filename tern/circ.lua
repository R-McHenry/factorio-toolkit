-- where circuits lie on belts: ten-tile boxes, count and direction of the belts there
local s=game.surfaces[1] local r={} for _,b in pairs(s.find_entities_filtered{type={'transport-belt','underground-belt'},area={{-30,-10},{160,70}}}) do for i=1,2 do local n=b.get_transport_line(i).get_item_count('electronic-circuit') if n>0 then local k=math.floor(b.position.y)..'y'..math.floor(b.position.x/10)*10 r[k]=(r[k] or 0)+n end end end
local t={} for k,v in pairs(r) do t[#t+1]=k..'='..v end table.sort(t) rcon.print(table.concat(t,' '))

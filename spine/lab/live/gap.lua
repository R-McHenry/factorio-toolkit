local s=game.surfaces.fulgora
local o={}
for _,b in pairs(s.find_entities_filtered{type={"transport-belt","splitter"},area={{-78,-135},{-15,-70}}}) do
  local k={} for i=1,2 do k[i]=#b.get_transport_line(i) end
  if k[1]<4 or k[2]<4 then o[#o+1]=string.format("%s %.1f,%.1f d%d %d/%d",b.type:sub(1,2),b.position.x,b.position.y,b.direction,k[1],k[2]) end
end
table.sort(o) rcon.print(#o.." "..table.concat(o,"; "))

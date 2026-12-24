local s=game.surfaces.fulgora
local n,cap=0,0
local rows={}
for _,b in pairs(s.find_entities_filtered{type={"transport-belt"},area={{-78,-135},{-15,-70}}}) do
  local k=0 for i=1,2 do k=k+#b.get_transport_line(i) end n=n+k cap=cap+8
end
rcon.print("belt items "..n.." of "..cap)
for _,p in pairs{{-57.5,-97.5},{-56.5,-97.5},{-40.5,-97.5},{-66.5,-90.5},{-34.5,-81.5},{-32.5,-90.5}} do
  for _,b in pairs(s.find_entities_filtered{type="transport-belt",position=p}) do
    local o={} for i=1,2 do local l=b.get_transport_line(i) for _,c in pairs(l.get_detailed_contents()) do o[#o+1]=i..":"..c.stack.name.."@"..string.format("%.2f",c.position) end end
    rcon.print(p[1]..","..p[2].." dir "..b.direction.." "..table.concat(o," "))
  end end

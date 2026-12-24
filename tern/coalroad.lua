-- coal on belts: cells holding coal, by 4x4 block, count
local s=game.surfaces[1]; local g={}
for _,e in pairs(s.find_entities_filtered{type={"transport-belt","splitter","underground-belt"}}) do local n=0
 for i=1,e.get_max_transport_line_index() do n=n+e.get_transport_line(i).get_item_count("coal") end
 if n>0 then local k=math.floor(e.position.x/6)*6 ..","..math.floor(e.position.y/6)*6 g[k]=(g[k] or 0)+n end end
local o={} for k,v in pairs(g) do o[#o+1]=k.."="..v end table.sort(o) rcon.print(table.concat(o," "))

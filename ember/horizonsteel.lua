local s=game.surfaces.nauvis
local a={tick=game.tick}
for _,p in pairs({{-15,54},{-15,55},{-15,56},{-18,56},{-23,56},{-3,76},{-1,-1},{-4,2},{-4,-4},{0,2},{-34,48},{-34,53},{-19,77},{-20,19},{-36,19}}) do
 for _,e in pairs(s.find_entities_filtered{force="player",position={p[1]+.5,p[2]+.5}}) do
 if e.type~="item-request-proxy" then
 local r={e.name}
 for n,v in pairs(defines.entity_status) do if v==e.status then r[#r+1]=n end end
 if e.type=="transport-belt" then for i=1,2 do local l=e.get_transport_line(i);r[#r+1]=#l>0 and l[1].name or "-" end
 elseif e.type=="assembling-machine" then r[#r+1]=e.get_recipe().name;r[#r+1]=e.get_item_count("steel-plate")
 elseif e.type=="logistic-container" then r[#r+1]=e.get_item_count("steel-plate") end
 a[p[1]..","..p[2]]=r end end end
rcon.print(helpers.table_to_json(a))

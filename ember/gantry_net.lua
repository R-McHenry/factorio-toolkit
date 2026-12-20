local s=game.surfaces.nauvis
local a={net={},boxes={},arms={},tick=game.tick}
for _,e in pairs(s.find_entities_filtered{force="player",type={"roboport","logistic-container","inserter"}}) do
 local p=math.floor(e.position.x)..","..math.floor(e.position.y)
 if e.type=="roboport" then
 local n=e.logistic_network
 if n then a.net[p]={n.network_id,n.all_construction_robots,n.get_item_count("electric-mining-drill"),n.get_item_count("transport-belt")} end
 elseif e.type=="logistic-container" then
 local m={}
 for _,k in pairs({"iron-plate","electric-mining-drill","electronic-circuit","copper-plate","steel-plate","iron-gear-wheel","small-electric-pole","transport-belt"}) do if e.get_item_count(k)>0 then m[k]=e.get_item_count(k) end end
 if next(m) then a.boxes[p]=m end
 elseif e.position.x>=20 and e.position.x<=31 and e.position.y>=28 and e.position.y<=35 then
 for k,v in pairs(defines.entity_status) do if v==e.status then a.arms[p]=k end end end
end
rcon.print(helpers.table_to_json(a))
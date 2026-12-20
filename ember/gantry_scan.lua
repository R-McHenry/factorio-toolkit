local s=game.surfaces.nauvis
local r={chunks={},ore={},danger={},blocked={},oil={}}
for c in s.get_chunks() do
 local x,y=c.x,c.y
 local k=x..","..y
 table.insert(r.chunks,{x,y})
 if s.count_tiles_filtered{area=c.area,collision_mask="water_tile",limit=1}>0 then table.insert(r.blocked,{x,y,"water"}) end
 if s.count_entities_filtered{area=c.area,type="cliff",limit=1}>0 then table.insert(r.blocked,{x,y,"cliff"}) end
end
for _,e in pairs(s.find_entities_filtered{type="resource"}) do
 local x,y=math.floor(e.position.x),math.floor(e.position.y)
 local k=e.name..":"..math.floor(x/16)..","..math.floor(y/16)
 r.ore[k]=(r.ore[k] or 0)+e.amount
 if e.name=="crude-oil" then table.insert(r.oil,{x,y,e.amount}) end
end
for _,e in pairs(s.find_entities_filtered{type={"unit-spawner","turret"},force="enemy"}) do table.insert(r.danger,{math.floor(e.position.x),math.floor(e.position.y)}) end
rcon.print(helpers.table_to_json(r))
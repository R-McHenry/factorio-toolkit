-- Survey the eastern production corridor, including exact obstacle bounds.
local s=game.surfaces.nauvis
local box={{100,-274},{608,35}}
local out={eastSurvey=true,ore={},cliffs={},water={},nests={},chunks={}}
for _,e in pairs(s.find_entities_filtered{area=box,type="resource"}) do
 if e.position.x>320 then
  table.insert(out.ore,{math.floor(e.position.x),math.floor(e.position.y),e.name,e.amount})
 end
end
for _,e in pairs(s.find_entities_filtered{area=box,type="cliff"}) do
 local b=e.bounding_box
 table.insert(out.cliffs,{b.left_top.x,b.left_top.y,b.right_bottom.x,b.right_bottom.y})
end
for _,e in pairs(s.find_entities_filtered{area=box,type={"unit-spawner","turret"},force="enemy"}) do
 table.insert(out.nests,{math.floor(e.position.x),math.floor(e.position.y),e.name})
end
for _,t in pairs(s.find_tiles_filtered{area=box,collision_mask="water_tile"}) do
 table.insert(out.water,{t.position.x,t.position.y})
end
for x=3,18 do for y=-9,1 do
 if s.is_chunk_generated({x,y}) then table.insert(out.chunks,{x,y}) end
end end
rcon.print(helpers.table_to_json(out))

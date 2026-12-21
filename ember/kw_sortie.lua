-- Small survey of the pole runs north of copper and iron, plus the target sites.
local s=game.surfaces.nauvis
local out={sortie=true,wet={},cliffs={},ports={},nests={},unknown={}}
for _,box in pairs({{{24,-267},{64,-168}},{{73,-309},{114,-139}},{{181,-155},{244,-17}},{{244,-79},{318,-68}}}) do
  for _,e in pairs(s.find_entities_filtered{area=box,type="cliff"}) do
    table.insert(out.cliffs,{e.position.x,e.position.y})
  end
  for _,t in pairs(s.find_tiles_filtered{area=box,collision_mask="water_tile"}) do
    table.insert(out.wet,{t.position.x,t.position.y})
  end
  for _,e in pairs(s.find_entities_filtered{area=box,name="roboport",force="player"}) do
    table.insert(out.ports,{e.position.x,e.position.y,e.energy})
  end
  for _,e in pairs(s.find_entities_filtered{area=box,force="enemy",type={"unit-spawner","turret"}}) do
    table.insert(out.nests,{math.floor(e.position.x),math.floor(e.position.y),e.name})
  end
  for x=math.floor(box[1][1]/32),math.floor((box[2][1]-1)/32) do
    for y=math.floor(box[1][2]/32),math.floor((box[2][2]-1)/32) do
      if not s.is_chunk_generated({x,y}) then table.insert(out.unknown,{x,y}) end
    end
  end
end
rcon.print(helpers.table_to_json(out))

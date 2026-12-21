-- Exact stone tiles, cliffs, nests and a compact list of flooded runs.
local s=game.surfaces.nauvis
local out={masonrySurvey=true,stone={},ore={},cliffs={},chunks={},nests={},water={}}
for _,e in pairs(s.find_entities_filtered{name="stone",type="resource"}) do
 table.insert(out.stone,{math.floor(e.position.x),math.floor(e.position.y),e.amount})
end
for _,e in pairs(s.find_entities_filtered{name={"iron-ore","copper-ore","coal"},type="resource"}) do
 if e.position.x<0 then
  table.insert(out.ore,{math.floor(e.position.x),math.floor(e.position.y),e.name,e.amount})
 end
end
for _,e in pairs(s.find_entities_filtered{type="cliff"}) do
 local b=e.bounding_box
 table.insert(out.cliffs,{b.left_top.x,b.left_top.y,b.right_bottom.x,b.right_bottom.y})
end
for _,e in pairs(s.find_entities_filtered{type={"unit-spawner","turret"},force="enemy"}) do
 table.insert(out.nests,{math.floor(e.position.x),math.floor(e.position.y),e.name})
end
for c in s.get_chunks() do
 table.insert(out.chunks,{c.x,c.y})
 local rows={}
 for _,t in pairs(s.find_tiles_filtered{area=c.area,collision_mask="water_tile"}) do
  local y=t.position.y
  rows[y]=rows[y] or {}
  table.insert(rows[y],t.position.x)
 end
 for y,r in pairs(rows) do
  table.sort(r)
  local first=r[1]
  for i=2,#r+1 do
   if not r[i] or r[i]~=r[i-1]+1 then
    table.insert(out.water,{first,y,r[i-1]})
    first=r[i]
   end
  end
 end
end
rcon.print(helpers.table_to_json(out))

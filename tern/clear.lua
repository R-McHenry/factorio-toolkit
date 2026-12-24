-- the deconstruction planner drawn over trees and rocks (a remote-view button): ARGS X0,Y0,X1,Y1 [what]
local x0,y0,x1,y1=ARGS.words[1]:match("^(-?%d+),(-?%d+),(-?%d+),(-?%d+)$")
local s=game.surfaces[1]; local f=game.forces.player; local n,skip=0,0
local ty={"tree","simple-entity"}
if ARGS.words[2]=="rocks" then ty={"simple-entity"} end
if ARGS.words[2]=="cliffs" then ty={"cliff"} end
for _,e in pairs(s.find_entities_filtered{area={{tonumber(x0),tonumber(y0)},{tonumber(x1)+1,tonumber(y1)+1}},type=ty}) do
  if f.is_chunk_charted(s,{math.floor(e.position.x/32),math.floor(e.position.y/32)}) then
    if not e.to_be_deconstructed() and e.order_deconstruction(f) then n=n+1 end
  else skip=skip+1 end
end
rcon.print(helpers.table_to_json{ok=true,ordered=n,uncharted=skip})

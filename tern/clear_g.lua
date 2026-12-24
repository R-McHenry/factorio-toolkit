-- what the blueprint button does with shift held: every tree and rock under a ghost of the area is
-- ordered out for robots. ARGS X0,Y0,X1,Y1
local x0,y0,x1,y1=ARGS.words[1]:match("^(-?%d+),(-?%d+),(-?%d+),(-?%d+)$")
local s=game.surfaces[1]; local f=game.forces.player; local n=0
for _,g in pairs(s.find_entities_filtered{area={{tonumber(x0),tonumber(y0)},{tonumber(x1)+1,tonumber(y1)+1}},type="entity-ghost"}) do
  for _,e in pairs(s.find_entities_filtered{area=g.bounding_box,type={"tree","simple-entity"}}) do
    if not e.to_be_deconstructed() and e.order_deconstruction(f) then n=n+1 end end
end
rcon.print(helpers.table_to_json{ok=true,ordered=n})

-- Recover individual mine tiles inside the next build. Preserve every
-- other entity on the tile, including jobs issued by another work crew.
local s,f=game.surfaces.nauvis,game.forces.player
local count=0
for _,p in ipairs(ARGS.words) do
  local x,y=p:match("^(-?%d+),(-?%d+)$")
  assert(x and y,p)
  for _,e in pairs(s.find_entities_filtered{force=f,name="land-mine",position={tonumber(x)+0.5,tonumber(y)+0.5}}) do
    if e.order_deconstruction(f) then count=count+1 end
  end
end
rcon.print(helpers.table_to_json({recover=count}))

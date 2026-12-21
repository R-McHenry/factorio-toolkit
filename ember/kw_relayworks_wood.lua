-- Only regular construction robot jobs. Ignore trees outside powered starter
-- and west relay coverage, or already marked for another construction order.
local s=game.surfaces.nauvis
local f=game.forces.player
local n=0
for _,p in pairs(s.find_entities_filtered{type='roboport',force=f,area={{-140,-32},{110,92}}}) do
 if p.energy>0 then
  for _,e in pairs(s.find_entities_filtered{position=p.position,radius=44,type='tree'}) do
   if n<36 and not e.to_be_deconstructed() and e.order_deconstruction(f) then n=n+1 end
  end
 end
 if n>=36 then break end
end
rcon.print(n)

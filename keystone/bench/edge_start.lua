-- the first leg's starting state, as a paste of the blueprint before there are railguns leaves it: the five railguns are
-- ghosts (the hub holds none to build them from) and the two rounds machines have no recipe yet. ARGS: surface
local s=game.surfaces[ARGS.words[1]] local n,m=0,0
for _,e in pairs(s.find_entities_filtered{name="railgun-turret"}) do
  local at,d,f=e.position,e.direction,e.force e.destroy()
  s.create_entity{name="entity-ghost",inner_name="railgun-turret",position=at,direction=d,force=f} n=n+1 end
for _,e in pairs(s.find_entities_filtered{type="assembling-machine"}) do local r=e.get_recipe() if r and r.name=="railgun-ammo" then e.set_recipe(nil) m=m+1 end end
rcon.print("railguns left as ghosts "..n..", rounds machines without a recipe "..m)

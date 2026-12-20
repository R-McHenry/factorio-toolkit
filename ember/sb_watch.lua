local s=game.surfaces.nauvis
local a={minute=game.tick/3600,nests={},units={},defense={},tech={}}
for _,e in pairs(s.find_entities_filtered{force="enemy",area={{-520,-500},{560,510}}}) do
 local x,y=math.floor(e.position.x),math.floor(e.position.y)
 if e.type=="unit-spawner" then table.insert(a.nests,{x,y,e.name,s.get_pollution(e.position)})
 elseif e.type=="unit" then
  local key=math.floor(x/16)..","..math.floor(y/16)
  a.units[key]=(a.units[key] or 0)+1
 end
end
for _,e in pairs(s.find_entities_filtered{force="player",type={"ammo-turret","land-mine","electric-turret","spider-vehicle"}}) do
 table.insert(a.defense,{e.name,e.position.x,e.position.y})
end
for _,n in pairs({"gun-turret","firearm-magazine","land-mine","laser-turret","fast-inserter","grenade"}) do
 a.tech[n]=game.forces.player.recipes[n].enabled
end
rcon.print(helpers.table_to_json(a))

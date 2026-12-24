local s=game.surfaces[1]
for _,c in pairs(s.find_entities_filtered{name={'storage-chest','passive-provider-chest'}}) do local k=c.get_inventory(1).get_item_count('transport-belt') if k>0 then rcon.print(c.name:sub(1,7)..' '..math.floor(c.position.x)..','..math.floor(c.position.y)..' '..k) end end
rcon.print('ghosts '..#s.find_entities_filtered{area={{99,15},{106,21}},name='entity-ghost'})

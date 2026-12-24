-- snap.lua: every assembler's crafts so far as unit:recipe:x:y:count, for a difference between two looks
local s=game.surfaces[1] local o={game.tick} for _,e in pairs(s.find_entities_filtered{type={'assembling-machine','furnace','mining-drill'}}) do
 local r=e.type=='assembling-machine' and e.get_recipe() or e.type=='furnace' and e.previous_recipe and prototypes.recipe[e.previous_recipe.name.name or e.previous_recipe.name] local n=r and r.name or e.name
 local c=e.type=='mining-drill' and (e.status==1 and 1 or 0) or e.products_finished
 o[#o+1]=e.unit_number..':'..n..':'..math.floor(e.position.x)..':'..math.floor(e.position.y)..':'..c end rcon.print(table.concat(o,' '))

-- who holds foundation, and where
for _,e in pairs(game.surfaces[1].find_entities_filtered{type={'logistic-container','container'}}) do local n=e.get_item_count(ARGS.words[1]) if n>0 then rcon.print(e.name..' '..math.floor(e.position.x)..','..math.floor(e.position.y)..' '..n) end end

-- the makers of a recipe: RECIPE...: where, status, what is in them
local N={} for k,v in pairs(defines.entity_status) do N[v]=k end
for _,w in pairs(ARGS.words) do for _,e in pairs(game.surfaces[1].find_entities_filtered{type={'assembling-machine','furnace'}}) do local q=e.get_recipe() if q and q.name==w then local t='' for _,c in pairs(e.get_inventory(defines.inventory.crafter_input).get_contents()) do t=t..' '..c.name..c.count end rcon.print(w..' '..math.floor(e.position.x)..','..math.floor(e.position.y)..' '..tostring(N[e.status])..t) end end end

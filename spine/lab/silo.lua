-- what the silo is at, its parts and its cargo: ARGS [SURFACE]. Said a few times a minute apart it shows whether it waits for fuel, for hands or for something to lift
local n={} for k,v in pairs(defines.entity_status) do n[v]=k end local r={} for k,v in pairs(defines.rocket_silo_status) do r[v]=k end
local e=game.surfaces[ARGS.words[1] or "nauvis"].find_entities_filtered{name="rocket-silo"}[1] local m={} for _,x in pairs(e.get_module_inventory().get_contents()) do m[#m+1]=x.name.."="..x.count end
local i={} for _,x in pairs(e.get_inventory(defines.inventory.crafter_input).get_contents()) do i[#i+1]=x.name:sub(1,7).."="..x.count end
local c={} local v=e.get_inventory(defines.inventory.rocket_silo_rocket) if v then for _,x in pairs(v.get_contents()) do c[#c+1]=x.name.."="..x.count end end
rcon.print(string.format("%.3f %s/%s parts %d fin %d mods %s in %s cargo %s speed %.2f",game.tick/216000,r[e.rocket_silo_status],n[e.status],e.rocket_parts,e.products_finished,table.concat(m," "),table.concat(i," "),table.concat(c," "),e.crafting_speed))

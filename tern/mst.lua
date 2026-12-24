local s=game.surfaces.nauvis local o={}
for _,e in pairs(s.find_entities_filtered{area={{tonumber(ARGS.words[1]),tonumber(ARGS.words[2])},{tonumber(ARGS.words[3]),tonumber(ARGS.words[4])}},type={'assembling-machine','inserter'}}) do
 local st='?' for k,v in pairs(defines.entity_status) do if v==e.status then st=k end end
 local h='' if e.type=='inserter' and e.held_stack.valid_for_read then h=e.held_stack.name end
 local r='' if e.type~='inserter' then r=(e.get_recipe() and e.get_recipe().name or '-')..' ' for _,c in pairs(e.get_inventory(defines.inventory.crafter_input).get_contents()) do r=r..c.name..'='..c.count..' ' end end
 o[#o+1]=e.name:sub(1,10)..' '..math.floor(e.position.x)..','..math.floor(e.position.y)..' '..st..' '..h..r
end
rcon.print(table.concat(o,"\n"))

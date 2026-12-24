local s=game.surfaces[1]
for _,e in pairs(s.find_entities_filtered{area={{4,33},{50,52}},type={"assembling-machine"}}) do
 local st="?"; for k,v in pairs(defines.entity_status) do if v==e.status then st=k end end
 local r=e.get_recipe(); local t={}
 for _,i in pairs(e.get_inventory(defines.inventory.crafter_input).get_contents()) do t[#t+1]=i.name.."="..i.count end
 local o={}; for _,i in pairs(e.get_output_inventory().get_contents()) do o[#o+1]=i.name.."="..i.count end
 rcon.print(e.position.x..","..e.position.y.." "..(r and r.name or "-").." "..st.." in["..table.concat(t," ").."] out["..table.concat(o," ").."] made "..e.products_finished)
end

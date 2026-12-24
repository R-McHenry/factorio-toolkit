local s=game.surfaces.nauvis local o={}
for _,e in pairs(s.find_entities_filtered{type={'logistic-container','container'},force='player'}) do
 local t={} for _,c in pairs(e.get_inventory(defines.inventory.chest).get_contents()) do t[#t+1]=c.name..'='..c.count end
 o[#o+1]=e.name:sub(1,9)..' '..math.floor(e.position.x)..','..math.floor(e.position.y)..' '..table.concat(t,' '):sub(1,90)
end
table.sort(o) rcon.print(table.concat(o,"\n"))

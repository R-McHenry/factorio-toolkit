-- ams.lua X0 Y0 X1 Y1: assemblers by recipe and status, and what the short ones lack
local a=ARGS.words; local s=game.surfaces[1]; local g={}
for _,e in pairs(s.find_entities_filtered{area={{tonumber(a[1]),tonumber(a[2])},{tonumber(a[3]),tonumber(a[4])}},type={"assembling-machine","rocket-silo"}}) do
 local r=e.get_recipe() local n=r and r.name or "none" g[n]=g[n] or {} local st="?" for k,v in pairs(defines.entity_status) do if v==e.status then st=k end end
 if st=="item_ingredient_shortage" and r then local inv=e.get_inventory(defines.inventory.crafter_input) for _,i in pairs(r.ingredients) do if i.type=="item" and inv.get_item_count(i.name)<i.amount then st=st:sub(1,4).."-"..i.name end end end
 g[n][st]=(g[n][st] or 0)+1 end
local o={} for k,v in pairs(g) do o[#o+1]=k.." "..serpent.line(v) end table.sort(o) rcon.print(table.concat(o,"\n"))

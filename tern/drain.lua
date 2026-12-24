-- drain.lua ITEM: who eats it: crafts finished in all machines by recipe x amount, and the statistic's outputs
local it=ARGS.words[1] local s=game.surfaces[1] local o={}
for _,m in pairs(s.find_entities_filtered{type={'assembling-machine','furnace','rocket-silo'}}) do local r=m.get_recipe() or (m.type=='furnace' and m.previous_recipe and prototypes.recipe[type(m.previous_recipe.name)=='string' and m.previous_recipe.name or m.previous_recipe.name.name]) if r then for _,i in pairs(r.ingredients) do if i.name==it then local k=r.name..(m.position.x>100 and ' E' or ' W') o[k]=(o[k] or 0)+i.amount*m.products_finished end end end end
local t={} for k,v in pairs(o) do t[#t+1]={k,v} end table.sort(t,function(a,b) return a[2]>b[2] end)
for i,v in pairs(t) do if i<=22 then rcon.print(v[1]..' '..v[2]) end end

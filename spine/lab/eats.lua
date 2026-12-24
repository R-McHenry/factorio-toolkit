-- what an item went into: ARGS item, over ten hours and one hour
local it=ARGS.words[1] local s=game.surfaces.nauvis local st=game.forces.player.get_item_production_statistics(s) local P=defines.flow_precision_index
local o={} local tot={0,0}
for name,r in pairs(prototypes.recipe) do if not r.hidden and not name:find("recycling") then for _,i in pairs(r.ingredients) do if i.name==it then for _,p in pairs(r.products) do if p.type=="item" and p.amount then
 local a=st.get_flow_count{name=p.name,category="input",precision_index=P.ten_hours,count=true}/p.amount*i.amount local b=st.get_flow_count{name=p.name,category="input",precision_index=P.one_hour,count=true}/p.amount*i.amount
 if a>0 then o[#o+1]={a,b,name} tot[1]=tot[1]+a tot[2]=tot[2]+b end end end end end end end
table.sort(o,function(x,y) return x[2]>y[2] end) rcon.print(string.format("%.2f h %s made 10h %d 1h %d; into 10h %d 1h %d",game.tick/216000,it,st.get_flow_count{name=it,category="input",precision_index=P.ten_hours,count=true},st.get_flow_count{name=it,category="input",precision_index=P.one_hour,count=true},tot[1],tot[2]))
for i=1,math.min(#o,22) do rcon.print(string.format("  %-28s 1h %6d  10h %6d",o[i][3],o[i][2],o[i][1])) end

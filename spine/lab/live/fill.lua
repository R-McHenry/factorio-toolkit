local p for _,q in pairs(game.forces.player.platforms) do if q.name==ARGS.words[1] then p=q end end local h=p.hub local n=0 local want={}
for _,s in pairs(h.get_logistic_sections().sections) do if s.active then for _,f in pairs(s.filters) do if f.value and (f.min or 0)>0 then want[f.value.name]=(want[f.value.name] or 0)+f.min end end end end
for k,v in pairs(want) do local d=v-h.get_item_count(k) if d>0 then local g=h.insert{name=k,count=d} n=n+g if g<d then rcon.print("no room for "..(d-g).." "..k) end end end rcon.print("put aboard "..n)

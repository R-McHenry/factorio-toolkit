-- where the agricultural packs are, and how fresh
local k="agricultural-science-pack"
local function sum(e) local n,f=0,0 for i=1,e.get_max_inventory_index() do local v=e.get_inventory(i) if v then for j=1,#v do local s=v[j] if s.valid_for_read and s.name==k then n=n+s.count f=f+s.count*(1-s.spoil_percent) end end end end return n,f end
for _,s in pairs(game.surfaces) do local t={} for _,e in pairs(s.find_entities_filtered{force="player"}) do if e.type~="transport-belt" and e.type~="underground-belt" and e.type~="splitter" and e.type~="entity-ghost" and e.type~="item-request-proxy" then local ok,n,f=pcall(sum,e) if ok and n>0 then local q=t[e.name] or {0,0,0} q[1]=q[1]+n q[2]=q[2]+f q[3]=q[3]+1 t[e.name]=q end end end
 for n,q in pairs(t) do rcon.print(string.format("%s %s x%d: %d packs, fresh %.2f",s.name..(s.platform and "/"..s.platform.name or ""),n,q[3],q[1],q[2]/q[1])) end
 if s.platform then rcon.print(s.platform.name.." at "..(s.platform.space_location and s.platform.space_location.name or "way").." state "..s.platform.state) end
end
for _,sn in pairs{"nauvis","gleba"} do local st=game.forces.player.get_item_production_statistics(sn) for _,p in pairs{"ten_hours","one_hour"} do rcon.print(sn.." "..p.." made "..math.floor(st.get_flow_count{name=k,category="input",precision_index=defines.flow_precision_index[p],count=true}).." used "..math.floor(st.get_flow_count{name=k,category="output",precision_index=defines.flow_precision_index[p],count=true})) end end

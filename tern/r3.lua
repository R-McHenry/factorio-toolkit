local s=game.surfaces[1]
for _,p in pairs(s.find_entities_filtered{name='roboport'}) do local i=p.get_inventory(1) local o={} for k=1,#i do local st=i[k] if st.valid_for_read then o[#o+1]=k..':'..st.name:sub(1,3)..st.count end end rcon.print('port '..p.position.x..','..p.position.y..' '..table.concat(o,' ')..' proxy '..tostring(p.item_request_proxy ~= nil)) end
rcon.print('flying '..s.count_entities_filtered{name='construction-robot'})
for _,n in pairs(game.forces.player.logistic_networks.nauvis or {}) do rcon.print('net '..n.available_construction_robots..'/'..n.all_construction_robots..' storage '..n.get_item_count('construction-robot')) end

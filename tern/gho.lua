local s=game.surfaces.nauvis local g=s.find_entities_filtered{name='entity-ghost',position={77.5,-4.5}}[1]
if not g then rcon.print('no ghost') return end
local n=game.forces.player.logistic_networks.nauvis
for i,w in pairs(n) do local c=false for _,k in pairs(w.cells) do if k.is_in_construction_range(g.position) then c=true end end if c then rcon.print('net '..i..' cells '..#w.cells..' avail '..w.available_construction_robots..'/'..w.all_construction_robots..' belts '..w.get_item_count('transport-belt')..' owner '..w.cells[1].owner.name) end end
local o={} for _,r in pairs(s.find_entities_filtered{type='construction-robot'}) do local q=r.robot_order_queue if q and #q>0 and q[1].target and q[1].target.valid and math.abs(q[1].target.position.x-77.5)<1 and math.abs(q[1].target.position.y+4.5)<1 then o[#o+1]=string.format('robot at %.0f,%.0f energy %.0f cargo %s net %s',r.position.x,r.position.y,r.energy,serpent.line(r.get_inventory(defines.inventory.robot_cargo).get_contents()),r.logistic_network and #r.logistic_network.cells or 'none') end end
rcon.print(#o..' robots ordered: '..table.concat(o,' ; ')) rcon.print('unit '..g.unit_number..' ttl '..tostring(g.time_to_live))
local a={} for _,x in pairs(game.forces.player.get_alerts and {} or {}) do end

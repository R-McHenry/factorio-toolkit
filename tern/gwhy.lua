-- a ghost at X Y: which networks would build it, robots free there, belts there
local w=ARGS.words local s=game.surfaces[1] local x,y=tonumber(w[1])+.5,tonumber(w[2])+.5
local g=s.find_entities_filtered{position={x,y},radius=.4,type='entity-ghost'}[1]
rcon.print(g and (g.ghost_name..' tile '..s.get_tile(x,y).name) or 'no ghost')
for _,n in pairs(s.find_logistic_networks_by_construction_area({x,y},'player')) do local a={} for _,c in pairs(n.cells) do a[#a+1]=math.floor(c.owner.position.x)..','..math.floor(c.owner.position.y) end
 rcon.print('net '..n.network_id..' free '..n.available_construction_robots..' all '..n.all_construction_robots..' belts '..n.get_item_count('transport-belt')..' cells '..table.concat(a,' ')) end
for _,e in pairs(s.find_entities_filtered{position={x,y},radius=1}) do rcon.print('near '..e.name..(e.to_be_deconstructed() and ' DECON' or '')) end

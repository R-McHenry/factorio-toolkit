for _,e in pairs(game.surfaces[1].find_entities_filtered{name="splitter"}) do
 local n={}
 for _,o in pairs(e.belt_neighbours.inputs) do n[#n+1]="in "..o.position.x..","..o.position.y end
 for _,o in pairs(e.belt_neighbours.outputs) do n[#n+1]="out "..o.position.x..","..o.position.y end
 local c=0; for i=1,e.get_max_transport_line_index() do c=c+#e.get_transport_line(i) end
 rcon.print(e.position.x..","..e.position.y.." dir "..e.direction.." items "..c.." "..table.concat(n,"; "))
end

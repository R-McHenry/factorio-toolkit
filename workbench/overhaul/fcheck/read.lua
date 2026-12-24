local s=game.surfaces[1]; local o={}
for _,e in pairs(s.find_entities_filtered{name={"fast-inserter"}}) do local f={} for i=1,e.filter_slot_count do local x=e.get_filter(i) if x then f[#f+1]=type(x)=="table" and (type(x.name)=="table" and x.name.name or x.name) or x end end o[#o+1]=e.position.x..","..e.position.y.." use="..tostring(e.use_filters).." mode="..tostring(e.inserter_filter_mode).." ["..table.concat(f,",").."]" end
rcon.print(#o==0 and "none" or table.concat(o,"; "))

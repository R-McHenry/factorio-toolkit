-- belts holding an item: count per 10-tile box and lane
local it=ARGS.words[1] local s=game.surfaces.nauvis local t={}
for _,e in pairs(s.find_entities_filtered{type={'transport-belt','underground-belt','splitter'}}) do for l=1,e.get_max_transport_line_index() do local n=e.get_transport_line(l).get_item_count(it) if n>0 then local k=math.floor(e.position.x/10)*10 ..','..math.floor(e.position.y/10)*10 t[k]=(t[k] or 0)+n end end end
local o={} for k,v in pairs(t) do o[#o+1]=k..'='..v end table.sort(o) rcon.print(it..' '..table.concat(o,' '))

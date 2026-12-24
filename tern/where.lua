-- where.lua ITEM...: chests that hold it
local s=game.surfaces[1]
for _,i in pairs(ARGS.words) do local o={} for _,c in pairs(s.find_entities_filtered{type={'logistic-container','container'}}) do local n=c.get_item_count(i) if n>0 then o[#o+1]=string.format('%d,%d=%d%s',math.floor(c.position.x),math.floor(c.position.y),n,c.name:sub(1,3)) end end rcon.print(i..' '..table.concat(o,' ')) end

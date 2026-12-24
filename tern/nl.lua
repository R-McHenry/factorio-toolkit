local s=game.surfaces[1]
for x=-14,18 do for y=-10,9 do s.request_to_generate_chunks({x*32+16,y*32+16},0) end end s.force_generate_chunk_requests()
local o={} for _,e in pairs(s.find_entities_filtered{force='enemy',type={'unit-spawner','turret'}}) do o[#o+1]=(e.type=='turret' and 'w' or 's')..','..math.floor(e.position.x)..','..math.floor(e.position.y) end rcon.print(#o) rcon.print(table.concat(o,' '))

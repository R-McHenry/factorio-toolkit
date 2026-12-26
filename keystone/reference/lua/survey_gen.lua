-- survey copy only: generate the ground R chunks round the start (never run on the run's own game)
local s=game.surfaces.nauvis local r=tonumber(ARGS.words[1])
for x=-r,r do for y=-r,r do s.request_to_generate_chunks({x*32+16,y*32+16},0) end end
s.force_generate_chunk_requests()
rcon.print("ok")

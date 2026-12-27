-- the bench only: foundation on the cells given. ARGS: surface x,y ...
local s=game.surfaces[ARGS.words[1]]
local t={} for i=2,#ARGS.words do local a,b=ARGS.words[i]:match("(-?%d+),(-?%d+)") t[#t+1]={name="space-platform-foundation",position={tonumber(a),tonumber(b)}} end
s.set_tiles(t)
rcon.print(#t)

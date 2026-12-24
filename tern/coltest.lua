-- BENCH ONLY: collectors with no hands at four ends, each filtered to ice, to see what drifts by where
local s=game.surfaces["platform-1"] local function col(x,y,d) local t={} for i=-1,1 do for j=-1,1 do t[#t+1]={name="space-platform-foundation",position={x+i,y+j}} end end s.set_tiles(t) local e=s.create_entity{name="asteroid-collector",position={x+.5,y+.5},direction=d,force="player"} if e then e.set_filter(1,"oxide-asteroid-chunk") rcon.print("ok "..x..","..y) else rcon.print("no "..x..","..y) end end
col(-1,-13,0) col(0,12,8) col(-1,-16,0)

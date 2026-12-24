-- floor.lua PLATFORM x0,y0,x1,y1 ...: orders foundation (tile ghosts, which the hub builds) on those cells where there is none
local w=ARGS.words local s for _,p in pairs(game.forces.player.platforms) do if p.name==w[1] or p.surface.name==w[1] then s=p.surface end end
local n=0 for i=2,#w do local a,b,c,d=w[i]:match("(-?%d+),(-?%d+),(-?%d+),(-?%d+)") for x=a,c do for y=b,d do if s.get_tile(x,y).name=="empty-space" and not s.find_entity({name="tile-ghost"},{x+.5,y+.5}) then if s.create_entity{name="tile-ghost",inner_name="space-platform-foundation",position={x+.5,y+.5},force="player"} then n=n+1 end end end end end
rcon.print("floor "..n)

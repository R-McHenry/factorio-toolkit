-- bench only: which chest do construction robots take from, the near one or the far one?
local s,f=game.surfaces[1],game.forces.player
local a=s.create_entity{name='passive-provider-chest',position={96.5,18.5},force=f}
a.insert{name='transport-belt',count=60}
local n=0
for x=100,104 do for y=16,19 do if s.create_entity{name='entity-ghost',inner_name='transport-belt',position={x+.5,y+.5},force=f,direction=0} then n=n+1 end end end
rcon.print(n)

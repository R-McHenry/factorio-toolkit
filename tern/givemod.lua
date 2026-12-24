-- BENCH ONLY: speed modules in a chest of the network
local s=game.surfaces.nauvis for _,c in pairs(s.find_entities_filtered{name="storage-chest"}) do local n=c.insert{name="speed-module",count=100} if n>0 then rcon.print("in "..c.position.x..","..c.position.y.." "..n) break end end game.forces.player.technologies["speed-module"].researched=true

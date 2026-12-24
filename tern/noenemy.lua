-- BENCH ONLY: no biters within the working ground
local n=0 for _,e in pairs(game.surfaces.nauvis.find_entities_filtered{force="enemy"}) do e.destroy() n=n+1 end rcon.print("gone "..n)

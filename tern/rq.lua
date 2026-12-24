local f=game.forces.player for _,n in pairs(ARGS.words) do local r=f.recipes[n] rcon.print(n.." "..serpent.line(r.ingredients).." "..r.energy.." "..tostring(r.enabled)) end

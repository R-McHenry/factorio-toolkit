-- every pipe that holds gas: x y kind direction
for _,e in pairs(game.surfaces[1].find_entities_filtered{type={"pipe","pipe-to-ground"},force="player"}) do if (e.get_fluid_contents()["petroleum-gas"] or 0)>0 then rcon.print((e.type=="pipe" and "p " or "g ")..math.floor(e.position.x).." "..math.floor(e.position.y).." "..e.direction) end end

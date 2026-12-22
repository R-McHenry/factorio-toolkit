-- the bench only: platform ARGS name=P is over planet to=PLANET, without the flight
for _, p in pairs(game.forces.player.platforms) do if p.name == ARGS.kv.name then p.space_location = ARGS.kv.to p.paused = true rcon.print(p.name .. " over " .. p.space_location.name) end end

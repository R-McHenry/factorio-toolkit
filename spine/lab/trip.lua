-- the bench only (TRIPS stand above this): trip ARGS trip=N straight into the hub of platform name=P, as if it had been fetched
local hub for _, p in pairs(game.forces.player.platforms) do if p.name == ARGS.kv.name then hub = p.hub end end
local o = ""
for k, n in pairs(TRIPS[tonumber(ARGS.kv.trip)]) do local got = hub.insert{name = k, count = n} if got < n then o = o .. " " .. k .. " " .. got .. "/" .. n end end
rcon.print("trip " .. ARGS.kv.trip .. " aboard" .. (o == "" and "" or ", short:" .. o))

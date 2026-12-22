-- the bench only: into the hub of the platform ARGS name=P: ITEM=N ...
local hub for _, p in pairs(game.forces.player.platforms) do if p.name == ARGS.kv.name then hub = p.hub end end
local o = ""
for k, v in pairs(ARGS.kv) do if prototypes.item[k] then local n = hub.insert{name = k, count = tonumber(v)} if n < tonumber(v) then o = o .. " " .. k .. " only " .. n end end end
rcon.print("stocked" .. o)

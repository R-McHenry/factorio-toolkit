-- the bench only: put the ship at a point of a leg. ARGS from=A to=B at=0.6
local kv, p = ARGS.kv for _, q in pairs(game.forces.player.platforms) do p = q end
for _, c in pairs(prototypes.space_connection) do if (c.from.name == kv.from and c.to.name == kv.to) then p.space_connection = c.name p.distance = tonumber(kv.at) end end
rcon.print(tostring(p.space_connection and p.space_connection.name) .. " " .. tostring(p.distance) .. " v " .. p.speed * 60)

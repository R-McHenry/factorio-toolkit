-- the bench only: rounds put into every turret of a box for free. ARGS ITEM N X0,Y0,X1,Y1
local w = ARGS.words local a, b, c, d = w[3]:match("(-?%d+),(-?%d+),(-?%d+),(-?%d+)") local n = 0
for _, e in pairs(game.surfaces.nauvis.find_entities_filtered{name = "gun-turret", force = game.forces.player, area = {{tonumber(a), tonumber(b)}, {tonumber(c), tonumber(d)}}}) do n = n + e.insert{name = w[1], count = tonumber(w[2])} end rcon.print(n .. " rounds in")

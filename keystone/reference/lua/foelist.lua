-- reading only: every nest and worm of the box X0,Y0,X1,Y1, by name and cell
local a, b, c, d = ARGS.words[1]:match("(-?%d+),(-?%d+),(-?%d+),(-?%d+)") local o = {}
for _, e in pairs(game.surfaces.nauvis.find_entities_filtered{force = "enemy", type = {"unit-spawner", "turret"}, area = {{tonumber(a), tonumber(b)}, {tonumber(c), tonumber(d)}}}) do o[#o + 1] = e.name:gsub("%-spawner", ""):gsub("%-worm%-turret", "") .. " " .. math.floor(e.position.x) .. "," .. math.floor(e.position.y) end
table.sort(o) rcon.print(#o .. ": " .. table.concat(o, " | "))
